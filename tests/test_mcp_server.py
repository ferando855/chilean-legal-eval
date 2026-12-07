import asyncio
import json
import shutil
import sys
from contextlib import asynccontextmanager
from dataclasses import asdict
from datetime import date, timedelta
from pathlib import Path

import pytest
from anyio import fail_after
from mcp.client.session import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client

from legal_eval import catalog, mcp_server

_CODES_DIR = Path(__file__).resolve().parents[1] / "data" / "codes"
_PRIVATE_PATH = "/" + "/".join(("Users", "private-account", "data", "codes.sqlite"))


class StubIndex:
    dense_index_warning = None
    has_dense_index = False
    article = mcp_server.RetrievedArticle(
        uid="CPC:768",
        code="CPC",
        article_num="768",
        fuero="civil",
        status="vigente",
        hierarchy=["Libro Tercero"],
        text="Casación " * 900,
        editorial_notes=["Nota de LeyChile"],
        url_bcn="https://www.bcn.cl/leychile/navegar?idNorma=22740",
        score=0.9,
        source="citation",
    )

    def __init__(self, codes_dir):
        assert codes_dir.is_absolute()
        self.codes_dir = codes_dir

    def list_statutes(self):
        return [{"code": "CPC", "total": 2, "official_name": self.codes_dir.name}]

    def get_article(self, code, article):
        if article == "error":
            raise RuntimeError(f"Unable to open SQLite index {_PRIVATE_PATH}")
        assert code == "CPC"
        return self.article if article == "768" else None

    def retrieve_hybrid(
        self, query, *, code, include_derogated, include_explicit_derogated, expand_graph_hops, top_k
    ):
        assert (query, code) == ("casación en la forma", "CPC")
        assert (include_derogated, expand_graph_hops, top_k) in {
            (True, 1, 10),
            (False, 0, 1),
        }
        assert include_explicit_derogated == include_derogated
        return [self.article] * top_k

    def get_cross_references(self, code, article, *, direction, limit):
        assert (code, article) == ("CPC", "768")
        assert (direction, limit) in {("outgoing", 10), ("outgoing", 15)}
        return {
            "article": asdict(self.article),
            "outgoing": [
                {"source_uid": "CPC:768", "target_uid": "CPC:170", "basis": "literal"}
            ],
            "incoming": [],
        }

    def get_neighbors(self, code, article, *, window):
        assert (code, article, window) == ("CPC", "768", 3)
        return [self.article]

    def check_citations(self, text):
        assert text == "  art. 945 del Código Civil"
        return {
            "summary": {"has_derogated": True},
            "citations": [
                {
                    "uid": "CC:945",
                    "status": "derogado",
                    "start": 2,
                    "end": len(text),
                    "raw": text[2:],
                }
            ],
        }


@asynccontextmanager
async def _session(codes_dir, *, explicit_dir=None, use_real_index=False):
    args = ["-m", "legal_eval.mcp_server"] if use_real_index else [str(Path(__file__).resolve())]
    if explicit_dir is not None:
        args.extend(["--codes-dir", str(explicit_dir)])
    params = StdioServerParameters(
        command=sys.executable,
        args=args,
        env={"CHILEAN_LEGAL_CODES_DIR": str(codes_dir)},
    )
    with fail_after(20):
        async with stdio_client(params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                yield session


async def _payload(session, tool, **kwargs):
    result = await session.call_tool(tool, kwargs)
    message = result.model_dump(by_alias=True)
    assert not message.get("isError"), message
    structured = message.get("structuredContent")
    return structured if structured is not None else json.loads(result.content[0].text)


def test_factory_registers_eight_tools_without_loading_the_index(monkeypatch):
    def unexpected_index(*args):
        pytest.fail("Listing tools should not initialize the index")

    monkeypatch.setattr(mcp_server, "LegalCodeIndex", unexpected_index)
    tools = asyncio.run(mcp_server.create_mcp_server().list_tools())
    assert {tool.name for tool in tools} == {
        "list_statutes",
        "get_article",
        "search_statutes",
        "get_cross_references",
        "get_neighbor_articles",
        "check_citations",
        "list_deadlines",
        "calculate_deadline",
    }
    assert all(tool.description for tool in tools)


def test_stdio_executes_the_statutory_corpus_tools(tmp_path):
    async def run():
        async with _session(
            tmp_path / "env", explicit_dir=tmp_path / "explicit"
        ) as session:
            statutes = await _payload(session, "list_statutes")
            assert statutes == {
                "statutes": [{"code": "CPC", "total": 2, "official_name": "explicit"}]
            }

            article = await _payload(
                session, "get_article", code="CPC", article="768", include_refs=True
            )
            assert article["uid"] == "CPC:768"
            assert article["fuero"] == "civil" and article["status"] == "vigente"
            assert article["editorial_notes"] == ["Nota de LeyChile"]
            assert len(article["text"]) <= 6000 and article["text"].endswith("…")
            assert article["cross_references"][0]["target_uid"] == "CPC:170"
            without_refs = await _payload(
                session, "get_article", code="CPC", article="768"
            )
            assert "cross_references" not in without_refs
            missing = await _payload(session, "get_article", code="CPC", article="9999")
            assert missing["found"] is False

            search = await _payload(
                session,
                "search_statutes",
                query="casación en la forma",
                code="CPC",
                include_derogated=True,
                expand_graph_hops=8,
                top_k=10,
            )
            assert len(search["results"]) == 10
            first = search["results"][0]
            assert first["uid"] == "CPC:768" and first["score"] == 0.9
            assert (
                first["source"] == "citation" and first["url_bcn"] == article["url_bcn"]
            )
            assert len(first["snippet"]) <= 1000 and first["snippet"].endswith("…")
            smallest = await _payload(
                session,
                "search_statutes",
                query="casación en la forma",
                code="CPC",
                top_k=1,
            )
            assert len(smallest["results"]) == 1

            refs = await _payload(
                session,
                "get_cross_references",
                code="CPC",
                article="768",
                direction="outgoing",
            )
            assert refs["outgoing"] == article["cross_references"]
            assert refs["article"] == without_refs
            assert refs["incoming"] == []

            neighbors = await _payload(
                session, "get_neighbor_articles", code="CPC", article="768", window=30
            )
            assert neighbors["articles"] == [without_refs]

            text = "  art. 945 del Código Civil"
            citations = await _payload(session, "check_citations", text=text)
            assert citations["summary"]["has_derogated"] is True
            citation = citations["citations"][0]
            assert (citation["uid"], citation["status"]) == ("CC:945", "derogado")
            assert text[citation["start"] : citation["end"]] == citation["raw"]

    asyncio.run(run())


def test_stdio_validates_tool_arguments(tmp_path):
    async def run():
        async with _session(tmp_path) as session:
            for tool, args, field in (
                (
                    "get_cross_references",
                    {"code": "CPC", "article": "768", "direction": "sideways"},
                    "direction",
                ),
                (
                    "get_cross_references",
                    {"code": "CPC", "article": "768", "limit": 31},
                    "limit",
                ),
                ("search_statutes", {"query": "casación", "top_k": 0}, "top_k"),
                ("search_statutes", {"query": "casación", "top_k": 11}, "top_k"),
                ("search_statutes", {"query": "a" * 2_001}, "query"),
                ("search_statutes", {"query": "casación", "code": "a" * 81}, "code"),
                ("get_article", {"code": "CPC", "article": "1" * 81}, "article"),
                ("get_article", {"code": "a" * 81, "article": "768"}, "code"),
                ("check_citations", {"text": "   "}, "text"),
                ("check_citations", {"text": "a" * 20_001}, "text"),
                ("check_citations", {"text": _PRIVATE_PATH * 1_000}, "text"),
            ):
                result = await session.call_tool(tool, args)
                assert result.is_error
                error = result.structured_content["error"]
                assert error["code"] == "invalid_arguments"
                assert error["fields"] == [field]
                assert _PRIVATE_PATH not in result.model_dump_json()

    asyncio.run(run())


def test_stdio_sanitizes_internal_exception(tmp_path):
    async def run():
        async with _session(tmp_path) as session:
            result = await session.call_tool("get_article", {"code": "CPC", "article": "error"})
            assert result.is_error
            assert result.structured_content["error"]["code"] == "internal_error"
            wire = result.model_dump_json()
            for private in (_PRIVATE_PATH, "codes.sqlite", "Traceback", "RuntimeError", "Unable to open"):
                assert private not in wire

    asyncio.run(run())


@pytest.fixture(scope="module")
def corpus_dir(tmp_path_factory):
    directory = tmp_path_factory.mktemp("mcp-corpus")
    for name in ("corpus_articles.jsonl.gz", "manifest.json"):
        shutil.copyfile(_CODES_DIR / name, directory / name)
    return directory


def test_stdio_lists_statute_scope_version_and_fuero(corpus_dir):
    async def run():
        async with _session(corpus_dir, use_real_index=True) as session:
            result = await _payload(session, "list_statutes")
            assert len(result["statutes"]) == 10
            statute = next(row for row in result["statutes"] if row["code"] == "LEY_20886")
            assert statute["scope"] == "Título I, artículos 1 a 11, sobre tramitación electrónica."
            assert statute["fecha_version"] == "2021-12-11"
            assert statute["fuero"] == "procesal_transversal"

    asyncio.run(run())


@pytest.mark.parametrize("stale", [False, True], ids=["missing", "stale"])
def test_stdio_search_returns_index_and_temporal_warnings(corpus_dir, tmp_path, stale):
    directory = corpus_dir
    if stale:
        for name in ("corpus_articles.jsonl.gz", "manifest.json"):
            shutil.copyfile(_CODES_DIR / name, tmp_path / name)
        (tmp_path / "embeddings.npz").write_bytes(b"stale embeddings")
        directory = tmp_path

    async def run():
        async with _session(directory, use_real_index=True) as session:
            result = await _payload(session, "search_statutes", query="art. 22 del CT", top_k=1)
            assert "BM25" in result["warning"]
            assert ("no compatible" if stale else "ausente") in result["warning"]
            hit, = result["results"]
            assert hit["uid"] == "C_TRAB:22"
            assert "Nota de vigencia" in hit["warning"]
            assert "cuarenta y dos horas al tercer año" in hit["warning"]
            empty = await _payload(session, "search_statutes", query="zzzzzx")
            assert empty == {"results": [], "warning": result["warning"]}

    asyncio.run(run())


def test_stdio_search_expands_references_with_optional_derogated_articles(corpus_dir):
    async def run():
        async with _session(corpus_dir, use_real_index=True) as session:
            query = "art. 680 N° 9 del CPC"
            expanded = await _payload(
                session, "search_statutes", query=query, expand_refs=True, include_derogated=True,
            )
            graph = {row["uid"]: row for row in expanded["results"] if row["source"] == "graph"}
            assert set(graph) == {"CC:945", "C_AGUAS:56"}
            assert graph["CC:945"]["status"] == "derogado"
            assert "derogada" in graph["CC:945"]["warning"]
            active = await _payload(session, "search_statutes", query=query, expand_refs=True)
            assert {row["uid"] for row in active["results"] if row["source"] == "graph"} == {"C_AGUAS:56"}
            assert all(row["status"] != "derogado" for row in active["results"])
            direct = await _payload(
                session, "search_statutes",
                query="art. 945 del CC y art. 56 del Código de Aguas", top_k=1,
            )
            assert [row["uid"] for row in direct["results"]] == ["C_AGUAS:56"]

    asyncio.run(run())


def test_stdio_citation_budget_retains_summary_and_deduplicates_notes_and_spans(corpus_dir):
    async def run():
        async with _session(corpus_dir, use_real_index=True) as session:
            clause = "artículo 680 N° 5 y 7 del CPC. "
            short = await _payload(session, "check_citations", text=clause * 2)
            assert "truncated" not in short
            assert len(short["citations"]) == 4
            first, second, third, fourth = short["citations"]
            assert first["editorial_notes"] and "editorial_notes" not in third
            assert (first["start"], first["end"]) == (second["start"], second["end"])
            assert first["raw"] == (clause * 2)[first["start"]:first["end"]]
            assert "raw" not in second and "raw" not in fourth
            assert all("raw_span" not in row for row in short["citations"])

            result = await session.call_tool("check_citations", {"text": clause * 300})
            assert not result.is_error
            payload = result.structured_content
            assert payload["truncated"] is True
            assert 0 < len(payload["citations"]) < 600
            assert payload["summary"]["derogado"] == payload["summary"]["valid_vigente"] == 300
            assert payload["citations"][:4] == short["citations"]
            assert json.loads(result.content[0].text) == payload
            wire = result.model_dump_json(by_alias=True, exclude_none=True).encode("utf-8")
            assert len(wire) <= mcp_server._RESPONSE_BUDGET_BYTES

    asyncio.run(run())


def test_stdio_lists_deadlines_without_a_corpus(tmp_path):
    async def run():
        missing_dir = tmp_path / "missing"
        async with _session(missing_dir, use_real_index=True) as session:
            result = await session.call_tool("list_deadlines", {})
            assert not result.is_error
            assert len(result.structured_content["deadlines"]) == 18
            assert json.loads(result.content[0].text) == result.structured_content
            wire = result.model_dump_json(by_alias=True, exclude_none=True).encode("utf-8")
            assert len(wire) <= mcp_server._RESPONSE_BUDGET_BYTES

            filtered = await _payload(session, "list_deadlines", fuero="familia", code="CPC")
            row, = filtered["deadlines"]
            assert row["id"] == "ltf_apelacion_sentencia_definitiva"
            assert row["uid"] == "CPC:189" and row["counting_basis_uid"] == "CPC:66"
            assert row["verified_excerpt"] and row["trigger_event"]
        assert not missing_dir.exists()

    asyncio.run(run())


def test_stdio_calculates_deadline_and_returns_real_corpus_link(corpus_dir):
    async def run():
        async with _session(corpus_dir, use_real_index=True) as session:
            result = await _payload(
                session, "calculate_deadline",
                deadline_id="cpc_reposicion_ordinaria", start_date="2026-03-30",
            )
            assert result["status"] == "ok"
            assert result["due_date"] == result["end_date"] == "2026-04-07"
            assert result["counted_days"] == 5
            assert result["legal_basis_uid"] == "CPC:181"
            assert result["counting_basis_uid"] == "CPC:66"
            article = await _payload(session, "get_article", code="CPC", article="181")
            assert result["url_bcn"] == article["url_bcn"]
            assert result["url_bcn"].startswith("https://www.bcn.cl/leychile/")
            assert result["verified_excerpt"] in article["text"]

    asyncio.run(run())


def test_stdio_calculation_requests_manual_review(corpus_dir):
    async def run():
        async with _session(corpus_dir, use_real_index=True) as session:
            for deadline_id, context, reason in (
                ("LEY_19968:58", {}, "cómputo inverso"),
                ("cpc_contestacion_ordinario", {"outside_jurisdiction": True}, "tabla"),
                ("ctrab_caducidad_despido", {"administrative_claim": True}, "90 días hábiles"),
            ):
                result = await _payload(
                    session, "calculate_deadline",
                    deadline_id=deadline_id, start_date="2026-03-30", context=context,
                )
                assert result["status"] == "needs_review" and result["requires_manual_review"]
                assert result["end_date"] is result["due_date"] is None
                assert reason in result["review_reasons"][0]

    asyncio.run(run())


def test_mcp_deadline_integrity_failure_returns_no_date_or_path(monkeypatch, tmp_path):
    altered = catalog._DEADLINES_BYTES.replace(b"quantity: 18\n", b"quantity: 1\n", 1)
    monkeypatch.setattr(catalog, "_DEADLINES_BYTES", altered)
    server = mcp_server.create_mcp_server(tmp_path / "missing")

    result = asyncio.run(server.call_tool(
        "calculate_deadline", {"deadline_id": "cpc_contestacion_ordinario", "start_date": "2026-03-30"},
    ))

    assert not result.is_error
    payload = result.structured_content
    assert payload["status"] == "needs_review"
    assert payload["due_date"] is payload["end_date"] is None
    assert "SHA-256" in payload["review_reasons"][0]
    assert str(tmp_path) not in result.model_dump_json()


def test_stdio_deadline_arguments_are_validated_before_loading_index(tmp_path):
    async def run():
        async with _session(tmp_path / "missing", use_real_index=True) as session:
            good = {"deadline_id": "cpc_contestacion_ordinario", "start_date": "2026-03-30"}
            for tool, args, fields in (
                ("list_deadlines", {"fuero": " "}, ["fuero"]),
                ("list_deadlines", {"code": "a" * 81}, ["code"]),
                ("calculate_deadline", {**good, "start_date": "2026-02-30"}, ["start_date"]),
                ("calculate_deadline", {**good, "start_date": "20260330"}, ["start_date"]),
                ("calculate_deadline", {**good, "start_date": 20260330}, ["start_date"]),
                ("calculate_deadline", {**good, "deadline_id": _PRIVATE_PATH}, ["deadline_id"]),
                ("calculate_deadline", {**good, "deadline_id": "a" * 81}, ["deadline_id"]),
                ("calculate_deadline", {**good, "context": {"outside_jurisdiction": "false"}}, ["context"]),
                ("calculate_deadline", {**good, "context": {_PRIVATE_PATH: True}}, ["context"]),
                ("calculate_deadline", {**good, _PRIVATE_PATH: True}, []),
                ("calculate_deadline", {**good, "calendar": {"version": "incompleto"}}, ["calendar"]),
            ):
                result = await session.call_tool(tool, args)
                assert result.is_error
                error = result.structured_content["error"]
                assert error["code"] == "invalid_arguments" and error["fields"] == fields
                assert _PRIVATE_PATH not in result.model_dump_json()

            result = await session.call_tool("calculate_deadline", good)
            assert result.is_error
            assert result.structured_content["error"]["code"] == "internal_error"
            wire = result.model_dump_json()
            assert str(tmp_path) not in wire and "Traceback" not in wire

    asyncio.run(run())


def test_stdio_bounds_deadline_trace_without_losing_end_date(corpus_dir):
    async def run():
        async with _session(corpus_dir, use_real_index=True) as session:
            layer = [
                {
                    "date": (date(2026, 1, 6) + timedelta(days=offset)).isoformat(),
                    "name": "Feriado " + "á" * 80,
                    "source": "Fuente " + "f" * 200,
                    "scope": "Sede " + "s" * 100,
                }
                for offset in range(32)
            ]
            result = await session.call_tool("calculate_deadline", {
                "deadline_id": "cpc_reposicion_ordinaria",
                "start_date": "2026-01-05",
                "calendar": {
                    "version": "prueba-v1", "scope": "Sede de prueba",
                    "covered_years": [2026], "additional_holidays": layer,
                },
            })
            assert not result.is_error
            payload = result.structured_content
            assert payload["status"] == "ok" and payload["due_date"] == "2026-02-12"
            assert payload["truncated"] is True
            assert 0 < len(payload["trace"]["omitted_dates"]) < 32
            wire = result.model_dump_json(by_alias=True, exclude_none=True).encode("utf-8")
            assert len(wire) <= mcp_server._RESPONSE_BUDGET_BYTES

    asyncio.run(run())


if __name__ == "__main__":
    # Exercise the public CLI over MCP stdio using deterministic article and graph data.
    mcp_server.LegalCodeIndex = StubIndex
    mcp_server.main()
