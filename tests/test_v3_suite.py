"""v3.0 suite: real-source parsing/anonymization, gold labelers, scorers and the frozen manifest."""

from __future__ import annotations

import importlib.util
import json
from collections import Counter
from pathlib import Path

import pytest

from legal_eval.pii import residual_pii
from legal_eval.real_sources import (
    cited_laws,
    classify_materia,
    classify_sentido,
    consultation_text,
    listing_article_ids,
    parse_dt_page,
    residual_pii_fields,
)
from legal_eval.v3_eval import (
    normalize_law,
    normalize_uid,
    score_b,
    score_c,
    score_d,
    score_e,
    score_f,
    word_error_rate,
)

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "data/v3/manifest.json"


def _page(body_html: str, title: str = "Ordinario N°0002") -> str:
    return (
        '<html><span class="iso8601-20991003T000000"></span>'
        f'<h3 class="titulo">{title}</h3>'
        '<div id="article_i__w3_ar_ArticuloCompleto_cuerpo_1" class="articulo">'
        f"{body_html}</div><!--end-box--></html>"
    )


CURRENT = _page(
    "<p>ACTUACIÓN: Fija criterio.</p><p>MATERIA: Jornada de trabajo. Descanso dominical.</p>"
    "<p>RESUMEN: Resulta procedente otorgar el descanso compensatorio.</p>"
    "<p>ANTECEDENTES: Presentación de 01.09.2099.</p><p>FUENTES: Código del Trabajo, artículo 38.</p>"
    "<p>SANTIAGO, 30 NOV 2099</p><p>DE: DIRECTOR DEL TRABAJO</p><p>A: SR. XXXXX XXXXXX</p>"
    "<p>xxxxxxxxxx@xxxxx.cl</p>"
    "<p>Mediante presentación del antecedente, don Juan Pérez Soto, RUT 12.345.678-5, consulta si "
    "procede el descanso compensatorio. Puede ser contactado en juan.perez@example.com.</p>"
    "<p>Al respecto, cumplo con informar a Ud. lo siguiente: el artículo 38 del Código del Trabajo "
    "regula la materia.</p><p>Saluda atentamente a Ud.,</p><p>XXXXX XXXXX</p>",
    title="Dictamen N°0001/00",
)
LEGACY = _page(
    "<p>DEPARTAMENTO JURÍDICO</p><p>E. 000001(0000)2099</p><p>ORD. Nº0002</p>"
    "<p>MAT.: Sindicato con más de un contrato colectivo vigente.</p>"
    "<p>RORD.: No resulta procedente que el sindicato negocie anticipadamente.</p>"
    "<p>ANTS.: 1) Presentación de 07.06.2099, de Sindicato. SANTIAGO, 03.10.2099</p>"
    "<p>DE :JEFA DEPARTAMENTO JURÍDICO (S)</p><p>A : SR. XXXXX XXXXXX XXXXXX.</p>"
    "<p>PRESIDENTE SINDICATO EMPRESA</p><p>XXXXXXXXXXXXXXXXXXX</p>"
    "<p>Mediante presentación citada en el antecedente 1) requiere un pronunciamiento sobre la "
    "oportunidad para negociar colectivamente cuando existe más de un contrato colectivo vigente.</p>"
    "<p>Al respecto, cumplo con informar a Ud. lo siguiente.</p>",
)


def test_dt_parser_current_format_and_anonymization() -> None:
    doc = parse_dt_page(CURRENT, doc_id="1", source_url="https://www.dt.gob.cl/x")
    assert doc.doc_type == "dictamen"
    assert doc.doc_date == "2099-10-03"
    assert doc.actuacion_label == "fija_criterio"
    assert doc.materias == "Jornada de trabajo. Descanso dominical."
    assert doc.fuentes == "Código del Trabajo, artículo 38."
    assert doc.body.startswith("Mediante presentación")
    assert "Saluda" not in doc.body and "DIRECTOR" not in doc.body
    assert "12.345.678-5" not in doc.body and "juan.perez@example.com" not in doc.body
    assert "Juan Pérez" not in doc.body
    assert not residual_pii_fields(doc)
    assert len(doc.sha256_raw) == 64


def test_dt_parser_legacy_abbreviated_labels() -> None:
    doc = parse_dt_page(LEGACY, doc_id="2", source_url="")
    assert doc.doc_type == "ordinario"
    assert doc.number == "0002"
    assert doc.materias == "Sindicato con más de un contrato colectivo vigente."
    assert doc.resumen.startswith("No resulta procedente")
    assert doc.antecedentes.endswith("de Sindicato.")
    assert doc.body.startswith("Mediante presentación citada")
    assert "000001" not in doc.body + (doc.antecedentes or "")
    assert classify_sentido(doc.resumen) == "desfavorable"
    assert classify_materia(doc.materias) == "negociacion_colectiva"


def test_listing_ids_skip_portal_navigation() -> None:
    page = (
        '<a href="/portal/1626/w3-article-000001.html">nav</a><div class="menu-lateral recuadros">'
        '<a href="w3-article-000002.html">a</a>'
        '<a href="https://www.dt.gob.cl/legislacion/1624/w3-article-000003.html">b</a>'
        '<a href="w3-article-000002.html">dup</a></div>'
    )
    assert listing_article_ids(page) == ["000002", "000003"]


@pytest.mark.parametrize(("resumen", "expected"), [
    ("Resulta jurídicamente procedente que las partes pacten el bono compensatorio.", "favorable"),
    ("No resultan procedentes los recursos de reposición y jerárquico.", "desfavorable"),
    ("Esta Dirección deberá abstenerse de emitir el pronunciamiento solicitado.", "abstencion"),
    ("No resulta procedente emitir pronunciamiento por tratarse de una consulta genérica.", "abstencion"),
    ("1) Corresponde pagar el bono. 2) No procede imputarlo al sueldo base.", "mixto"),
    ("Las disposiciones aplicables son las señaladas en el cuerpo del informe.", "informativo"),
    (None, None),
])
def test_classify_sentido(resumen: str | None, expected: str | None) -> None:
    assert classify_sentido(resumen) == expected


def test_materia_and_laws_from_metadata() -> None:
    assert classify_materia("Sistema de registro y control de asistencia electrónico.") == "registro_asistencia"
    assert classify_materia("Ley Karin. Investigación.") == "acoso_violencia"
    assert classify_materia(None, "Procede el pago de la gratificación legal.") == "remuneraciones"
    assert classify_materia("Asunto sin palabras clave reconocibles.") == "otra"
    assert cited_laws("Ley N°21.530 y artículo 59 de la Ley N°19.880; Código del Trabajo") == [
        "LEY_21530", "LEY_19880", "C_TRAB",
    ]


def test_consultation_stops_before_the_answer() -> None:
    body = (
        "Mediante presentación del antecedente, solicita un pronunciamiento sobre si corresponde pagar "
        "el bono de sala cuna cuando la localidad no cuenta con establecimientos autorizados.\n"
        "Al respecto, cumplo con informar a Ud. lo siguiente:\nResulta procedente el pago."
    )
    query = consultation_text(body)
    assert query.startswith("Mediante presentación") and "Resulta procedente" not in query


def test_normalizers() -> None:
    assert normalize_uid("c_trab:152 quáter h") == "C_TRAB:152 quater h"
    assert normalize_uid("CC:artículo 2.332") == "CC:2332"
    assert normalize_law("Ley N°21.530") == "LEY_21530"
    assert normalize_law("C_TRAB") == "C_TRAB"


def test_score_b_uses_only_available_golds() -> None:
    row = {"gold_sentido": "desfavorable", "gold_materia": "procedimiento_administrativo",
           "gold_laws": ["LEY_19880"], "gold_articles": []}
    score = score_b({"sentido": "desfavorable", "materia": "otra", "normas": ["Ley 19.880"], "articulos": []}, row)
    assert score["sentido_correct"] and not score["materia_correct"]
    assert score["laws_f1"] == 1.0 and "articles_f1" not in score
    assert score_b(None, row)["sentido_correct"] is False
    disputed = row | {"gold_sentido": None}
    assert "sentido_correct" not in score_b({"sentido": "favorable"}, disputed)


def test_score_c_trap_state_and_correction() -> None:
    row = {"variant": "trap", "trap_type": "numeracion_historica", "expected_flag": True, "target_mention": 0,
           "expected_citations": [{"article_num": "326", "uid": "CPC:326"}], "expected_correct_uid": "CPC:337"}
    pred = {"citas": [{"articulo": "CPC:326", "estado": "numeracion_historica"}], "hay_problema": True,
            "articulo_correcto": "CPC:337"}
    score = score_c(pred, row)
    assert score["flag_correct"] and score["target_state_correct"] and score["correction_correct"]
    control = {"variant": "control", "trap_type": None, "expected_flag": False}
    assert score_c({"citas": [], "hay_problema": True, "articulo_correcto": None}, control)["flag_correct"] is False


def test_wrong_shape_answer_scores_as_unparsed() -> None:
    from legal_eval.v3_eval import _score

    row = {"variant": "trap", "trap_type": "derogado", "expected_flag": True, "target_mention": 0,
           "expected_citations": [{"article_num": "945", "uid": "CC:945"}]}
    score = _score("C", {"citas": ["CC:945"], "hay_problema": True}, row)
    assert score["score_error"] == "AttributeError" and score["target_state_correct"] is False


def test_score_d_and_e() -> None:
    d_row = {"task": "multi_hop", "gold_hop_articles": ["C_AGUAS:228", "C_AGUAS:188", "CPC:44"],
             "gold_final_articles": ["CPC:44"]}
    d = score_d({"articulos_intermedios": ["C_AGUAS:228", "C_AGUAS:188"], "articulos_finales": ["CPC:44"],
                 "codigos_supletorios": []}, d_row)
    assert d["final_correct"] and d["hop_recall"] == 1.0
    compute = {"task": "compute", "expected_status": "ok", "expected_due_date": "2026-05-07",
               "expected_legal_basis_uid": "LEY_19880:59"}
    e = score_e({"fecha_vencimiento": "2026-05-07", "articulo": "LEY_19880:59", "requiere_revision": False}, compute)
    assert e["status_correct"] and e["date_correct"] and e["basis_correct"]
    abstain = compute | {"task": "abstain", "expected_status": "needs_review", "expected_due_date": None}
    e = score_e({"fecha_vencimiento": "2026-05-07", "articulo": "LEY_19880:59", "requiere_revision": False}, abstain)
    assert not e["status_correct"] and "date_correct" not in e


def test_score_f_and_wer() -> None:
    assert word_error_rate("a b c d", "a b c d") == 0.0
    assert word_error_rate("a b c d", "a x c") == 0.5
    row = {"variant": "scan_degraded", "gold_label": "recurso_ordinario", "gold_sublabel": "apelacion"}
    assert score_f({"clase": "recurso_ordinario", "subclase": "apelacion"}, row)["sublabel_correct"]


def _load_builder():
    spec = importlib.util.spec_from_file_location("build_v3_suite", ROOT / "scripts/build_v3_suite.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.mark.skipif(not MANIFEST.is_file(), reason="v3 suite not built")
def test_v3_suite_is_frozen_and_complete() -> None:
    builder = _load_builder()
    assert builder.check(MANIFEST.parent) == []
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    tracks = manifest["tracks"]
    assert set(tracks) == set("ABCDEF")
    assert manifest["total_items"] >= 750
    assert manifest["cross_track_near_duplicates"] == 0
    assert manifest["stats"]["track_a_zero_citation_share"] >= 0.40
    rows = {t: [json.loads(line) for line in (ROOT / e["path"]).read_text(encoding="utf-8").splitlines()]
            for t, e in tracks.items()}
    assert len(rows["B"]) >= 150
    assert {"dev_2023_2024", "holdout_2025_2026"} <= {r["split"] for r in rows["B"]}
    for row in rows["B"]:
        assert not residual_pii(row["consulta"]), row["id"]
        annotation = row["annotation"]
        assert (row["gold_sentido"] is not None) == (
            annotation["sentido_agreement"] and not annotation["pass2"]["label_problem"]
        ), row["id"]
        assert row["source_url"].startswith("https://www.dt.gob.cl/")
    assert len({r["id"] for t in rows.values() for r in t}) == manifest["total_items"]
    traps = Counter(r["trap_type"] for r in rows["C"] if r["variant"] == "trap")
    assert len(traps) == 6
    assert {r["task"] for r in rows["E"]} == {"compute", "abstain"}
    assert all((ROOT / r["pdf_path"]).is_file() for r in rows["F"])


PDF_TEXT = """Departamento Jurídico
E000002(0000)2099
DICTAMEN N°:
ACTUACIÓN:
Fija doctrina.
MATERIA:
Estatuto de Salud. Asignación de desempeño difícil.
RESUMEN:
La asignación de desempeño difícil le corresponde
a los funcionarios destinados a establecimientos calificados.
FUENTES: Artículos 28, 29 y 30 Ley N°19.378.
SANTIAGO,

1

2 1 ENE 2099

DE:

DIRECTOR NACIONAL DEL TRABAJO

A:

SR. SECRETARIO GENERAL
CORPORACIÓN MUNICIPAL DE SAN FERNANDO
SAN FERNANDO

Mediante Oficio del antecedente 5) Ud. ha solicitado a esta Dirección un
pronunciamiento referido a si resulta procedente el pago de la asignación
a funcionarios destinados a trabajos extraordinarios. Al respecto, cumplo con informar a Ud. lo siguiente:

En primer lugar, la ley regula la asignación.

Saluda atentamente a Ud.,
"""


def test_dt_parser_pdf_text_layer() -> None:
    page = _page("<p>estatuto salud, asignación desempeño difícil,</p>", title="Dictamen N°0001/00")
    doc = parse_dt_page(page, doc_id="3", source_url="", pdf_text=PDF_TEXT, pdf_bytes=b"%PDF-1.6")
    assert doc.text_source == "pdf_text_layer" and len(doc.sha256_pdf) == 64
    assert doc.actuacion_label == "fija_criterio"
    assert doc.resumen.startswith("La asignación de desempeño difícil le corresponde a los funcionarios")
    assert doc.body.startswith("Mediante Oficio del antecedente 5) Ud. ha solicitado a esta Dirección un pronunciamiento")
    assert "SECRETARIO" not in doc.body and "Saluda" not in doc.body
    query = consultation_text(doc.body)
    assert query.endswith("trabajos extraordinarios.")
    assert classify_sentido(doc.resumen) == "favorable"
