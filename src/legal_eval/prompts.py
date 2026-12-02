"""Taxonomy schema, prefix-cache-friendly prompts, and strict JSON output parser."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, Field, ValidationError


def load_taxonomy(path: Path) -> dict[str, Any]:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


class ClassificationPrediction(BaseModel):
    label: str = Field(..., description="ID exacto de una de las 12 clases procesales primarias.")
    sublabel: str = Field(..., description="Subclase fina correspondiente a la clase elegida.")
    cited_articles: list[str] = Field(
        default_factory=list,
        description="Artículos legales clave que fundamentan la clasificación, en formato 'CODIGO:NUM' (ej. 'CPC:464', 'COT:195', 'CC:1489').",
    )
    confidence: float = Field(..., ge=0.0, le=1.0, description="Confianza entre 0.0 y 1.0.")
    rationale: str = Field(..., description="Justificación jurídica breve (1 a 2 oraciones).")


def build_response_format(taxonomy: dict[str, Any]) -> dict[str, Any]:
    valid_labels = [c["id"] for c in taxonomy["classes"]]
    valid_sublabels = sorted({s for c in taxonomy["classes"] for s in c["subclasses"]})
    schema = {
        "type": "object",
        "properties": {
            "label": {"type": "string", "enum": valid_labels},
            "sublabel": {"type": "string", "enum": valid_sublabels},
            "cited_articles": {
                "type": "array",
                "items": {"type": "string"},
            },
            "confidence": {"type": "number", "minimum": 0.0, "maximum": 1.0},
            "rationale": {"type": "string"},
        },
        "required": ["label", "sublabel", "cited_articles", "confidence", "rationale"],
        "additionalProperties": False,
    }
    return {
        "type": "json_schema",
        "json_schema": {
            "name": "chilean_judicial_filing_classification",
            "strict": True,
            "schema": schema,
        },
    }


def _taxonomy_guide(taxonomy: dict[str, Any]) -> str:
    lines: list[str] = []
    for idx, cls in enumerate(taxonomy["classes"], start=1):
        subs = ", ".join(cls["subclasses"])
        lines.append(
            f"{idx}. `{cls['id']}` — {cls['name']}. {cls['description']} Subclases: [{subs}]."
        )
    return "\n".join(lines)


def build_system_prompt(taxonomy: dict[str, Any], condition: str) -> str:
    """Stable system prompt per condition (zero article-number cheat sheet) to avoid
    closed-book leakage and maximize oMLX prefix KV-cache reuse.
    """
    guide = _taxonomy_guide(taxonomy)
    base = (
        "Eres un clasificador experto en Derecho Procesal Civil y Derecho Civil chileno.\n"
        "Clasifica cada escrito judicial civil en exactamente UNA clase primaria (`label`) "
        "y UNA subclase (`sublabel`) de la taxonomía oficial.\n\n"
        "## Taxonomía oficial (12 clases)\n"
        f"{guide}\n\n"
        "## Reglas\n"
        "- Clasifica según el acto procesal principal solicitado al tribunal y la normativa aplicable, "
        "sin dejarte guiar solo por sumas genéricas ('Presentación judicial', 'Solicita lo que indica').\n"
        "- Responde ÚNICAMENTE con un objeto JSON válido con las claves exactas: "
        "`label`, `sublabel`, `cited_articles` (lista de strings en formato 'CODIGO:NUM', ej. 'CPC:1', 'CC:1', 'COT:1'), "
        "`confidence` (float 0..1) y `rationale` (máximo 2 oraciones breves en español). Sin texto adicional."
    )

    if condition in {"B1_rag", "B_oracle"}:
        base += (
            "\n\n## Uso de normativa adjunta\n"
            "Recibirás un bloque `<normativa_relevante>` con artículos oficiales del Código Civil (CC), "
            "Código de Procedimiento Civil (CPC) y Código Orgánico de Tribunales (COT). "
            "Verifica el contenido real de cada artículo antes de clasificar e ignora artículos distractores."
        )
    elif condition == "B2_tools":
        base += (
            "\n\n## Uso de herramientas de consulta legal\n"
            "Dispones de herramientas locales para consultar el texto oficial del CC, CPC y COT "
            "(`get_article`, `search_code`, `get_neighbor_articles`). "
            "Cuando el escrito cite artículos por número o presente ambigüedad procesal, consulta "
            "los artículos exactos antes de clasificar. Usa como máximo 3 rondas de consulta y termina "
            "entregando ÚNICAMENTE el objeto JSON final."
        )
    return base


def build_user_prompt(
    filing_text: str,
    retrieved_block: str | None = None,
    *,
    tools_enabled: bool = False,
) -> str:
    if retrieved_block is not None:
        return (
            f"<normativa_relevante>\n{retrieved_block}\n</normativa_relevante>\n\n"
            f"<escrito_judicial>\n{filing_text.strip()}\n</escrito_judicial>\n\n"
            "Clasifica el escrito judicial devolviendo únicamente el JSON estricto."
        )
    if tools_enabled:
        return (
            f"<escrito_judicial>\n{filing_text.strip()}\n</escrito_judicial>\n\n"
            "Consulta los artículos legales pertinentes del CC, CPC o COT usando las herramientas "
            "disponibles si el escrito cita normas o presenta ambigüedad procesal; luego entrega "
            "únicamente el JSON estricto de clasificación."
        )
    return (
        f"<escrito_judicial>\n{filing_text.strip()}\n</escrito_judicial>\n\n"
        "Clasifica el escrito judicial devolviendo únicamente el JSON estricto."
    )


_JSON_FENCE_RE = re.compile(r"```(?:json)?\s*(\{.*?\})\s*```", re.DOTALL | re.IGNORECASE)


def parse_classification_json(
    raw_text: str, taxonomy: dict[str, Any]
) -> tuple[ClassificationPrediction | None, bool, bool, str | None]:
    """Parse model output into ClassificationPrediction.

    Returns: (prediction, is_valid_json, is_valid_schema, error_msg)
    """
    valid_map = {c["id"]: set(c["subclasses"]) for c in taxonomy["classes"]}
    text = (raw_text or "").strip()
    if not text:
        return None, False, False, "empty_output"

    candidate = text
    m = _JSON_FENCE_RE.search(text)
    if m:
        candidate = m.group(1)
    elif not candidate.startswith("{"):
        # Try extracting first JSON object
        start = candidate.find("{")
        end = candidate.rfind("}")
        if start != -1 and end != -1 and end > start:
            candidate = candidate[start : end + 1]

    try:
        data = json.loads(candidate)
    except Exception as exc:
        return None, False, False, f"json_decode_error: {exc}"

    if not isinstance(data, dict):
        return None, True, False, "json_not_object"

    try:
        pred = ClassificationPrediction.model_validate(data)
    except ValidationError as exc:
        return None, True, False, f"schema_validation_error: {exc.errors()[0]['msg']}"

    if pred.label not in valid_map:
        return pred, True, False, f"invalid_label: {pred.label}"
    if pred.sublabel not in valid_map[pred.label]:
        return pred, True, False, f"sublabel_mismatch: {pred.label}/{pred.sublabel}"

    return pred, True, True, None
