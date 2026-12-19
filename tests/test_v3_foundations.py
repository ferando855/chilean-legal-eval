"""Regression tests for the v3 revalidation fixes (parser, runner, schema, arms, tools)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from legal_eval.index import LegalCodeIndex
from legal_eval.prompts import build_response_format, load_taxonomy
from legal_eval.runner import (
    VALID_CONDITIONS,
    _find_hallucinated_citations,
    _normalize_cited_uid,
)
from legal_eval.tools import EXTENDED_TOOLS_SPEC, LEGAL_TOOLS_SPEC, LegalToolExecutor

ROOT = Path(__file__).resolve().parents[1]
CODES = ROOT / "data" / "codes"


@pytest.fixture(scope="module")
def index() -> LegalCodeIndex:
    return LegalCodeIndex(CODES)


def _audit(index: LegalCodeIndex, text: str) -> list[tuple[str | None, str | None, str]]:
    return [(c["uid"], c["subpart"], c["category"]) for c in index.check_citations(text)["citations"]]


@pytest.mark.parametrize("text, uid", [
    ("según el art. 2446 CC, la transacción", "CC:2446"),
    ("conforme al artículo 1545 CC.", "CC:1545"),
    ("el art. 446 CT, en cuanto a la demanda", "C_TRAB:446"),
])
def test_short_code_alias_is_not_an_article_letter(index, text, uid):
    assert _audit(index, text) == [(uid, None, "valid_vigente")]


@pytest.mark.parametrize("context", [
    "Código Tributario y Código del Trabajo",
    "Código del Trabajo y Código Tributario",
    "art. 5 del DL 830 y art. 2 del Código del Trabajo",
])
def test_ct_is_ambiguous_with_competing_codes(index, context):
    text = f"{context}, según el art. 8 del C.T."
    assert _audit(index, text)[-1] == (None, None, "ambiguous_code")
    assert _audit(index, text + " (Código Tributario)")[-1][0] == "DL_830:8"
    assert _audit(index, text + " (Código del Trabajo)")[-1][0] == "C_TRAB:8"


def test_ct_context_is_local_and_carries_to_relative_references(index):
    text = ("Código Tributario (C.T.), art. 8 del C.T. y art. 5 del mismo Código.\n\n"
            "Art. 446 CT. OTROSÍ: art. 8 del C.T. (Código Tributario).")
    assert [uid for uid, _, _ in _audit(index, text)] == ["DL_830:8", "DL_830:5", "C_TRAB:446", "DL_830:8"]


def test_lettered_articles_still_parse(index):
    assert _audit(index, "art. 18 a de la Ley 18.101") == [("LEY_18101:18-a", None, "valid_vigente")]


def test_singular_inciso_does_not_swallow_following_articles(index):
    assert _audit(index, "artículos 1458, 1682 inciso final y 1684 del Código Civil") == [
        ("CC:1458", None, "valid_vigente"),
        ("CC:1682", "inciso final", "valid_vigente"),
        ("CC:1684", None, "valid_vigente"),
    ]
    rows = _audit(index, "artículos 148 inciso segundo, 149 y 150 del Código de Procedimiento Civil")
    # CPC:148 has a single paragraph: the second inciso is legitimately absent.
    assert rows == [
        ("CPC:148", "inciso segundo", "not_found"),
        ("CPC:149", None, "valid_vigente"),
        ("CPC:150", None, "valid_vigente"),
    ]


def test_inciso_lists_keep_their_notation(index):
    assert [row[1] for row in _audit(index, "artículo 189 incisos primero y segundo del CPC")] == [
        "inciso primero", "inciso segundo",
    ]
    assert [row[1] for row in _audit(index, "artículo 768 inciso 2° y 3° del CPC")] == ["inciso 2°", "inciso 3°"]
    assert [row[0] for row in _audit(index, "artículo 66 inciso 2, 67 y 68 del CPC")] == [
        "CPC:66", "CPC:67", "CPC:68",
    ]


@pytest.mark.parametrize("raw, expected", [
    ("CPC:464", "CPC:464"),
    ("cc:1.698", "CC:1698"),
    ("c_trab:446", "C_TRAB:446"),
    ("LEY_19968:57", "LEY_19968:57"),
    ("ley_18101:18-a", "LEY_18101:18-a"),
    ("Código del Trabajo:168", "C_TRAB:168"),
    ("C_AGUAS:56°", "C_AGUAS:56"),
    ("sin formato", "sin formato"),
])
def test_cited_uid_normalization_covers_whole_catalog(raw, expected):
    assert _normalize_cited_uid(raw) == expected


def test_hallucination_check_accepts_non_civil_codes(index):
    assert _find_hallucinated_citations(["c_trab:446", "LEY_19968:57", "C_COM:3"], index) == []
    assert _find_hallucinated_citations(["C_TRAB:99999", "XYZ:1"], index) == ["C_TRAB:99999", "XYZ:1"]


def test_v2_schema_requests_cited_articles():
    taxonomy = load_taxonomy(ROOT / "configs" / "taxonomy_v2.yaml")
    schema = build_response_format(taxonomy)["json_schema"]["schema"]
    assert "cited_articles" in schema["required"]


def test_graph_rag_condition_hops_from_search_hits(index):
    assert "B1_graph_rag" in VALID_CONDITIONS
    query = (
        "El trabajador fue despedido sin expresión de causa y demanda indemnización sustitutiva "
        "del aviso previo y por años de servicio, con recargo legal."
    )
    plain = [a.uid for a in index.retrieve_hybrid(query, top_k=5)]
    graph = index.retrieve_graph_rag(query, top_k=5, hop_budget=3)
    assert [a.uid for a in graph[:5]] == plain
    hops = [a for a in graph[5:] if a.source == "graph"]
    assert hops and not {a.uid for a in hops} & set(plain)


def test_extended_tools_are_exposed_and_executable(index):
    names = {tool["function"]["name"] for tool in EXTENDED_TOOLS_SPEC}
    assert {"check_citations", "get_cross_references", "list_deadlines", "calculate_deadline"} <= names
    assert len(LEGAL_TOOLS_SPEC) == 3
    executor = LegalToolExecutor(index)
    text, uids = executor.execute("check_citations", {"text": "art. 945 del Código Civil"})
    assert json.loads(text)["citations"][0]["category"] == "derogado" and uids == ["CC:945"]
    text, uids = executor.execute("get_cross_references", {"code": "CPC", "article": "680", "direction": "outgoing"})
    assert "C_AGUAS:56" in uids
    text, _ = executor.execute(
        "calculate_deadline",
        {"deadline_id": "cpc_contestacion_ordinario", "start_date": "2026-09-10", "context": {"multiple_parties": True}},
    )
    assert json.loads(text)["status"] == "needs_review"
    text, _ = executor.execute("calculate_deadline", {"deadline_id": "x", "start_date": "2026-01-01", "context": {"bad": 1}})
    assert text.startswith("Error")
