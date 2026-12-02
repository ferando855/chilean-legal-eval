"""Unit tests for BCN ingestion, citation extraction, hybrid index, schema parser, and metrics."""

from __future__ import annotations

import json
from pathlib import Path

from legal_eval.bcn_ingest import clean_bcn_html, normalize_article_num
from legal_eval.index import LegalCodeIndex, extract_citations
from legal_eval.metrics import bootstrap_macro_f1_ci, exact_mcnemar, holm_bonferroni
from legal_eval.prompts import load_taxonomy, parse_classification_json
from legal_eval.tools import LegalToolExecutor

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
