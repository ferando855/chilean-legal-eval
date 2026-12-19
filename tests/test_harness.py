"""Unit tests for BCN ingestion, citation extraction, hybrid index, schema parser, and metrics."""

from __future__ import annotations

import hashlib
import json
import re
import sqlite3
from contextlib import closing
from importlib.resources import files
from pathlib import Path

import numpy as np
import pytest
import yaml

from legal_eval.bcn_ingest import (
    article_status,
    clean_bcn_html,
    load_corpus_articles,
    normalize_article_num,
    parse_norma_json,
    subpart_repealed,
)
from legal_eval.graph import parse_citations
from legal_eval.index import LegalCodeIndex, extract_citations, format_articles_block
from legal_eval.metrics import bootstrap_macro_f1_ci, exact_mcnemar, holm_bonferroni
from legal_eval.prompts import load_taxonomy, parse_classification_json
from legal_eval.tools import LEGAL_TOOLS_SPEC, LegalToolExecutor

ROOT = Path(__file__).resolve().parent.parent


def test_clean_bcn_html_strips_midword_notes() -> None:
    raw = (
        '<div><div class="p">&nbsp; 3° ) Deroga<span class="n" id="n_1">'
        '<a href="navegar?idNorma=1">LEY 19665<br>Art. 11</a></span>do.</div>'
        '<div class="p">De las dema<span class="n" id="n_2">LEY 19665</span>ndas civiles.</div></div>'
    )
    cleaned = clean_bcn_html(raw)
    assert "Derogado." in cleaned
    assert "demandas civiles." in cleaned
    assert "19665" not in cleaned


def test_normalize_article_num() -> None:
    assert normalize_article_num("1.683") == "1683"
    assert normalize_article_num("79", "bis") == "79 bis"
    assert normalize_article_num("Final") == "final"


def test_extract_citations() -> None:
    txt = (
        "Conforme a los artículos 1682 y 1683 del Código Civil, art. 464 N° 7 del CPC, "
        "artículos 303 N° 4 y 305 del CPC, arts. 195 y 196 del COT y "
        "artículos 152 a 154 del Código de Procedimiento Civil."
    )
    cits = extract_citations(txt)
    assert ("CC", "1682") in cits
    assert ("CC", "1683") in cits
    assert ("CPC", "464") in cits
    assert ("CPC", "303") in cits
    assert ("CPC", "305") in cits
    assert ("COT", "195") in cits
    assert ("COT", "196") in cits
    assert ("CPC", "152") in cits
    assert ("CPC", "153") in cits
    assert ("CPC", "154") in cits


def test_bcn_hyphen_and_letter_articles_no_collision() -> None:
    idx = LegalCodeIndex(ROOT / "data/codes")
    a1792 = idx.get_article("CC", "1792")
    a1792_8 = idx.get_article("CC", "1792-8")
    a225_2 = idx.get_article("CC", "225-2")
    assert a1792 is not None and a1792_8 is not None and a225_2 is not None
    assert a1792.text.startswith("Art. 1792.")
    assert a1792_8.text.startswith("Art. 1792-8.")
    assert a1792.text != a1792_8.text
    assert idx.get_article("CC", "1792 foo") is None


def test_tool_executor_full_cot196_and_malformed_args() -> None:
    idx = LegalCodeIndex(ROOT / "data/codes")
    exe = LegalToolExecutor(idx)
    res, uids = exe.execute("get_article", {"code": "COT", "article": "196"})
    assert uids == ["COT:196"]
    assert "14)" in res and "18)" in res

    err1, u1 = exe.execute("search_code", "[]")
    assert "Error" in err1 and u1 == []
    err2, u2 = exe.execute("search_code", '{"query": "abandono", "top_k": "dos"}')
    assert "Error" in err2 and u2 == []


def test_index_lookup_neighbors_and_bm25() -> None:
    idx = LegalCodeIndex(ROOT / "data/codes")
    art = idx.get_article("COT", "195")
    assert art is not None
    assert "implicancia" in art.text.lower()

    nbrs = idx.get_neighbors("CPC", "152", window=1)
    uids = [a.uid for a in nbrs]
    assert "CPC:152" in uids
    assert len(uids) == 3

    hits = idx.search_bm25("abandono del procedimiento seis meses", code="CPC", top_k=5)
    hit_uids = [u for u, _ in hits]
    assert "CPC:152" in hit_uids


def test_parse_classification_json() -> None:
    tax = load_taxonomy(ROOT / "configs/taxonomy.yaml")
    good = json.dumps(
        {
            "label": "oposicion_excepciones_ejecutivo",
            "sublabel": "prescripcion_ejecutiva",
            "cited_articles": ["CPC:464", "CC:2515"],
            "confidence": 0.94,
            "rationale": "Opone prescripción ejecutiva del art. 464 N° 17 CPC.",
        }
    )
    pred, is_json, is_schema, err = parse_classification_json(f"```json\n{good}\n```", tax)
    assert pred is not None and is_json and is_schema and err is None

    mismatch = json.dumps(
        {
            "label": "recurso_ordinario",
            "sublabel": "implicancia",
            "cited_articles": [],
            "confidence": 0.5,
            "rationale": "Mismatch test.",
        }
    )
    _, is_json2, is_schema2, err2 = parse_classification_json(mismatch, tax)
    assert is_json2 and not is_schema2 and err2 is not None


def test_exact_mcnemar_and_bootstrap() -> None:
    base = {
        f"e{i}": {"gold_label": "a", "pred_label": "a" if i < 2 else "b"}
        for i in range(10)
    }
    aug = {
        f"e{i}": {"gold_label": "a", "pred_label": "a" if i < 9 else "b"}
        for i in range(10)
    }
    res = exact_mcnemar(base, aug)
    assert res["helped"] == 7
    assert res["hurt"] == 0
    assert res["mcnemar_p_value"] < 0.05

    f1, lo, hi = bootstrap_macro_f1_ci(["a", "b", "a", "b"], ["a", "b", "a", "b"], ["a", "b"], n_boot=300)
    assert f1 == 1.0 and lo == 1.0 and hi == 1.0

    adj = holm_bonferroni({"m1": 0.004, "m2": 0.012, "m3": 0.04, "m4": 0.5})
    assert adj["m1"] == 0.016 and adj["m2"] == 0.036 and adj["m3"] == 0.08


def test_gold_dataset_integrity() -> None:
    tax = load_taxonomy(ROOT / "configs/taxonomy.yaml")
    valid_map = {c["id"]: set(c["subclasses"]) for c in tax["classes"]}
    idx = LegalCodeIndex(ROOT / "data/codes")

    for name, expected_n in [
        ("dev.jsonl", 24),
        ("test.jsonl", 120),
        ("hard_normative.jsonl", 36),
        ("v2_expanded.jsonl", 72),
    ]:
        rows = [
            json.loads(line)
            for line in (ROOT / "data/dataset" / name).read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
        assert len(rows) == expected_n
        for r in rows:
            assert r["gold_label"] in valid_map
            assert r["gold_sublabel"] in valid_map[r["gold_label"]]
            for uid in r["gold_articles"]:
                art = idx.get_by_uid(uid)
                assert art is not None, f"Missing {uid} in {r['id']}"
                if name == "v2_expanded.jsonl":
                    assert "derogado" not in art.text.lower()[:40], f"Revoked gold article {uid} in {r['id']}"


def test_taxonomy_has_no_article_number_leakage() -> None:
    import re
    tax_text = (ROOT / "configs/taxonomy.yaml").read_text(encoding="utf-8")
    # Ensure no statutory article citations leak into taxonomy descriptions or subclass IDs
    assert not re.search(r"\bart(?:ículo|\.)\s*\d+", tax_text, re.IGNORECASE)
    assert "art83" not in tax_text and "art80" not in tax_text and "_303" not in tax_text and "_464" not in tax_text


@pytest.fixture(scope="module")
def sprint_index() -> LegalCodeIndex:
    return LegalCodeIndex(ROOT / "data/codes")


@pytest.fixture(scope="module")
def statute_catalog() -> dict:
    return yaml.safe_load((ROOT / "configs/statutes_catalog.yaml").read_text(encoding="utf-8"))


def test_full_corpus_and_statute_catalog(sprint_index: LegalCodeIndex, statute_catalog: dict) -> None:
    statutes = sprint_index.list_statutes()
    expected_codes = {row["code"] for row in statute_catalog["statutes"]}
    assert len(statutes) == len(expected_codes) == 21
    by_code = {row["code"]: row for row in statutes}
    assert set(by_code) == expected_codes
    bundle = files("legal_eval").joinpath("data", "statutes_catalog.yaml")
    assert bundle.read_bytes() == (ROOT / "configs/statutes_catalog.yaml").read_bytes()
    manifest = json.loads((ROOT / "data/codes/manifest.json").read_text(encoding="utf-8"))
    trial = by_code["LEY_20886"]
    assert trial["fecha_version"] == manifest["codes"]["LEY_20886"]["bcn_fecha_version"] == "2021-12-11"
    assert trial["scope"] == "Título I, artículos 1 a 11, sobre tramitación electrónica."
    assert "idVersion=2021-12-11" in sprint_index.get_article("LEY_20886", "1").url_bcn
    assert by_code["C_TRAB"]["fin_vigencia"] == "2027-03-14"
    for record in sprint_index.all_articles():
        assert record["fuero"] == by_code[record["code"]]["fuero"]
    assert len(load_corpus_articles(ROOT / "data/codes")) == 9_608
    assert sum(row["total"] for row in statutes) == 9_608
    assert sum(row["vigente"] for row in statutes) == 8_714
    assert sum(row["derogado"] for row in statutes) == 823
    assert sum(row["parcialmente_derogado"] for row in statutes) == 71
    for statute in statute_catalog["statutes"]:
        code = statute["code"]
        sentinel = statute["sentinel_articles"][0]
        for alias in statute["aliases"]:
            assert extract_citations(f"artículo {sentinel['article_num']} de {alias}") == [
                (code, sentinel["article_num"])
            ], alias
        for sentinel in statute["sentinel_articles"]:
            cite, = sprint_index.check_citations(f"Art. {sentinel['article_num']} de {code}")["citations"]
            assert cite["uid"] == f"{code}:{sentinel['article_num']}"
            assert cite["category"] == sentinel["status"]
    for spec in LEGAL_TOOLS_SPEC:
        assert set(spec["function"]["parameters"]["properties"]["code"]["enum"]) == expected_codes

    with closing(sqlite3.connect(sprint_index.db_path)) as conn:
        assert conn.execute("SELECT COUNT(*) FROM articles").fetchone() == (9_608,)
        assert conn.execute("SELECT COUNT(*) FROM articles_fts").fetchone() == (9_608,)
        status, fuero, raw_notes = conn.execute(
            "SELECT status, fuero, editorial_notes FROM articles WHERE uid = 'CPC:680'"
        ).fetchone()
        assert status == "parcialmente_derogado" and fuero
        assert any("56 del Código de Aguas" in note for note in json.loads(raw_notes))


def _write_test_corpus(directory: Path, rows: list[dict]) -> Path:
    corpus = directory / "fixture.jsonl"
    data = "".join(json.dumps(row) + "\n" for row in rows).encode()
    corpus.write_bytes(data)
    (directory / "manifest.json").write_text(
        json.dumps({
            "corpus_file": corpus.name,
            "corpus_sha256": hashlib.sha256(data).hexdigest(),
            "total_articles": len(rows),
        }),
        encoding="utf-8",
    )
    return corpus


def test_manifest_declared_corpus_and_sqlite_migration(tmp_path: Path, sprint_index: LegalCodeIndex) -> None:
    row = next(row for row in sprint_index.all_articles() if row["uid"] == "CC:1545")
    corpus = _write_test_corpus(tmp_path, [row])
    legacy = tmp_path / "corpus_articles.jsonl"
    legacy.write_bytes(corpus.read_bytes())
    with closing(sqlite3.connect(tmp_path / "codes.sqlite")) as conn:
        conn.execute("CREATE TABLE articles (uid TEXT)")
        conn.execute("INSERT INTO articles VALUES ('stale')")
        conn.commit()

    idx = LegalCodeIndex(tmp_path)
    assert idx.corpus_path == corpus
    assert idx.get_article("CC", "1545").status == "vigente"
    assert idx.get_cross_references("CC", "1545")["outgoing"] == []
    with closing(sqlite3.connect(idx.db_path)) as conn:
        assert conn.execute("SELECT uid FROM articles").fetchall() == [("CC:1545",)]

    corpus.unlink()
    with pytest.raises(FileNotFoundError, match="fixture.jsonl"):
        LegalCodeIndex(tmp_path)
    corpus.write_bytes(legacy.read_bytes() + b" ")
    with pytest.raises(ValueError, match="does not match its manifest"):
        LegalCodeIndex(tmp_path)
    _write_test_corpus(tmp_path, [row, row])
    with pytest.raises(ValueError, match="Duplicate article UID"):
        LegalCodeIndex(tmp_path)
    with closing(sqlite3.connect(idx.db_path)) as conn:
        assert conn.execute("SELECT uid FROM articles").fetchall() == [("CC:1545",)]
    (tmp_path / "manifest.json").unlink()
    with pytest.raises(FileNotFoundError, match="manifest.json"):
        LegalCodeIndex(tmp_path)


def test_structure_must_account_for_every_permanent_article(sprint_index: LegalCodeIndex) -> None:
    regular = {"i": 20, "t": "<div>Art. 1. Disposición permanente.</div>"}
    final = {"i": 8725857, "t": "<div>Artículo Final. El presente Código comenzará a regir.</div>"}
    payload = {
        "html": [
            {"i": 10, "t": "<div>Libro I</div>", "h": [regular]},
            {"i": 30, "t": "<div>Disposiciones Transitorias</div>"},
            final,
        ],
        "estructura": [
            {"i": 10, "n": "Libro I", "t": 0, "h": [{"i": 20, "n": "Artículo 1", "t": 6}]},
            {"i": 30, "n": "Disposiciones Transitorias", "t": 7, "h": [
                {"i": 31, "n": "Artículo 1", "t": 6}
            ]},
            {"i": 8725857, "n": "Artículo FINAL", "t": 6},
        ],
    }
    assert [record.id_parte for record in parse_norma_json("C_COM", payload)] == [20, 8725857]
    payload["html"].pop()
    with pytest.raises(ValueError, match=r"missing idParte=\[8725857\]"):
        parse_norma_json("C_COM", payload)
    final_article = sprint_index.get_article("C_COM", "Artículo Final")
    assert final_article.uid == "C_COM:final"
    assert "idParte=8725857" in final_article.url_bcn


def test_every_corpus_uid_round_trips_with_article_number_variants(sprint_index: LegalCodeIndex) -> None:
    for record in sprint_index.all_articles():
        uid = record["uid"]
        code, identifier = uid.split(":")
        scope, separator, value = identifier.rpartition("/")
        assert value == record["article_num"]
        for variant in (value, value.upper(), value.replace(" ", "-"), value.replace("-", " ")):
            found = sprint_index.get_article(code, f"{scope}{separator}{variant}")
            assert found is not None and found.uid == uid, (uid, variant)

    for query, uid in [
        ("art. 102 A de la Ley 19.968", "LEY_19968:102 a"),
        ("art. 102-A de la Ley 19.968", "LEY_19968:102 a"),
        ("art. 355-A del Código de Comercio", "C_COM:355 a"),
        ("art. 183 AA del CT", "C_TRAB:183-aa"),
        ("art. 323-bis-a del COT", "COT:323 bis a"),
    ]:
        citation, = sprint_index.check_citations(query)["citations"]
        assert citation["uid"] == uid


@pytest.mark.parametrize("marker", ["Inciso derogado.", "INCISO SUPRIMIDO", "[INCISO DEROGADO].", "(Inciso. Eliminado )"])
def test_shared_repeal_marker_grammar(marker: str) -> None:
    assert subpart_repealed(marker)
    assert article_status(marker) == "derogado"
    assert article_status(f"Inciso vigente.\n{marker}") == "parcialmente_derogado"
    prose = "Derogado el reglamento, se aplicará la ley."
    assert not subpart_repealed(prose)
    assert article_status(prose) == "vigente"


@pytest.mark.parametrize(("article", "code", "revoked", "active"), [
    ("44", "C_TRAB", "final", "penúltimo"),
    ("203", "C_TRAB", "séptimo", "sexto"),
    ("59", "LEY_19968", "segundo", "tercero"),
])
def test_bcn_inciso_markers(article, code, revoked, active, sprint_index: LegalCodeIndex) -> None:
    result = sprint_index.check_citations(f"Art. {article} incisos {revoked} y {active} de {code}")
    assert [(c["uid"], c["category"]) for c in result["citations"]] == [
        (f"{code}:{article}", "derogado"), (f"{code}:{article}", "valid_vigente"),
    ]


def test_inciso_positions_and_repealed_stub_subdivisions(sprint_index: LegalCodeIndex) -> None:
    for query, expected_uid in (
        ("Artículo 44 del Código del Trabajo, inciso final", "C_TRAB:44"),
        ("Artículo 44, inciso final, del Código del Trabajo", "C_TRAB:44"),
        ("Artículo 59 de la Ley 19.968, inciso segundo", "LEY_19968:59"),
        ("Artículo 59, inciso segundo, de la Ley 19.968", "LEY_19968:59"),
    ):
        citation, = sprint_index.check_citations(query)["citations"]
        assert (citation["uid"], citation["category"]) == (expected_uid, "derogado")
        assert citation["subpart"] is not None
        assert citation["raw"] == query

    # Trailing inciso before another article's genitive must belong to the following article.
    chained = sprint_index.check_citations(
        "Artículo 44 del Código del Trabajo, inciso primero del artículo 45 del mismo Código"
    )["citations"]
    assert [(c["uid"], c["subpart"]) for c in chained] == [
        ("C_TRAB:44", None),
        ("C_TRAB:45", "inciso primero"),
    ]

    # A wholly-derogated stub without subdivision text must not certify a fabricated subdivision as derogated.
    whole, = sprint_index.check_citations("Art. 945 del CC")["citations"]
    assert (whole["uid"], whole["category"]) == ("CC:945", "derogado")
    unverified, = sprint_index.check_citations("Art. 945 numeral 99 del CC")["citations"]
    assert (unverified["uid"], unverified["category"], unverified["status"]) == ("CC:945", "not_found", None)
    assert "derogado" in unverified["reason"].lower()

    # Spaced-letter corpus identifiers stay consistent between extract_citations and check_citations.
    for query, code, number in (
        ("art. 102 a de la Ley 19.968", "LEY_19968", "102 a"),
        ("art. 355 a del CCom", "C_COM", "355 a"),
    ):
        assert extract_citations(query) == [(code, number)]
        cite, = sprint_index.check_citations(query)["citations"]
        assert (cite["code"], cite["article_num"], cite["category"]) == (code, number, "valid_vigente")

    # CI workflow YAML must remain syntactically valid and install the mcp extra.
    ci = yaml.safe_load((ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8"))
    install_steps = [step for step in ci["jobs"]["test"]["steps"] if step.get("name") == "Install dependencies"]
    assert len(install_steps) == 1 and "--extra mcp" in install_steps[0]["run"]


@pytest.mark.parametrize(("code", "number", "law"), [
    ("C_COM", "11", "18802"), ("C_COM", "180", "19755"), ("C_COM", "622", "18092"),
    ("CPC", "66", "20774"),
])
def test_explicit_repealed_inciso_from_bcn_note(code, number, law, sprint_index: LegalCodeIndex) -> None:
    result = sprint_index.check_citations(
        f"Art. {number} de {code}; art. {number} incisos 1°, 2° y 3° de {code}"
    )
    article, active, repealed, absent = result["citations"]
    assert [c["category"] for c in (article, active, repealed, absent)] == [
        "parcialmente_derogado", "valid_vigente", "derogado", "not_found",
    ]
    assert law in repealed["reason"]
    assert repealed["reason"] in repealed["editorial_notes"]
    assert sprint_index.get_article(code, number).warning
    with closing(sqlite3.connect(sprint_index.db_path)) as conn:
        notes, = conn.execute(
            "SELECT repealed_inciso_notes FROM articles WHERE uid = ?", (f"{code}:{number}",)
        ).fetchone()
    assert json.loads(notes) == {"2": repealed["reason"]}


def test_book_scope_and_transitory_citations(sprint_index: LegalCodeIndex) -> None:
    for query in (
        "Artículo 1 del Código de Comercio, Libro IV",
        "Libro IV del Código de Comercio, artículo 1",
        "art. 1 del Libro IV del CCom",
        "Código de Comercio, Libro IV: art. 1",
        "art. 1 del Código de Comercio (Libro IV)",
    ):
        citation, = sprint_index.check_citations(query)["citations"]
        assert (citation["uid"], citation["category"]) == ("C_COM:libro-iv/1", "derogado")
        assert citation["raw"] == query
        assert extract_citations(query) == [("C_COM", "libro-iv/1")]
    ordinary, = sprint_index.check_citations("Art. 1 del CCom")["citations"]
    assert (ordinary["uid"], ordinary["category"]) == ("C_COM:1", "valid_vigente")
    for query in (
        "Ley 20.886, artículo 1° transitorio",
        "Ley 20.886, art. 1 transitorio",
        "Ley 20.886, artículo 1° (transitorio)",
        "Ley 20.886, artículo 1° de las disposiciones transitorias",
        "Disposiciones transitorias de la Ley 20.886, artículo 1°",
        "Ley 20.886, artículo primero transitorio",
        "Ley 20.886, art. transitorio 1",
        "Art. 1 transitoria de la Ley 20.886",
    ):
        citation, = sprint_index.check_citations(query)["citations"]
        assert citation["code"] == "LEY_20886" and citation["uid"] is None
        assert citation["category"] == "not_found" and "fuera de cobertura" in citation["warning"]
        assert citation["raw"] == query
        assert extract_citations(query) == []
        hits = sprint_index.retrieve_hybrid(query, code="LEY_20886", expand_graph_hops=1)
        assert all(article.source not in {"citation", "graph"} for article in hits)
    transitory_range = sprint_index.check_citations("Ley 20.886, arts. 1° y 2° transitorios")["citations"]
    assert [(c["article_num"], c["uid"], c["category"]) for c in transitory_range] == [
        ("1", None, "not_found"), ("2", None, "not_found"),
    ]
    ordinary, = sprint_index.check_citations("Ley 20.886, art. 1")["citations"]
    assert (ordinary["uid"], ordinary["category"]) == ("LEY_20886:1", "valid_vigente")


def test_amendments_resolve_against_the_target_statute(sprint_index: LegalCodeIndex) -> None:
    outgoing = sprint_index.get_cross_references("LEY_19968", "120", limit=100)["outgoing"]
    assert all(edge["target_uid"] != "LEY_19968:37" for edge in outgoing)
    assert any(edge["target_uid"] == "COT:37" and edge["ref_type"] == "cross_code" for edge in outgoing)
    assert not any(
        edge["ref_type"] == "internal"
        for edge in sprint_index.get_cross_references("LEY_19968", "121", limit=100)["outgoing"]
    )
    text = (
        "Artículo 1. Introdúcense las siguientes modificaciones en el Código Orgánico de Tribunales:\n"
        "1) Reemplázase el artículo 37.\n"
        "2) Modificaciones en la Ley 16.618:\n"
        "Suprímese el artículo 37.\n"
        "3) Introdúcense las siguientes modificaciones en el CPC:\n"
        "Reemplázase el artículo 37."
    )
    mentions = list(parse_citations(text, source_uid="LEY_19968:1", skip_heading=True))
    assert [cite.uid for cite in mentions] == ["COT:37", None, "CPC:37"]


@pytest.mark.parametrize("invalid_field", ["legacy", "corpus_sha256", "article_count", "dim", "uids"])
def test_stale_embeddings_fall_back_with_warning(
    invalid_field, tmp_path: Path, sprint_index: LegalCodeIndex,
) -> None:
    rows = [row for row in sprint_index.all_articles() if row["uid"] in {"CC:1545", "C_AGUAS:56"}]
    _write_test_corpus(tmp_path, rows)
    index = LegalCodeIndex(tmp_path)
    assert not index.has_dense_index and index.dense_index_warning is None
    uids = [row["uid"] for row in rows]
    index.save_embeddings(uids, np.eye(len(uids), dtype=np.float32), "test-model")
    index = LegalCodeIndex(tmp_path)
    assert index.has_dense_index and index.embedding_model_name == "test-model"
    assert index.search_dense(np.ones(len(uids)), code="C_AGUAS")[0][0] == "C_AGUAS:56"

    with np.load(index.emb_path, allow_pickle=False) as archive:
        data = dict(archive)
    manifest = json.loads((tmp_path / "manifest.json").read_text())
    assert data["corpus_sha256"].item() == manifest["corpus_sha256"]
    assert data["article_count"].item() == len(uids)
    assert data["dim"].item() == len(uids)
    if invalid_field == "legacy":
        data = {key: data[key] for key in ("uids", "embeddings", "model_name")}
    else:
        data[invalid_field] = {
            "corpus_sha256": "stale", "article_count": 4163, "dim": 14, "uids": uids[:1],
        }[invalid_field]
    np.savez_compressed(index.emb_path, **data)

    index = LegalCodeIndex(tmp_path)
    assert not index.has_dense_index and index.embedding_model_name is None
    assert "BM25" in index.dense_index_warning
    result, = index.retrieve_hybrid("pozos", query_embedding=np.ones(len(uids)), code="C_AGUAS")
    assert (result.uid, result.source) == ("C_AGUAS:56", "bm25")
    assert index.dense_index_warning in result.warning
    message, empty = LegalToolExecutor(index).execute("search_code", {"query": "zzzzzx", "code": "C_AGUAS"})
    assert not empty and index.dense_index_warning in message


def test_search_reports_gradual_entry_note(sprint_index: LegalCodeIndex) -> None:
    result, = sprint_index.retrieve_hybrid("art. 22 del CT", top_k=1)
    assert result.uid == "C_TRAB:22"
    assert "gradual" in result.warning and "cuarenta y dos horas al tercer año" in result.warning
    message, uids = LegalToolExecutor(sprint_index).execute("search_code", {
        "query": "art. 22 del CT", "code": "C_TRAB", "top_k": 1,
    })
    assert uids == ["C_TRAB:22"] and "Nota de vigencia" in message and "gradual" in message


_VALID = "valid_vigente"
_ACCEPTANCE_CASES = {
    "01": [("CPC:680", "N° 9", _VALID), ("CC:945", None, "derogado"), ("C_AGUAS:56", None, _VALID)],
    "02": [("CPC:464", "N° 17", _VALID), ("LEY_18092:98", None, _VALID), ("LEY_18092:107", None, _VALID),
           ("CC:2515", None, _VALID)],
    "03": [("LEY_18101:18-a", "N° 3", _VALID)],
    "04": [("LEY_20886:7", None, _VALID), ("LEY_20886:8", None, _VALID)],
    "05": [("C_TRAB:420", "letra a)", _VALID), ("C_TRAB:446", None, _VALID), ("C_TRAB:432", None, _VALID)],
    "06": [("LEY_19968:8", "N° 4", _VALID), ("LEY_19968:57", None, _VALID), ("LEY_19968:27", None, _VALID)],
    "07": [("CPC:768", "N° 5", _VALID)],
    "08": [("COT:195", "N° 1", _VALID)],
    "09": [("C_COM:3", "N° 1", _VALID), ("C_COM:2", None, _VALID), ("CC:1545", None, _VALID)],
    "10": [("CPC:680", None, "parcialmente_derogado"), ("CPC:680", "N° 5", "derogado"),
           ("CPC:680", "N° 7", _VALID)],
    "11": [("CPC:152", None, _VALID), ("CPC:153", None, _VALID), ("CPC:154", None, _VALID),
           ("CPC:155", None, _VALID), (None, None, "ambiguous_code")],
    "12": [("CC:1792-8", "N° 1", _VALID), ("CC:9999", None, "not_found")],
}


@pytest.mark.parametrize("case_number", _ACCEPTANCE_CASES)
def test_sprint_citation_acceptance(case_number: str, sprint_index: LegalCodeIndex) -> None:
    spec = (ROOT / "docs/sprint1-legal-spec.md").read_text(encoding="utf-8")
    row = next(line for line in spec.splitlines() if line.startswith(f"| **{case_number} · "))
    text = "\n\n".join(re.findall(r"«([^»]+)»", row.split("|")[1]))
    result = sprint_index.check_citations(text)
    citations = result["citations"]
    expected = _ACCEPTANCE_CASES[case_number]
    assert [(row["uid"], row["subpart"], row["category"]) for row in citations] == expected
    for row in citations:
        assert row["raw_span"] == row["raw"] == text[row["start"]:row["end"]]
        if row["category"] in {_VALID, "derogado", "parcialmente_derogado"}:
            assert "idParte=" in row["source_url"] and "idVersion=" in row["source_url"]
        if row["category"] == "ambiguous_code":
            assert row["article_num"] == "8" and row["source_url"] is None
        elif row["category"] == "not_found":
            assert "idNorma=172986" in row["source_url"]
    categories = [category for _, _, category in expected]
    assert result["summary"] == {
        **{category: categories.count(category)
           for category in (_VALID, "derogado", "parcialmente_derogado", "not_found", "ambiguous_code")},
        "has_derogated": any(category in categories for category in ("derogado", "parcialmente_derogado")),
        "has_not_found": "not_found" in categories,
    }
    assert extract_citations(text) == list(dict.fromkeys(
        tuple(uid.split(":", 1)) for uid, _, _ in expected if uid
    ))


def test_citation_boundaries_ranges_and_unsupported_statute(sprint_index: LegalCodeIndex) -> None:
    text = (
        "Ley N.º 18.101, arts. 18‑A al 18 C. Código Orgánico de Tribunales: art. 323 bis a. "
        "Art. 129 bis 1 a del Código de Aguas; art. 18-K de la Ley 18.101; "
        "art. 420 del C.T. (Código Tributario); art. 8 del CCXX. "
        "OTROSÍ: art. 5 del mismo Código."
    )
    cites = sprint_index.check_citations(text)["citations"]
    assert [c["uid"] for c in cites] == [
        "LEY_18101:18-a", "LEY_18101:18-b", "LEY_18101:18-c", "COT:323 bis a",
        "C_AGUAS:129 bis 1 a", "LEY_18101:18-k", "DL_830:420", None, None,
    ]
    assert [c["category"] for c in cites[-3:]] == ["not_found", "ambiguous_code", "ambiguous_code"]
    assert extract_citations("arts. 152-155 del CPC") == [("CPC", str(i)) for i in range(152, 156)]
    assert extract_citations("Registro 42 y 43, cpcivil, accesorio y Ley 18.101") == []
    assert sprint_index.check_citations("")["citations"] == []
    parts = sprint_index.check_citations("art. 680 N° 5 y N° 7 del CPC")["citations"]
    assert [c["category"] for c in parts] == ["derogado", _VALID]
    absent, = sprint_index.check_citations("art. 680 N° 99 del CPC")["citations"]
    assert absent["category"] == "not_found"
    parts = sprint_index.check_citations("números 5 y 7 del artículo 680 del CPC")["citations"]
    assert [c["category"] for c in parts] == ["derogado", _VALID]
    parts = sprint_index.check_citations("incisos primero y 99 del artículo 680 del CPC")["citations"]
    assert [c["category"] for c in parts] == [_VALID, "not_found"]


def test_directed_reference_graph(sprint_index: LegalCodeIndex, statute_catalog: dict) -> None:
    index = sprint_index
    links = index.get_cross_references("CPC", "680")
    assert links["article"]["uid"] == "CPC:680"
    outgoing = {(e["target_uid"], e["ref_type"]): e for e in links["outgoing"]}
    historical = outgoing["CC:945", "cross_code"]
    assert (historical["basis"], historical["from_subpart"], historical["status"]) == (
        "literal", "N° 9", "derogado",
    )
    editorial = outgoing["C_AGUAS:56", "editorial_note"]
    assert (editorial["basis"], editorial["from_subpart"], editorial["derived_from_catalog"]) == (
        "nota_bcn", "N° 9", False,
    )
    incoming = index.get_cross_references("C_AGUAS", "56", direction="incoming", limit=50)
    assert incoming["outgoing"] == []
    assert any(e["source_uid"] == "CPC:680" and e["target_uid"] == "C_AGUAS:56" for e in incoming["incoming"])
    relatives = index.get_cross_references("COT", "195", direction="outgoing", limit=1)["outgoing"]
    assert len(relatives) == 1 and relatives[0]["target_uid"] == "COT:196"
    assert "artículo siguiente" in relatives[0]["raw_span"]
    assert ("COT:196", "internal") not in outgoing
    assert index.get_cross_references("CC", "9999") == {"article": None, "outgoing": [], "incoming": []}

    with closing(sqlite3.connect(index.db_path)) as conn:
        assert conn.execute("PRAGMA foreign_key_check").fetchall() == []
        assert conn.execute("SELECT COUNT(*) FROM article_refs WHERE source_uid = target_uid").fetchone() == (0,)
        assert {row[1] for row in conn.execute("PRAGMA index_list(article_refs)")} >= {
            "article_refs_source", "article_refs_target"
        }
        evidence = {
            (source, target, basis)
            for source, target, basis in conn.execute("SELECT source_uid, target_uid, basis FROM article_refs")
        }
        for reference in statute_catalog["canonical_cross_refs"]:
            assert (reference["from"], reference["to"], reference["basis"]) in evidence


@pytest.mark.parametrize(
    ("query", "targets"),
    [
        ("art. 680 N° 9 del CPC", ["CC:945", "C_AGUAS:56"]),
        ("art. 107 de la Ley 18.092", ["LEY_18092:98", "LEY_18092:100"]),
        ("art. 18-A N° 3 de la Ley 18.101", ["LEY_18101:18-c"]),
        ("art. 432 del CT", ["CPC:1"]),
        ("art. 57 de la LTF", ["CPC:254", "LEY_19968:106"]),
        ("art. 27 de la LTF", ["CPC:1"]),
        ("art. 768 N° 5 del CPC", ["CPC:170"]),
        ("art. 195 N° 1 del COT", ["COT:196"]),
        ("art. 2 del CCom", ["CC:1545"]),
        ("art. 680 N° 7 del CPC", ["CC:2515"]),
    ],
)
def test_retrieve_one_hop_for_cited_division(
    query: str, targets: list[str], sprint_index: LegalCodeIndex,
) -> None:
    result = sprint_index.retrieve_hybrid(query, expand_graph_hops=2, top_k=len(targets) + 2)
    assert result[0].source == "citation"
    assert [article.uid for article in result if article.source == "graph"] == targets
    assert len(result) <= len(targets) + 2
    assert len({article.uid for article in result}) == len(result)
    assert not any(article.source == "graph" for article in sprint_index.retrieve_hybrid(query, top_k=5))


def test_repealed_retrieval_and_format_character_budget(sprint_index: LegalCodeIndex) -> None:
    graph_hits = sprint_index.retrieve_hybrid(
        "art. 680 N° 9 del CPC", include_derogated=False, expand_graph_hops=1,
    )
    assert [hit.uid for hit in graph_hits if hit.source == "graph"] == ["C_AGUAS:56"]
    assert all(hit.uid != "CC:945" for hit in graph_hits)
    articles = sprint_index.retrieve_hybrid("art. 945 del CC", include_derogated=False)
    assert articles[0].uid == "CC:945" and articles[0].warning
    assert all(article.status != "derogado" for article in articles[1:])
    assert all(
        article.status != "derogado"
        for article in sprint_index.retrieve_hybrid(
            "art. 945 del CC", include_explicit_citations=False, include_derogated=False,
        )
    )
    partial = sprint_index.get_article("CPC", "680")
    text = format_articles_block([articles[0], partial], max_chars=6_000)
    assert "[CC:945] [DEROGADO]" in text and "Notas editoriales" in text
    assert "56 del Código de Aguas" in text
    assert len(format_articles_block([partial], max_chars=250)) <= 250
    assert len(format_articles_block([], max_chars=5)) <= 5
