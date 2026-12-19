"""Expose the Chilean statutory corpus to Model Context Protocol clients."""

from __future__ import annotations

import argparse
import json
import logging
import os
from collections.abc import Mapping
from pathlib import Path
from typing import Annotated, Any, Literal

from mcp.server.mcpserver import Context, MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import CallToolResult, InputRequiredResult, TextContent
from pydantic import AfterValidator, BaseModel, ConfigDict, Field, ValidationError

from legal_eval import deadlines
from legal_eval.index import LegalCodeIndex, RetrievedArticle

_LOG = logging.getLogger(__name__)
_HOST = "127.0.0.1"
_PORT = 8765
_ARTICLE_LIMIT = 6_000
_SNIPPET_LIMIT = 1_000
_CITATION_INPUT_LIMIT = 20_000
_RESPONSE_BUDGET_BYTES = 32 * 1024
_DEADLINE_SUMMARY_FIELDS = ("id", "name", "fuero", "uid", "quantity", "unit", "day_type")
_MAX_SEARCH_RESULTS = 10
_MAX_REFS = 30

Code = Annotated[str, Field(max_length=80, pattern=r"\S")]
ArticleNumber = Annotated[str, Field(max_length=80, pattern=r"\S")]
Query = Annotated[str, Field(max_length=2_000, pattern=r"\S")]
CitationText = Annotated[str, Field(max_length=_CITATION_INPUT_LIMIT, pattern=r"\S")]
DeadlineFilter = Annotated[str, Field(strict=True, max_length=80, pattern=r"\S")]
CalendarText = Annotated[str, Field(strict=True, max_length=160, pattern=r"\S")]


def _valid_civil_date(value: str) -> str:
    deadlines.parse_start_date(value)
    return value


CivilDate = Annotated[
    str,
    Field(strict=True, min_length=10, max_length=10, pattern=r"^[0-9]{4}-[0-9]{2}-[0-9]{2}$"),
    AfterValidator(_valid_civil_date),
]
DeadlineId = Annotated[
    str, Field(strict=True, min_length=1, max_length=80),
]


class DeadlineContextInput(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")

    ordinary_case_confirmed: bool = True
    outside_jurisdiction: bool = False
    multiple_parties: bool = False
    procedural_suspension: bool = False
    court_includes_holidays: bool = False
    administrative_claim: bool = False
    prescription_interrupted: bool = False
    prescription_suspended: bool = False
    special_case: bool = False


class AdditionalHolidayInput(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")

    date: CivilDate
    name: CalendarText
    source: Annotated[str, Field(strict=True, max_length=300, pattern=r"\S")]
    scope: CalendarText


class DeadlineCalendarInput(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")

    version: CalendarText
    scope: CalendarText
    covered_years: Annotated[list[Annotated[int, Field(strict=True, ge=1, le=9999)]], Field(max_length=32)]
    additional_holidays: Annotated[list[AdditionalHolidayInput], Field(max_length=128)]

    def to_calendar(self) -> deadlines.DeadlineCalendar:
        return deadlines.DeadlineCalendar(
            version=self.version,
            scope=self.scope,
            covered_years=frozenset(self.covered_years),
            additional_holidays=tuple(
                deadlines.AdditionalHoliday(
                    day=deadlines.parse_start_date(row.date),
                    name=row.name,
                    source=row.source,
                    scope=row.scope,
                )
                for row in self.additional_holidays
            ),
        )


_DEADLINE_TOOL_ARGUMENTS = {
    "list_deadlines": {"fuero", "code"},
    "calculate_deadline": {"deadline_id", "start_date", "calendar", "context"},
}


def _result(payload: dict[str, Any], *, is_error: bool = False) -> CallToolResult:
    return CallToolResult(
        content=[TextContent(
            type="text", text=json.dumps(payload, ensure_ascii=False, separators=(",", ":")),
        )],
        structured_content=payload,
        is_error=is_error,
    )


def _fits_budget(result: CallToolResult) -> bool:
    # Count both copies of the payload, including JSON escaping in the text content.
    return len(result.model_dump_json(by_alias=True, exclude_none=True).encode("utf-8")) <= _RESPONSE_BUDGET_BYTES


def _bounded_result(payload: dict[str, Any]) -> CallToolResult:
    result = _result(payload)
    if _fits_budget(result):
        return result

    payload = {**payload, "truncated": True}
    # Trim list tails while preserving metadata, warnings, and the order of retained rows.
    article = payload.get("article")
    if isinstance(article, dict):
        article = payload["article"] = article.copy()
    else:
        article = {}
    trace = payload.get("trace", {}).copy()
    if trace:
        payload["trace"] = trace
    for record, field in (
        (payload, "editorial_notes"), (article, "editorial_notes"),
        (payload, "incoming"), (payload, "outgoing"), (payload, "cross_references"),
        (payload, "articles"), (payload, "results"), (payload, "statutes"),
        (payload, "citations"), (payload, "deadlines"),
        (trace, "omitted_dates"), (payload, "skipped_holidays"), (payload, "skipped_sundays"),
        (payload, "skipped_saturdays"),
    ):
        items = record.get(field)
        if not items:
            continue
        record[field] = []
        result = _result(payload)
        if not _fits_budget(result):
            continue
        low, high = 0, len(items) - 1
        while low < high:
            mid = (low + high + 1) // 2
            record[field] = items[:mid]
            if _fits_budget(_result(payload)):
                low = mid
            else:
                high = mid - 1
        record[field] = items[:low]
        return _result(payload)
    return _result({"truncated": True})


def _invalid_arguments(fields: list[str]) -> CallToolResult:
    return _result({"error": {
        "code": "invalid_arguments",
        "message": "Revisa los argumentos y los límites del esquema de la herramienta.",
        "fields": fields,
    }}, is_error=True)


class LegalMCPServer(MCPServer):
    async def call_tool(
        self, name: str, arguments: dict[str, Any], context: Context | None = None,
    ) -> CallToolResult | InputRequiredResult:
        try:
            allowed = _DEADLINE_TOOL_ARGUMENTS.get(name)
            if allowed is not None and arguments.keys() - allowed:
                return _invalid_arguments([])
            result = await super().call_tool(name, arguments, context)
            if isinstance(result, CallToolResult) and result.structured_content is not None:
                payload = result.structured_content
                if name == "calculate_deadline" and payload.get("status") == "invalid_input":
                    return _invalid_arguments(payload["invalid_fields"])
                return _bounded_result(payload)
            return result
        except Exception as exc:
            if isinstance(exc, ToolError) and isinstance(exc.__cause__, ValidationError):
                fields = list(dict.fromkeys(
                    str(error["loc"][0])
                    for error in exc.__cause__.errors(include_input=False)
                    if error["loc"]
                ))
                return _invalid_arguments(fields)
            _LOG.exception("Error interno en herramienta MCP")
            return _result({"error": {
                "code": "internal_error",
                "message": "No se pudo completar la consulta al corpus local.",
            }}, is_error=True)


def _resolve_codes_dir(codes_dir: Path | None) -> Path:
    if codes_dir is not None:
        return codes_dir.expanduser().resolve()
    if env_dir := os.environ.get("CHILEAN_LEGAL_CODES_DIR"):
        return Path(env_dir).expanduser().resolve()

    here = Path(__file__).resolve()
    for root in (Path.cwd(), *here.parents):
        candidate = root / "data" / "codes"
        if (candidate / "corpus_articles.jsonl.gz").is_file() or (
            candidate / "corpus_articles.jsonl"
        ).is_file():
            return candidate
    raise FileNotFoundError(
        "No se encontró el corpus en data/codes. Ejecuta legal-eval ingest o indica "
        "--codes-dir / CHILEAN_LEGAL_CODES_DIR."
    )


def _excerpt(text: str, limit: int) -> str:
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"


def _article_payload(article: RetrievedArticle | Mapping[str, Any]) -> dict[str, Any]:
    def field(name: str, default: Any = None) -> Any:
        if isinstance(article, Mapping):
            return article.get(name, default)
        return getattr(article, name, default)

    return {
        "uid": field("uid"),
        "code": field("code"),
        "article_num": field("article_num"),
        "fuero": field("fuero"),
        "status": field("status"),
        "hierarchy": field("hierarchy") or [],
        "text": _excerpt(field("text", "") or "", _ARTICLE_LIMIT),
        "editorial_notes": [
            _excerpt(note, _ARTICLE_LIMIT) for note in field("editorial_notes") or []
        ],
        "url_bcn": field("url_bcn"),
    }


def create_mcp_server(codes_dir: Path | None = None) -> MCPServer:
    """Register the legal tools and defer opening the corpus until a query needs it."""
    server = LegalMCPServer(
        "chilean-legal",
        instructions=(
            "Consulta el corpus chileno de LeyChile (BCN), verifica citas contra su "
            "versión indexada y calcula plazos del catálogo."
        ),
    )
    index: LegalCodeIndex | None = None

    def get_index() -> LegalCodeIndex:
        nonlocal index
        if index is None:
            index = LegalCodeIndex(_resolve_codes_dir(codes_dir))
        return index

    @server.tool()
    def list_statutes() -> dict[str, Any]:
        """Lista los cuerpos legales disponibles en el corpus local y su cobertura."""
        return {"statutes": get_index().list_statutes()}

    @server.tool()
    def get_article(
        code: Code, article: ArticleNumber, include_refs: bool = False
    ) -> dict[str, Any]:
        """Obtiene un artículo por código y número, por ejemplo CPC y 768, con texto de hasta 6.000 caracteres.

        Activa include_refs para incluir hasta diez remisiones salientes.
        """
        legal_index = get_index()
        record = legal_index.get_article(code, article)
        if record is None:
            return {"found": False, "code": code, "article_num": article}
        payload = _article_payload(record)
        if include_refs:
            references = legal_index.get_cross_references(
                code, article, direction="outgoing", limit=10
            )
            payload["cross_references"] = references["outgoing"]
        return payload

    @server.tool()
    def search_statutes(
        query: Query,
        code: Code | None = None,
        include_derogated: bool = False,
        expand_graph_hops: int = 0,
        top_k: Annotated[int, Field(strict=True, ge=1, le=_MAX_SEARCH_RESULTS)] = 5,
        expand_refs: bool = False,
    ) -> dict[str, Any]:
        """Busca artículos por texto o cita, con un filtro opcional por código.

        Devuelve hasta diez resultados, con extractos de hasta 1.000 caracteres.
        Usa include_derogated para incluir artículos derogados.
        Con expand_refs=true o expand_graph_hops=1, las citas de la consulta pueden aportar remisiones de un salto.
        """
        legal_index = get_index()
        articles = legal_index.retrieve_hybrid(
            query,
            code=code,
            include_derogated=include_derogated,
            include_explicit_derogated=include_derogated,
            expand_graph_hops=int(expand_refs or expand_graph_hops > 0),
            top_k=top_k,
        )
        warning = legal_index.dense_index_warning
        if not warning and not legal_index.has_dense_index:
            warning = "Índice de embeddings ausente. La búsqueda usa BM25."
        elif not warning:
            warning = "El servidor MCP local busca con BM25 y citas/grafo (sin embeddings de consulta)."
        return {
            "warning": warning,
            "results": [
                {
                    "uid": article.uid,
                    "code": article.code,
                    "article_num": article.article_num,
                    "status": article.status,
                    "score": article.score,
                    "source": article.source,
                    "hierarchy": article.hierarchy,
                    "snippet": _excerpt(article.text, _SNIPPET_LIMIT),
                    "url_bcn": article.url_bcn,
                    "warning": article.warning,
                }
                for article in articles
            ]
        }

    @server.tool()
    def get_cross_references(
        code: Code,
        article: ArticleNumber,
        direction: Literal["outgoing", "incoming", "both"] = "both",
        limit: Annotated[int, Field(strict=True, ge=1, le=_MAX_REFS)] = 15,
    ) -> dict[str, Any]:
        """Consulta remisiones salientes, entrantes o ambas, con hasta 30 aristas por dirección."""
        references = get_index().get_cross_references(
            code, article, direction=direction, limit=limit
        )
        if references["article"] is not None:
            return {**references, "article": _article_payload(references["article"])}
        return references

    @server.tool()
    def get_neighbor_articles(
        code: Code, article: ArticleNumber, window: int = 2
    ) -> dict[str, Any]:
        """Devuelve el artículo y sus vecinos en el orden oficial del cuerpo legal.

        La ventana admite de uno a tres artículos por lado.
        """
        articles = get_index().get_neighbors(
            code, article, window=max(1, min(window, 3))
        )
        return {"articles": [_article_payload(record) for record in articles]}

    @server.tool()
    def check_citations(text: CitationText) -> dict[str, Any]:
        """Verifica cada cita de un pasaje de hasta 20.000 caracteres contra el corpus indexado.

        Devuelve identidad, vigencia, motivo, posiciones en el texto y enlace oficial
        cuando está disponible.
        """
        checked = get_index().check_citations(text)
        seen_spans = set()
        seen_notes = set()
        citations = []
        for match in checked["citations"]:
            row = {key: value for key, value in match.items() if key != "raw_span"}
            span = (row["start"], row["end"])
            if span in seen_spans:
                row.pop("raw", None)
            seen_spans.add(span)
            if notes := row.get("editorial_notes"):
                uid = row["uid"]
                if uid in seen_notes:
                    del row["editorial_notes"]
                else:
                    row["editorial_notes"] = [_excerpt(note, _ARTICLE_LIMIT) for note in notes]
                    seen_notes.add(uid)
            citations.append(row)
        return {**checked, "citations": citations}

    @server.tool()
    def list_deadlines(
        fuero: DeadlineFilter | None = None, code: DeadlineFilter | None = None,
    ) -> dict[str, Any]:
        """Lista las fichas de plazos. Sin filtros devuelve un índice compacto; filtra por fuero o código para ver
        la ficha completa con extracto verificado y advertencias."""
        rows = deadlines.list_deadlines(fuero=fuero, code=code)
        if fuero is None and code is None:
            # The full catalog exceeds the response budget; the compact index keeps every entry visible.
            rows = [{key: row[key] for key in _DEADLINE_SUMMARY_FIELDS} for row in rows]
        return {"deadlines": rows}

    @server.tool()
    def calculate_deadline(
        deadline_id: DeadlineId,
        start_date: CivilDate,
        calendar: DeadlineCalendarInput | None = None,
        context: DeadlineContextInput | None = None,
    ) -> dict[str, Any]:
        """Calcula el último día del plazo desde la fecha civil del hito jurídico (YYYY-MM-DD).

        Usa el ID de list_deadlines. Confirma el hito, los supuestos de la ficha y los
        feriados territoriales y extraordinarios. Envía sus fechas en calendar y las
        excepciones procesales en context. Si el caso requiere revisión, la fecha es nula.
        El ID especial LEY_19968:58 devuelve revisión manual del cómputo inverso.
        """
        return deadlines.calculate_deadline(
            deadline_id,
            start_date,
            index=get_index() if deadlines.is_deadline_id(deadline_id) else None,
            calendar=calendar.to_calendar() if calendar is not None else None,
            context=deadlines.DeadlineContext(**context.model_dump()) if context is not None else None,
        )

    return server


def main() -> None:
    parser = argparse.ArgumentParser(prog="chilean-legal-mcp", description=__doc__)
    parser.add_argument(
        "--codes-dir",
        type=Path,
        help="Local corpus directory (CHILEAN_LEGAL_CODES_DIR).",
    )
    parser.add_argument(
        "--transport", choices=("stdio", "streamable-http"), default="stdio"
    )
    parser.add_argument(
        "--host", default=_HOST, help="HTTP bind address (default: %(default)s)."
    )
    parser.add_argument(
        "--port", type=int, default=_PORT, help="HTTP port (default: %(default)s)."
    )
    args = parser.parse_args()
    server = create_mcp_server(args.codes_dir)
    if args.transport == "streamable-http":
        server.run(transport="streamable-http", host=args.host, port=args.port)
    else:
        server.run(transport=args.transport)


if __name__ == "__main__":
    main()
