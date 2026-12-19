"""OpenAI tool definitions and bounded local execution for Condition B2 (Tool-calling)."""

from __future__ import annotations

import json
from typing import Any

import numpy as np

from legal_eval import deadlines
from legal_eval.graph import STATUTES
from legal_eval.index import LegalCodeIndex, format_articles_block

_CONTEXT_FLAGS = tuple(deadlines.DeadlineContext.__dataclass_fields__)

LEGAL_TOOLS_SPEC: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "get_article",
            "description": (
                "Obtiene el texto oficial y el estado de un artículo en cualquiera de las normas indexadas."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "code": {
                        "type": "string",
                        "enum": list(STATUTES),
                        "description": "Código chileno a consultar.",
                    },
                    "article": {
                        "type": "string",
                        "description": "Número del artículo (ej. '464', '195', '1683', '79 bis').",
                    },
                },
                "required": ["code", "article"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_code",
            "description": (
                "Busca artículos relevantes en las normas chilenas indexadas mediante "
                "búsqueda híbrida por concepto, institución o palabras clave."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Consulta jurídica en español (ej. 'abandono del procedimiento plazo').",
                    },
                    "code": {
                        "type": "string",
                        "enum": list(STATUTES),
                        "description": "Opcional: restringir la búsqueda a un solo código.",
                    },
                    "top_k": {
                        "type": "integer",
                        "minimum": 1,
                        "maximum": 5,
                        "description": "Cantidad de artículos a devolver (máx. 5).",
                    },
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_neighbor_articles",
            "description": (
                "Lee los artículos inmediatamente anteriores y posteriores a un artículo dado "
                "para ver su contexto sistemático dentro del mismo título o párrafo."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "code": {"type": "string", "enum": list(STATUTES)},
                    "article": {"type": "string"},
                    "window": {
                        "type": "integer",
                        "minimum": 1,
                        "maximum": 2,
                        "description": "Cuántos artículos a cada lado incluir (1 o 2).",
                    },
                },
                "required": ["code", "article"],
            },
        },
    },
]


# Verification tools added for B2_tools in taxonomy v2/v3 runs. The v1 benchmark keeps
# LEGAL_TOOLS_SPEC alone so its published B2 results stay comparable.
VERIFICATION_TOOLS_SPEC: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "check_citations",
            "description": (
                "Verifica cada cita de artículos de un pasaje contra el corpus oficial: existencia, "
                "vigencia, división citada (inciso, numeral, letra) y cuerpo legal identificado."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "text": {"type": "string", "description": "Pasaje del escrito con las citas (máx. 4000 caracteres)."},
                },
                "required": ["text"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_cross_references",
            "description": (
                "Lista las remisiones normativas salientes y entrantes de un artículo (grafo de "
                "referencias literales, notas BCN y remisiones canónicas entre cuerpos legales)."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "code": {"type": "string", "enum": list(STATUTES)},
                    "article": {"type": "string"},
                    "direction": {"type": "string", "enum": ["outgoing", "incoming", "both"]},
                },
                "required": ["code", "article"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_deadlines",
            "description": "Lista las fichas de plazos procesales verificadas, con filtro opcional por fuero o código.",
            "parameters": {
                "type": "object",
                "properties": {
                    "fuero": {"type": "string"},
                    "code": {"type": "string", "enum": list(STATUTES)},
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "calculate_deadline",
            "description": (
                "Calcula el vencimiento de un plazo del catálogo desde la fecha del hito (YYYY-MM-DD), "
                "omitiendo los días que excluye su tipo de día (domingos y feriados; también sábados en los "
                "plazos de días hábiles de lunes a viernes). Devuelve needs_review si el contexto procesal "
                "exige revisión manual."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "deadline_id": {"type": "string", "description": "ID obtenido de list_deadlines."},
                    "start_date": {"type": "string", "description": "Fecha civil del hito, YYYY-MM-DD."},
                    "context": {
                        "type": "object",
                        "description": "Banderas booleanas opcionales del caso.",
                        "properties": {flag: {"type": "boolean"} for flag in _CONTEXT_FLAGS},
                    },
                },
                "required": ["deadline_id", "start_date"],
            },
        },
    },
]
EXTENDED_TOOLS_SPEC: list[dict[str, Any]] = [*LEGAL_TOOLS_SPEC, *VERIFICATION_TOOLS_SPEC]
_MAX_CHECK_CHARS = 4000


def _compact_json(payload: Any, max_chars: int) -> str:
    text = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    return text if len(text) <= max_chars else text[: max_chars - 15] + "…[truncado]"


class LegalToolExecutor:
    """Executes local legal lookup tools with strict output truncation and audit logging."""

    def __init__(
        self,
        index: LegalCodeIndex,
        embed_fn: Any | None = None,
        max_result_chars: int = 6000,
    ) -> None:
        self.index = index
        self.embed_fn = embed_fn
        self.max_result_chars = max_result_chars

    @staticmethod
    def _parse_bounded_int(val: Any, default: int, lo: int, hi: int) -> int | None:
        if val is None or val == "":
            return default
        if isinstance(val, bool):
            return None
        try:
            parsed = int(val)
        except (TypeError, ValueError):
            return None
        return max(lo, min(hi, parsed))

    def execute(self, name: str, raw_arguments: str | dict[str, Any]) -> tuple[str, list[str]]:
        """Execute a tool call safely. Returns (result_text, retrieved_uids)."""
        if isinstance(raw_arguments, str):
            try:
                args = json.loads(raw_arguments) if raw_arguments.strip() else {}
            except Exception as exc:
                return f"Error: argumentos JSON inválidos ({exc}).", []
        elif isinstance(raw_arguments, dict):
            args = raw_arguments
        else:
            return "Error: formato de argumentos inválido.", []

        if not isinstance(args, dict):
            return "Error: los argumentos de la herramienta deben ser un objeto JSON.", []

        if name == "get_article":
            code = str(args.get("code", "")).strip()
            article = str(args.get("article", "")).strip()
            if not code or not article:
                return "Error: parámetros requeridos 'code' y 'article'.", []
            art = self.index.get_article(code, article)
            if art is None:
                return f"Artículo no encontrado: {code}:{article}.", []
            return format_articles_block([art], max_chars=self.max_result_chars), [art.uid]

        if name == "get_neighbor_articles":
            code = str(args.get("code", "")).strip()
            article = str(args.get("article", "")).strip()
            if not code or not article:
                return "Error: parámetros requeridos 'code' y 'article'.", []
            window = self._parse_bounded_int(args.get("window"), default=1, lo=1, hi=2)
            if window is None:
                return "Error: parámetro 'window' debe ser un entero entre 1 y 2.", []
            arts = self.index.get_neighbors(code, article, window=window)
            if not arts:
                return f"Artículo base no encontrado: {code}:{article}.", []
            return format_articles_block(arts, max_chars=self.max_result_chars), [a.uid for a in arts]

        if name == "search_code":
            query = str(args.get("query", "")).strip()
            if not query:
                return "Error: parámetro 'query' vacío.", []
            code = args.get("code")
            top_k = self._parse_bounded_int(args.get("top_k"), default=3, lo=1, hi=5)
            if top_k is None:
                return "Error: parámetro 'top_k' debe ser un entero entre 1 y 5.", []
            q_emb: np.ndarray | None = None
            if self.embed_fn is not None and self.index.has_dense_index:
                try:
                    q_emb = np.asarray(self.embed_fn(query), dtype=np.float32)
                except Exception:
                    q_emb = None
            arts = self.index.retrieve_hybrid(
                query,
                query_embedding=q_emb,
                code=str(code) if code else None,
                top_k=top_k,
                include_explicit_citations=True,
            )
            if not arts:
                message = f"Sin resultados para '{query}'."
                if self.index.dense_index_warning:
                    message += f" {self.index.dense_index_warning}"
                return message, []
            return format_articles_block(arts, max_chars=self.max_result_chars), [a.uid for a in arts]

        if name == "check_citations":
            text = str(args.get("text", "")).strip()
            if not text:
                return "Error: parámetro 'text' vacío.", []
            checked = self.index.check_citations(text[:_MAX_CHECK_CHARS])
            rows = [
                {key: cite[key] for key in ("raw", "uid", "subpart", "category", "reason")}
                for cite in checked["citations"]
            ]
            uids = list(dict.fromkeys(row["uid"] for row in rows if row["uid"] and row["category"] != "not_found"))
            return _compact_json({"summary": checked["summary"], "citations": rows}, self.max_result_chars), uids

        if name == "get_cross_references":
            code = str(args.get("code", "")).strip()
            article = str(args.get("article", "")).strip()
            direction = str(args.get("direction") or "both")
            if not code or not article:
                return "Error: parámetros requeridos 'code' y 'article'.", []
            if direction not in {"outgoing", "incoming", "both"}:
                return "Error: 'direction' debe ser outgoing, incoming o both.", []
            refs = self.index.get_cross_references(code, article, direction=direction, limit=12)
            if refs["article"] is None:
                return f"Artículo no encontrado: {code}:{article}.", []
            keep = ("source_uid", "target_uid", "ref_type", "basis", "from_subpart", "to_subpart", "status")
            payload = {
                "article": refs["article"]["uid"],
                "outgoing": [{k: edge.get(k) for k in keep} for edge in refs["outgoing"]],
                "incoming": [{k: edge.get(k) for k in keep} for edge in refs["incoming"]],
            }
            peers = [edge["target_uid"] for edge in payload["outgoing"]] + [edge["source_uid"] for edge in payload["incoming"]]
            return _compact_json(payload, self.max_result_chars), list(dict.fromkeys([payload["article"], *peers]))

        if name == "list_deadlines":
            fuero = args.get("fuero")
            code = args.get("code")
            rows = deadlines.list_deadlines(
                fuero=str(fuero) if fuero else None, code=str(code) if code else None,
            )
            if not fuero and not code:
                # The full catalog does not fit the result budget as objects; a column table keeps every ID visible.
                columns = ("id", "fuero", "uid", "quantity", "unit", "day_type")
                payload: Any = {
                    "columns": columns, "rows": [[row.get(k) for k in columns] for row in rows],
                    "note": "Filtra por fuero o code para ver el nombre y el hito (trigger_event) de cada ficha.",
                }
                return _compact_json(payload, self.max_result_chars), []
            keep = ("id", "name", "fuero", "uid", "quantity", "unit", "day_type", "trigger_event")
            return _compact_json([{k: row.get(k) for k in keep} for row in rows], self.max_result_chars), []

        if name == "calculate_deadline":
            deadline_id = str(args.get("deadline_id", "")).strip()
            start_date = str(args.get("start_date", "")).strip()
            raw_context = args.get("context") or {}
            if not isinstance(raw_context, dict) or not all(
                key in _CONTEXT_FLAGS and isinstance(value, bool) for key, value in raw_context.items()
            ):
                return f"Error: 'context' admite sólo booleanos en {', '.join(_CONTEXT_FLAGS)}.", []
            result = deadlines.calculate_deadline(
                deadline_id, start_date, index=self.index if deadlines.is_deadline_id(deadline_id) else None,
                context=deadlines.DeadlineContext(**raw_context),
            )
            keep = (
                "status", "deadline_id", "start_date", "due_date", "legal_basis_uid", "quantity", "day_type",
                "skipped_holidays", "review_reasons", "warnings",
            )
            uid = result.get("legal_basis_uid")
            return _compact_json({k: result.get(k) for k in keep}, self.max_result_chars), [uid] if uid else []

        return f"Error: herramienta desconocida '{name}'.", []
