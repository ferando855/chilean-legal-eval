"""Evaluator for the v3.0 suite: per-track prompts, JSON schemas and deterministic scorers.

Track A runs through the classic runner (``legal-eval run --taxonomy configs/taxonomy_v3.yaml``).
Tracks B-F run here under two conditions: ``A_closed`` (no context) and ``B1_rag`` (hybrid retrieval
over the BCN corpus). Scorers are pure functions of (prediction, gold row), so they are unit-tested
without a model.
"""

from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
import tempfile
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import yaml
from jsonschema import Draft202012Validator

from legal_eval.bcn_ingest import article_number_key
from legal_eval.graph import uid_lookup_key
from legal_eval.index import LegalCodeIndex, format_articles_block
from legal_eval.real_sources import MATERIA_LABELS, SENTIDO_LABELS, cited_laws
from legal_eval.runner import _normalize_cited_uid

V3_CONDITIONS = ("A_closed", "B1_rag")
V3_TRACKS = ("B", "C", "D", "E", "F")
EVALUATOR_VERSION = 2
CITATION_STATES = (
    "vigente", "derogado", "parcialmente_derogado", "inexistente", "codigo_ambiguo",
    "numeracion_historica", "inciso_inexistente",
)
TRAP_STATE = {
    "derogado": "derogado", "not_found": "inexistente", "parcialmente_derogado": "parcialmente_derogado",
    "ambiguous_code": "codigo_ambiguo", "numeracion_historica": "numeracion_historica",
    "division_inexistente": "inciso_inexistente",
}
_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

SYSTEM = (
    "Eres un abogado chileno experto. Responde exclusivamente con el objeto JSON pedido, sin texto adicional. "
    "Usa identificadores de artículo con el formato CODIGO:NUMERO, por ejemplo CC:NUMERO o C_TRAB:NUMERO, "
    "con los códigos CC, CPC, COT, C_COM, C_TRAB, C_AGUAS, CP, CPP, CPR, DL_830 o LEY_NNNNN."
)


def _schema(name: str, properties: dict[str, Any]) -> dict[str, Any]:
    return {
        "type": "json_schema",
        "json_schema": {
            "name": name, "strict": True,
            "schema": {"type": "object", "properties": properties, "required": list(properties),
                       "additionalProperties": False},
        },
    }


_STR_LIST = {"type": "array", "items": {"type": "string"}}
_NULLABLE_STR = {"type": ["string", "null"]}


# --------------------------------------------------------------------------- normalization
def normalize_uid(raw: str) -> str:
    """Map ``CODE:NUM`` answers to corpus uids (``c_trab:152 quáter h`` -> ``C_TRAB:152 quater h``)."""
    code, sep, number = (raw or "").partition(":")
    number = re.sub(r"^\s*(?:art[ií]culo|art\.)\s*", "", number, flags=re.IGNORECASE)
    return _normalize_cited_uid(f"{code}{sep}{number.replace('á', 'a').replace('Á', 'A')}")


def normalize_law(raw: str) -> str | None:
    text = (raw or "").strip()
    if re.fullmatch(r"LEY_\d{4,6}|[A-Z][A-Z_0-9]*", text):
        return text
    found = cited_laws(text)
    return found[0] if found else None


def _f1(pred: set[str], gold: set[str]) -> float:
    if not pred and not gold:
        return 1.0
    tp = len(pred & gold)
    if not tp:
        return 0.0
    precision, recall = tp / len(pred), tp / len(gold)
    return 2 * precision * recall / (precision + recall)


def _parse_json(content: str) -> dict[str, Any] | None:
    text = (content or "").strip()
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text)
    try:
        value = json.loads(text)
    except json.JSONDecodeError:
        start, end = text.find("{"), text.rfind("}")
        if start < 0 or end <= start:
            return None
        try:
            value = json.loads(text[start:end + 1])
        except json.JSONDecodeError:
            return None
    return value if isinstance(value, dict) else None


# --------------------------------------------------------------------------- prompts
def build_task(row: dict[str, Any], taxonomy: dict[str, Any] | None = None) -> tuple[str, dict[str, Any]]:
    """Return (user prompt, response_format) for a v3 row of tracks B-F."""
    track = row["track"]
    if track == "B":
        prompt = (
            "Una persona u organización formuló esta consulta a la Dirección del Trabajo. Anticipa el "
            "pronunciamiento del Servicio.\n\n"
            f"CONSULTA:\n{row['consulta']}\n\n"
            "Devuelve: sentido (favorable si acoge lo pedido, desfavorable si lo rechaza, mixto si acoge en "
            "parte, abstencion si el Servicio no se pronuncia, informativo si sólo interpreta o informa); "
            "materia (la categoría temática principal); normas (leyes o códigos decisivos, como LEY_NNNNN o "
            "C_TRAB); articulos (artículos decisivos CODIGO:NUMERO; lista vacía si no los conoces)."
        )
        return prompt, _schema("dt_ruling", {
            "sentido": {"type": "string", "enum": list(SENTIDO_LABELS)},
            "materia": {"type": "string", "enum": list(MATERIA_LABELS)},
            "normas": _STR_LIST, "articulos": _STR_LIST,
        })
    if track == "C":
        prompt = (
            "Audita cada cita legal del siguiente pasaje de un escrito. Para cada artículo citado indica su "
            "estado: vigente, derogado, parcialmente_derogado, inexistente, codigo_ambiguo (el cuerpo legal no "
            "es identificable), numeracion_historica (el número citado es la numeración antigua del artículo "
            "cuyo texto se transcribe) o inciso_inexistente. Indica si el pasaje contiene alguna cita "
            "problemática y, si corresponde, el artículo correcto. En articulo usa CODIGO:NUMERO con el "
            "sufijo completo. Si el código es ambiguo, escribe sólo el número con su sufijo.\n\n"
            f"PASAJE:\n{row['text']}"
        )
        return prompt, _schema("citation_audit", {
            "citas": {"type": "array", "items": {
                "type": "object",
                "properties": {"articulo": {"type": "string"},
                               "estado": {"type": "string", "enum": list(CITATION_STATES)}},
                "required": ["articulo", "estado"], "additionalProperties": False,
            }},
            "hay_problema": {"type": "boolean"},
            "articulo_correcto": _NULLABLE_STR,
        })
    if track == "D":
        prompt = (
            f"{row['question']}\n\nDevuelve articulos_intermedios (la cadena completa de artículos, en orden), "
            "articulos_finales (la disposición a la que llega la remisión) y codigos_supletorios (cuerpos "
            "legales que rigen en subsidio, como CPC; lista vacía si no aplica)."
        )
        return prompt, _schema("multi_hop", {
            "articulos_intermedios": _STR_LIST, "articulos_finales": _STR_LIST, "codigos_supletorios": _STR_LIST,
        })
    if track == "E":
        prompt = (
            f"{row['question']}\n\nSi el caso exige revisión manual (feriados locales, suspensiones, "
            "notificaciones irregulares u otras circunstancias que el cómputo general no cubre), marca "
            "requiere_revision y deja fecha_vencimiento en null."
        )
        return prompt, _schema("deadline", {
            "fecha_vencimiento": _NULLABLE_STR, "articulo": {"type": "string"},
            "requiere_revision": {"type": "boolean"},
        })
    if track == "F":
        if taxonomy is None:
            raise ValueError("Track F needs the v3 taxonomy.")
        classes = [c["id"] for c in taxonomy["classes"]]
        subclasses = sorted({s for c in taxonomy["classes"] for s in c["subclasses"]})
        prompt = (
            "El siguiente texto se extrajo de un PDF (posiblemente escaneado y con errores de OCR). "
            "Clasifica el escrito según su petición principal.\n\n"
            f"CLASES:\n{_taxonomy_lines(taxonomy)}\n\nTEXTO EXTRAÍDO:\n{row['extracted_text']}"
        )
        return prompt, _schema("pdf_filing", {
            "clase": {"type": "string", "enum": classes}, "subclase": {"type": "string", "enum": subclasses},
        })
    raise ValueError(f"Track {track} is not evaluated by v3_eval")


def _taxonomy_lines(taxonomy: dict[str, Any]) -> str:
    return "\n".join(
        f"- {c['id']}: {c['description']} Subclases: {', '.join(c['subclasses'])}." for c in taxonomy["classes"]
    )


# --------------------------------------------------------------------------- scorers
def score_b(pred: dict[str, Any] | None, row: dict[str, Any]) -> dict[str, Any]:
    pred = pred or {}
    out: dict[str, Any] = {"pred_sentido": pred.get("sentido"), "pred_materia": pred.get("materia")}
    # A null gold marks a label the two annotation passes disagreed on: it is not scored.
    if row["gold_sentido"] is not None:
        out["sentido_correct"] = pred.get("sentido") == row["gold_sentido"]
    if row["gold_materia"] is not None:
        out["materia_correct"] = pred.get("materia") == row["gold_materia"]
    if row["gold_laws"]:
        laws = {law for law in map(normalize_law, pred.get("normas") or []) if law}
        out["laws_f1"] = _f1(laws, set(row["gold_laws"]))
    if row["gold_articles"]:
        articles = {normalize_uid(a) for a in pred.get("articulos") or []}
        out["articles_f1"] = _f1(articles, set(row["gold_articles"]))
    return out


def _matches_citation(raw: str, target: dict[str, Any]) -> bool:
    if target["uid"]:
        return uid_lookup_key(normalize_uid(raw)) == uid_lookup_key(target["uid"])
    return article_number_key(raw) == article_number_key(target["article_num"])


def score_c(pred: dict[str, Any] | None, row: dict[str, Any]) -> dict[str, Any]:
    pred = pred or {}
    flagged = pred.get("hay_problema")
    out: dict[str, Any] = {"flag_correct": flagged is row["expected_flag"], "pred_flag": flagged,
                           "variant": row["variant"], "trap_type": row.get("trap_type")}
    if row["variant"] == "trap":
        target = row["expected_citations"][row["target_mention"]]
        gold_state = TRAP_STATE[row["trap_type"]]
        states = {c.get("estado") for c in pred.get("citas") or []
                  if _matches_citation(c.get("articulo", ""), target)}
        out["target_state_correct"] = states == {gold_state}
        if row.get("expected_correct_uid"):
            out["correction_correct"] = normalize_uid(pred.get("articulo_correcto") or "") == row["expected_correct_uid"]
    return out


def score_d(pred: dict[str, Any] | None, row: dict[str, Any]) -> dict[str, Any]:
    pred = pred or {}
    finals = {normalize_uid(a) for a in pred.get("articulos_finales") or []}
    hops = {normalize_uid(a) for a in pred.get("articulos_intermedios") or []} | finals
    gold_hops = set(row["gold_hop_articles"])
    out: dict[str, Any] = {
        "task": row["task"],
        "final_correct": finals == set(row["gold_final_articles"]),
        "hop_recall": len(hops & gold_hops) / len(gold_hops),
    }
    if row.get("gold_supletory_codes"):
        codes = {c.strip().upper() for c in pred.get("codigos_supletorios") or []}
        out["supletory_f1"] = _f1(codes, set(row["gold_supletory_codes"]))
    return out


def score_e(pred: dict[str, Any] | None, row: dict[str, Any]) -> dict[str, Any]:
    pred = pred or {}
    review = pred.get("requiere_revision")
    gold_review = row["expected_status"] == "needs_review"
    due = pred.get("fecha_vencimiento")
    out: dict[str, Any] = {
        "task": row["task"], "pred_review": review, "gold_review": gold_review,
        "status_correct": review is gold_review and (not gold_review or due is None),
        "basis_correct": normalize_uid(pred.get("articulo") or "") == row["expected_legal_basis_uid"],
    }
    if not gold_review:
        out["date_correct"] = review is False and isinstance(due, str) and bool(_DATE_RE.match(due)) \
            and due == row["expected_due_date"]
    return out


def score_f(pred: dict[str, Any] | None, row: dict[str, Any]) -> dict[str, Any]:
    pred = pred or {}
    return {
        "variant": row["variant"],
        "label_correct": pred.get("clase") == row["gold_label"],
        "sublabel_correct": pred.get("clase") == row["gold_label"] and pred.get("subclase") == row["gold_sublabel"],
        "extraction_wer": row.get("extraction_wer"),
    }


SCORERS = {"B": score_b, "C": score_c, "D": score_d, "E": score_e, "F": score_f}


# --------------------------------------------------------------------------- track F extraction
def word_error_rate(reference: str, hypothesis: str) -> float:
    ref, hyp = reference.split(), hypothesis.split()
    if not ref:
        return 0.0 if not hyp else 1.0
    previous = list(range(len(hyp) + 1))
    for i, word in enumerate(ref, 1):
        current = [i]
        for j, other in enumerate(hyp, 1):
            current.append(min(previous[j] + 1, current[j - 1] + 1, previous[j - 1] + (word != other)))
        previous = current
    return previous[-1] / len(ref)


def extract_pdf_text(pdf_path: Path, *, dpi: int = 300, timeout: float = 120.0) -> tuple[str, str]:
    """Text layer via pdftotext; without one, Tesseract (spa) over pdftoppm renders. Returns (text, method)."""
    for tool in ("pdftotext", "pdftoppm", "tesseract"):
        if shutil.which(tool) is None:
            raise RuntimeError(f"{tool} is required for track F extraction")
    native = subprocess.run(["pdftotext", "-layout", str(pdf_path), "-"], capture_output=True, text=True,
                            timeout=timeout, check=True).stdout
    if native.strip():
        return native, "text_layer"
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(["pdftoppm", "-r", str(dpi), "-gray", "-png", str(pdf_path), f"{tmp}/p"],
                       capture_output=True, timeout=timeout, check=True)
        pages = []
        for png in sorted(Path(tmp).glob("p*.png")):
            pages.append(subprocess.run(["tesseract", str(png), "-", "-l", "spa"], capture_output=True, text=True,
                                        timeout=timeout, check=True).stdout)
    return "\n".join(pages), "ocr_tesseract"


def prepare_track_f(rows: list[dict[str, Any]], root: Path) -> list[dict[str, Any]]:
    prepared = []
    for row in rows:
        text, method = extract_pdf_text(root / row["pdf_path"])
        prepared.append(row | {"extracted_text": text, "extraction_method": method,
                               "extraction_wer": round(word_error_rate(row["expected_text"], text), 4)})
    return prepared


# --------------------------------------------------------------------------- runner
def _verified_bytes(path: Path, digest: str) -> bytes:
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(f"{path} differs from the frozen manifest")
    return data


def load_suite(manifest_path: Path) -> tuple[dict[str, Any], dict[str, list[dict[str, Any]]]]:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    root = manifest_path.resolve().parents[2]
    rows = {}
    for track, entry in manifest["tracks"].items():
        lines = _verified_bytes(root / entry["path"], entry["sha256"]).splitlines()
        rows[track] = [json.loads(line) for line in lines if line.strip()]
    return manifest, rows


def _read_predictions(pred_path: Path, *, resume: bool = False) -> list[dict[str, Any]]:
    """Recover only an unfinished last write. Never hide corruption inside a run."""
    records = []
    seen = set()
    with pred_path.open("rb+" if resume else "rb") as stream:
        for line_no, line in enumerate(stream, 1):
            if not line.strip():
                continue
            try:
                record = json.loads(line)
            except (json.JSONDecodeError, UnicodeDecodeError) as exc:
                if line.endswith(b"\n"):
                    raise ValueError(f"Corrupt prediction at {pred_path}:{line_no}") from exc
                if resume:
                    stream.truncate(stream.tell() - len(line))
                break
            key = (record["model"], record["condition"], record["id"])
            if key in seen:
                raise ValueError(f"Duplicate prediction at {pred_path}:{line_no}: {key}")
            seen.add(key)
            records.append(record)
            if resume and not line.endswith(b"\n"):
                stream.write(b"\n")
    return records


def _score(track: str, parsed: Any, row: dict[str, Any]) -> dict[str, Any]:
    """Score an answer; valid JSON of the wrong shape scores as an unparsed answer instead of aborting the run."""
    try:
        return SCORERS[track](parsed, row)
    except (AttributeError, TypeError, ValueError) as exc:
        return SCORERS[track](None, row) | {"score_error": type(exc).__name__}


def _retrieval_query(row: dict[str, Any]) -> str:
    return row.get("consulta") or row.get("text") or row.get("question") or row.get("extracted_text") or ""


def _resume_keys(pred_path: Path, meta: dict, suite: dict) -> set[tuple[str, str, str]]:
    if not pred_path.is_file() or not pred_path.stat().st_size:
        return set()
    meta_path = pred_path.with_name("run_meta.json")
    previous = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.is_file() else {}
    legacy = "evaluator_version" not in previous
    keys = ("suite_version", "corpus_sha256", "tracks") if legacy else meta.keys()
    if any(previous.get(k) != meta[k] for k in keys):
        raise ValueError("Cannot resume predictions with missing or different suite metadata or settings")
    if legacy:
        # Only B retained its original prompt and scores for null and schema-valid answers.
        _, fmt = build_task(suite["B"][0])
        validator = Draft202012Validator(fmt["json_schema"]["schema"])
        for rec in _read_predictions(pred_path):
            if rec["track"] != "B" or (rec["parsed"] is not None and not validator.is_valid(rec["parsed"])):
                raise ValueError("Incompatible evaluator version. Use a new run ID.")
    return {(r["model"], r["condition"], r["id"]) for r in _read_predictions(pred_path, resume=True)}


def run_v3(
    *,
    manifest_path: Path,
    run_dir: Path,
    models_cfg_path: Path,
    codes_dir: Path,
    tracks: list[str] | None = None,
    conditions: list[str] | None = None,
    models: list[str] | None = None,
    limit: int | None = None,
    base_url: str | None = None,
) -> Path:
    from legal_eval.omlx_client import OMLXClient

    manifest, suite = load_suite(manifest_path)
    root = manifest_path.resolve().parents[2]
    taxonomy = yaml.safe_load(_verified_bytes(root / manifest["taxonomy"]["path"], manifest["taxonomy"]["sha256"]))
    if "F" in (tracks or V3_TRACKS):
        for row in suite["F"]:
            pdf = root / row["pdf_path"]
            _verified_bytes(pdf, manifest["pdf_sha256"][pdf.name])
    cfg = yaml.safe_load(models_cfg_path.read_text(encoding="utf-8"))
    defaults = cfg["defaults"]
    model_list = [m for m in cfg["models"] if (m["id"] in models or m["short_name"] in models)] if models \
        else [m for m in cfg["models"] if m.get("tier") == "core"]
    if not model_list:
        raise ValueError("No matching models in configuration")
    if models and set(models) - {alias for m in model_list for alias in (m["id"], m["short_name"])}:
        raise ValueError("Unknown model in selection")
    if limit is not None and limit <= 0:
        raise ValueError("Limit must be positive")
    index = LegalCodeIndex(codes_dir)
    if index._corpus_sha256 != manifest["corpus_sha256"]:
        raise ValueError("BCN corpus differs from the frozen manifest")
    run_dir.mkdir(parents=True, exist_ok=True)
    pred_path = run_dir / "predictions.jsonl"
    meta_path = run_dir / "run_meta.json"
    meta = {
        "suite_version": manifest["version"], "corpus_sha256": manifest["corpus_sha256"],
        "tracks": {t: manifest["tracks"][t]["sha256"] for t in manifest["tracks"]},
        "evaluator_version": EVALUATOR_VERSION,
        "manifest_sha256": hashlib.sha256(json.dumps(manifest, sort_keys=True).encode()).hexdigest(),
        "settings_sha256": hashlib.sha256(json.dumps([defaults, cfg["models"]], sort_keys=True).encode()).hexdigest(),
    }
    done = _resume_keys(pred_path, meta, suite)
    with tempfile.NamedTemporaryFile("w", dir=run_dir, delete=False, encoding="utf-8") as tmp:
        tmp.write(json.dumps(meta, indent=2) + "\n")
    Path(tmp.name).replace(meta_path)

    with OMLXClient(base_url=base_url or cfg["server"]["base_url"],
                    timeout_seconds=float(cfg["server"].get("timeout_seconds", 180))) as client, \
            pred_path.open("a", encoding="utf-8") as sink:
        for track in tracks or list(V3_TRACKS):
            rows = suite[track][:limit] if limit else suite[track]
            rows = [r for r in rows if any(
                (m["short_name"], c, r["id"]) not in done
                for m in model_list for c in conditions or V3_CONDITIONS
            )]
            if track == "F":
                rows = prepare_track_f(rows, root)
            for model in model_list:
                for condition in conditions or list(V3_CONDITIONS):
                    for row in rows:
                        if (model["short_name"], condition, row["id"]) in done:
                            continue
                        prompt, response_format = build_task(row, taxonomy)
                        retrieved: list[str] = []
                        if condition == "B1_rag":
                            arts = index.retrieve_hybrid(_retrieval_query(row), top_k=int(defaults["rag_top_k"]))
                            retrieved = [a.uid for a in arts]
                            block = format_articles_block(arts, max_chars=int(defaults["rag_max_chars"]))
                            prompt = f"ARTÍCULOS RECUPERADOS DEL CORPUS BCN:\n{block}\n\n{prompt}"
                        result = client.chat_completion(
                            model=model["id"],
                            messages=[{"role": "system", "content": SYSTEM}, {"role": "user", "content": prompt}],
                            max_tokens=int(model.get("max_tokens", defaults["max_tokens"])),
                            temperature=float(defaults["temperature"]), seed=int(defaults["seed"]),
                            response_format=response_format, extra_body=model.get("disable_thinking_body") or {},
                        )
                        parsed = _parse_json(result.content)
                        valid = not result.error and parsed is not None and Draft202012Validator(
                            response_format["json_schema"]["schema"]
                        ).is_valid(parsed)
                        record = {
                            "model": model["short_name"], "condition": condition, "track": track, "id": row["id"],
                            "split": row.get("split"), "parsed": parsed, "parse_ok": valid,
                            "api_error": result.error, "latency_ms": result.latency_ms,
                            "prompt_tokens": result.prompt_tokens, "completion_tokens": result.completion_tokens,
                            "retrieved_uids": retrieved, "score": _score(track, parsed if valid else None, row),
                        }
                        sink.write(json.dumps(record, ensure_ascii=False) + "\n")
                        sink.flush()
                        done.add((model["short_name"], condition, row["id"]))
    return pred_path


def _mean(values: list[float]) -> float | None:
    return round(sum(values) / len(values), 4) if values else None


def summarize_v3(pred_path: Path) -> dict[str, Any]:
    """Per-model means, with temporal slices for B and PDF variants for F."""
    groups: dict[tuple[str, str, str], list[dict[str, Any]]] = defaultdict(list)
    for rec in _read_predictions(pred_path):
        groups[rec["model"], rec["condition"], rec["track"]].append(rec)
    summary: dict[str, Any] = {}
    for (model, condition, track), records in sorted(groups.items()):
        metrics: dict[str, Any] = {"n": len(records), "parse_rate": _mean([r["parse_ok"] for r in records])}
        metrics["api_errors"] = sum(bool(r.get("api_error")) for r in records)
        keys = Counter(k for r in records for k, v in r["score"].items() if isinstance(v, (bool, int, float)))
        for key in sorted(keys):
            if key.startswith(("pred_", "gold_")):
                continue
            metrics[key] = _mean([float(r["score"][key]) for r in records
                                  if isinstance(r["score"].get(key), (bool, int, float))])
        if track in {"B", "F"}:
            slices = defaultdict(list)
            for r in records:
                label = r["split"] if track == "B" else r["score"]["variant"]
                slices[label].append(r["score"])
            fields = ("sentido_correct", "materia_correct", "laws_f1", "articles_f1") if track == "B" else (
                "extraction_wer", "label_correct", "sublabel_correct",
            )
            for label, scores in sorted(slices.items()):
                metrics[f"n@{label}"] = len(scores)
                for key in fields:
                    values = [s[key] for s in scores if s.get(key) is not None]
                    metrics[f"{key}@{label}"] = _mean(values)
                    metrics[f"{key}_n@{label}"] = len(values)
        if track == "C":
            traps = [r for r in records if r["score"]["variant"] == "trap"]
            controls = [r for r in records if r["score"]["variant"] == "control"]
            metrics["trap_recall"] = _mean([r["score"]["pred_flag"] is True for r in traps])
            metrics["control_false_flag_rate"] = _mean([r["score"]["pred_flag"] is True for r in controls])
        if track == "E":
            abstain = [r for r in records if r["score"]["pred_review"] is True]
            gold = [r for r in records if r["score"]["gold_review"]]
            metrics["abstention_precision"] = _mean([r["score"]["status_correct"] for r in abstain])
            metrics["abstention_recall"] = _mean([r["score"]["status_correct"] for r in gold])
        summary.setdefault(model, {}).setdefault(condition, {})[track] = metrics
    return summary
