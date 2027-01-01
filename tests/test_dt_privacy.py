"""Use only fictitious inputs in privacy failures and diagnostics."""

from __future__ import annotations

import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

import pytest

from legal_eval.dt_release import DT_SOURCE_ORG, HOMEPAGE, build_track_b, load_release
from legal_eval.paths import LOCAL_PATH_RE, ROOT, report_path
from legal_eval.pii import redact, residual_pii
from legal_eval.real_sources import anonymize, parse_dt_page, residual_pii_fields


@pytest.mark.parametrize("value", [
    "RUT Nº00.000.000-0", "N°00000000–K", "N.º00.000.000‑1", "RutNº00000000-2",
])
def test_rut_without_boundary(value):
    assert any(m.kind == "rut" for m in residual_pii(value))
    text, counts = anonymize(value)
    assert counts["rut"] == 1 and "000" not in text and not residual_pii(text)


@pytest.mark.parametrize("value", [
    "RIT T-0000-2099", "R.I.T. N° X–000–2099", "Rol de ingreso Nº00.000-2099",
    "Rol N.º 0000/2099", "ROL: 000-2099", "RUC 0000000000-0", "O-0000-2099",
    "RIT N°: Z - 000 / 2099", "expediente E00000/2099",
])
def test_docket_variants(value):
    assert residual_pii(value)
    assert anonymize(value)[0].strip() == "[EXPEDIENTE]"


@pytest.mark.parametrize("value", [
    "La representante Nuria Nacarina Brumazul pidió información.",
    "Se instruye sumario contra Nuria Nacarina Brumazul, por la presentación.",
    "NURIA NACARINA BRUMAZUL\nABOGADA\nJEFA DE DEPARTAMENTO",
    "Nuria Nacarina\nBrumazul, Directora del Trabajo",
    "Saluda cordialmente a usted,\nNURIA NACARINA BRUMAZUL",
    "Sin otro particular,\nNuria Nacarina Brumazul",
    "Atentamente, Nuria Nacarina Brumazul",
    "Firmado electrónicamente por Nuria Nacarina Brumazul",
])
def test_names_and_signature_blocks(value):
    assert residual_pii(value)
    cleaned, _ = anonymize(value)
    assert all(token not in cleaned.lower() for token in ("nuria", "nacarina", "brumazul"))
    assert not residual_pii(cleaned)


def test_addresses_overlaps_and_institutional_text():
    text = "Domiciliada en Avenida Nacarina Brumazul Nº000, oficina 000. https://example.invalid/test"
    assert {m.kind for m in residual_pii(text)} >= {"address", "source"}
    cleaned, _ = redact(text)
    assert "Brumazul" not in cleaned and "000" not in cleaned and not residual_pii(cleaned)
    law = "Ley Nº21.561 y Código del Trabajo"
    assert redact(law)[0] == law
    assert not residual_pii("¿Cómo se organiza la distribución de turnos desde el domicilio?")


def test_parser_checks_title_headers_and_signature_without_exposing_matches():
    page = (
        '<h3 class="titulo">Nuria Nacarina Brumazul</h3>'
        '<div id="article_i__w3_ar_ArticuloCompleto_cuerpo_1"><p>ANT.: Nuria Nacarina Brumazul</p>'
        '<p>SANTIAGO, 01.01.2099</p><p>Mediante presentación consulta por su jornada.</p>'
        '<p>Le saluda cordialmente,</p><p>Nuria Nacarina Brumazul</p><p>ABOGADA</p></div>'
    )
    doc = parse_dt_page(page, doc_id="private", source_url="https://example.invalid/")
    assert not residual_pii_fields(doc)
    assert "Nacarina" not in json.dumps(doc.to_dict()) and "ABOGADA" not in doc.body
    doc.title = "Nuria Nacarina Brumazul"
    doc.antecedentes = "Rol Nº000/2099"
    assert residual_pii_fields(doc) == [("title", "person"), ("antecedentes", "case")]


def test_release_rejects_unreviewed_fields_and_unique_metadata():
    docs = [
        dict(doc_id=f"DT-Q{i:03d}", source_org=DT_SOURCE_ORG, split="dev_2023_2024", consulta=query,
             sentido=None, materia="jornada_descanso", gold_laws=[], gold_articles=[])
        for i, query in enumerate(["¿Cómo se computa el tiempo de descanso?", "¿Cuándo termina el turno nocturno?"], 1)
    ]
    notes = [dict(doc_id=d["doc_id"], sentido=None, materia=d["materia"], label_problem=None) for d in docs]
    assert len(build_track_b(docs, notes)) == 2
    for extra in ({"source_url": "https://example.invalid/"}, {"body": "privado"},
                  {"consulta": "¿Puede Nuria Nacarina Brumazul negociar colectivamente?"},
                  {"gold_laws": ["C_TRAB"]}, {"split": "holdout_2025_2026"}):
        with pytest.raises(ValueError):
            build_track_b([docs[0] | extra, docs[1]], notes)
    with pytest.raises(ValueError):
        build_track_b(docs, [notes[0] | {"note": "privada"}, notes[1]])
    with pytest.raises(ValueError):
        build_track_b(docs, notes[::-1])


def test_frozen_dt_links_groups_and_scoring():
    rows = load_release(ROOT / "data/real/dt")
    assert len({r["source_doc_id"] for r in rows}) == len(rows) == 166
    assert all(r["source_url"] == HOMEPAGE for r in rows)
    # Everything beyond question and internal keys, including both annotations.
    groups = Counter(json.dumps({k: v for k, v in r.items() if k not in {"consulta", "source_doc_id", "id"}},
                                sort_keys=True) for r in rows)
    assert min(groups.values()) >= 2
    assert [sum(bool(r[k]) for r in rows) for k in
            ("gold_sentido", "gold_materia", "gold_laws", "gold_articles")] == [77, 106, 94, 19]


def test_portable_paths_and_private_fetch(tmp_path):
    assert report_path(ROOT / "data/v3/manifest.json") == "data/v3/manifest.json"
    assert report_path(tmp_path / "demo.json") == "demo.json"
    for parts in (("Users", "sample"), ("home", "sample"), (".t3", "worktrees", "demo")):
        assert LOCAL_PATH_RE.search("/" + "/".join(parts) + "/")
    run = subprocess.run([sys.executable, str(ROOT / "scripts/fetch_open_sources.py"), "--out-dir", str(tmp_path)],
                         capture_output=True, timeout=10)
    assert run.returncode == 2 and b"must stay under" in run.stderr
    assert not list(tmp_path.iterdir())


def test_unsigned_closing_with_name_and_role_is_cut_including_initials():
    body = "La respuesta termina aquí.\nNURIA NACARINA BRUMAZUL\nJEFA DE DEPARTAMENTO\nNNB/xyz"
    clean, _ = redact(body)
    assert clean == "La respuesta termina aquí.\n[FIRMA]"


def test_frozen_inputs_cannot_be_changed_by_refreshing_generated_hashes(tmp_path):
    import hashlib
    import shutil

    directory = tmp_path / "dt"
    shutil.copytree(ROOT / "data/real/dt", directory)
    path = directory / "annotations_pass2.jsonl"
    path.write_bytes(path.read_bytes() + b"\n")
    manifest = directory / "manifest.json"
    meta = json.loads(manifest.read_bytes())
    meta["annotations_sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
    manifest.write_text(json.dumps(meta))
    with pytest.raises(ValueError, match="approved"):
        load_release(directory)


def test_audit_does_not_repeat_sensitive_values(tmp_path):
    from unittest.mock import Mock

    from legal_eval.audit import audit_dataset

    path = tmp_path / "fixture.jsonl"
    path.write_text(json.dumps({"id": "private-key", "text": "Nuria Nacarina Brumazul"}) + "\n")
    index = Mock()
    index.check_citations.return_value = {"citations": []}
    report = audit_dataset("dt", path, index, synthetic=False)
    assert report.path == path.name
    assert report.findings and all(f.severity == "critical" for f in report.findings)
    assert "private-key" not in repr(report) and "Nacarina" not in repr(report)
