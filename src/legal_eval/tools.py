"""OpenAI tool definitions and bounded local execution for Condition B2 (Tool-calling)."""

from __future__ import annotations

import json
from typing import Any

import numpy as np

from legal_eval.graph import STATUTES
from legal_eval.index import LegalCodeIndex, format_articles_block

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

        return f"Error: herramienta desconocida '{name}'.", []
