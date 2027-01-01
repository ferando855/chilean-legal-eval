"""Deterministic dataset audit: citations against BCN, leakage, duplicates, coverage and PII."""

from __future__ import annotations

import hashlib
import json
import re
import statistics
import unicodedata
from collections import Counter, defaultdict
from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

from legal_eval.errata import apply_corpus_drift
from legal_eval.index import LegalCodeIndex
from legal_eval.paths import report_path
from legal_eval.pii import find_pii, is_valid_rut

SHINGLE_SIZE = 5
NEAR_DUPLICATE_JACCARD = 0.80
TRAP_FIELDS = ("expected_citation_audit", "expected_citations")


@dataclass(slots=True)
class Finding:
    severity: str  # "critical" | "warning" | "info"
    check: str
    dataset: str
    item_id: str | None
    detail: str

    def as_dict(self) -> dict[str, Any]:
        return {
            "severity": self.severity, "check": self.check, "dataset": self.dataset,
            "item_id": self.item_id, "detail": self.detail,
        }


@dataclass(slots=True)
class DatasetAudit:
    name: str
    path: str
    sha256: str
    n: int
    stats: dict[str, Any] = field(default_factory=dict)
    findings: list[Finding] = field(default_factory=list)


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def _fold(text: str) -> str:
    decomposed = unicodedata.normalize("NFKD", text.lower())
    return "".join(ch for ch in decomposed if not unicodedata.combining(ch))


def shingles(text: str, size: int = SHINGLE_SIZE) -> set[str]:
    tokens = re.findall(r"\w+", _fold(text))
    if len(tokens) < size:
        return {" ".join(tokens)} if tokens else set()
    return {" ".join(tokens[i:i + size]) for i in range(len(tokens) - size + 1)}


def near_duplicates(
    items: list[tuple[str, str, str]], threshold: float = NEAR_DUPLICATE_JACCARD,
) -> list[tuple[str, str, str, str, float]]:
    """Return (dataset_a, id_a, dataset_b, id_b, jaccard) pairs above the threshold.

    ``items`` holds (dataset, id, text). Candidate pairs come from an inverted index, so
    only items sharing at least one shingle are compared.
    """
    sets = [shingles(text) for _, _, text in items]
    postings: dict[str, list[int]] = defaultdict(list)
    for position, values in enumerate(sets):
        for value in values:
            postings[value].append(position)
    shared: Counter[tuple[int, int]] = Counter()
    for members in postings.values():
        if len(members) > 400:  # boilerplate shingle shared by most filings: uninformative
            continue
        for i, left in enumerate(members):
            for right in members[i + 1:]:
                shared[left, right] += 1
    pairs = []
    for (left, right), common in shared.items():
        union = len(sets[left]) + len(sets[right]) - common
        if union and common / union >= threshold:
            a, b = items[left], items[right]
            pairs.append((a[0], a[1], b[0], b[1], round(common / union, 3)))
    return sorted(pairs, key=lambda pair: -pair[4])


def taxonomy_digit_leaks(taxonomy_path: Path) -> list[str]:
    """Closed-book taxonomies must not carry article numbers that would leak gold answers."""
    taxonomy = yaml.safe_load(taxonomy_path.read_text(encoding="utf-8"))
    leaks = []
    for cls in taxonomy.get("classes", []):
        for key in ("name", "description"):
            if re.search(r"\d", str(cls.get(key, ""))):
                leaks.append(f"{cls['id']}.{key}")
    for entry in taxonomy.get("otrosies_vocabulary", []):
        if re.search(r"\d", str(entry.get("description", ""))):
            leaks.append(f"otrosies.{entry['id']}")
    return leaks


def _label_fields(row: dict[str, Any]) -> tuple[str | None, str | None]:
    return row.get("gold_label"), row.get("gold_sublabel")


def audit_dataset(
    name: str, path: Path, index: LegalCodeIndex, *, taxonomy: dict[str, Any] | None = None,
    text_field: str = "text", synthetic: bool = True, errata: list[dict[str, Any]] | None = None,
) -> DatasetAudit:
    rows = apply_corpus_drift(load_jsonl(path), errata or [], path.stem, index._corpus_sha256)
    report = DatasetAudit(name, report_path(path), hashlib.sha256(path.read_bytes()).hexdigest(), len(rows))

    def add(finding: Finding) -> None:
        if not synthetic:
            # Never echo excerpts, source IDs or other untrusted values in public reports.
            finding.detail = "Detalle reservado"
            finding.item_id = None
        report.findings.append(finding)

    for row in rows:
        if row.get("errata_applied"):
            add(Finding("info", "corpus_drift_errata_applied", name, str(row["id"]),
                        "Oro de citas corregido en memoria por deriva del corpus (data/dataset/errata.yaml)."))
    ids = Counter(str(row.get("id")) for row in rows)
    for item_id, count in ids.items():
        if count > 1:
            add(Finding("critical", "duplicate_id", name, item_id, f"{count} filas comparten el ID."))

    classes = {c["id"]: set(c["subclasses"]) for c in (taxonomy or {}).get("classes", [])}
    lengths, zero_citation, categories = [], 0, Counter()
    labels, sublabels, fueros = Counter(), Counter(), Counter()
    gold_status = Counter()
    for row in rows:
        item_id = str(row.get("id"))
        text = str(row.get(text_field) or "")
        lengths.append(len(text))
        label, sublabel = _label_fields(row)
        if label is not None:
            labels[label] += 1
            sublabels[f"{label}/{sublabel}"] += 1
            if classes and (label not in classes or sublabel not in classes[label]):
                add(Finding("critical", "label_outside_taxonomy", name, item_id, f"{label}/{sublabel}"))
        fueros[row.get("fuero") or row.get("sede") or "n/a"] += 1

        audit = index.check_citations(text)
        cites = audit["citations"]
        if not cites:
            zero_citation += 1
        is_trap = row.get("variant") in {"trap", "trap_invalidated"} or any(key in row for key in TRAP_FIELDS)
        for cite in cites:
            categories[cite["category"]] += 1
            if cite["category"] in {"not_found", "ambiguous_code"} and not is_trap:
                add(Finding(
                    "warning", f"text_citation_{cite['category']}", name, item_id,
                    f"«{cite['raw'][:90]}» → {cite['uid'] or 'sin cuerpo legal'} {cite['subpart'] or ''}: {cite['reason']}",
                ))
            elif cite["category"] in {"derogado", "parcialmente_derogado"} and not is_trap:
                add(Finding(
                    "info", f"text_citation_{cite['category']}", name, item_id,
                    f"«{cite['raw'][:90]}» → {cite['uid']}",
                ))
        if expected := row.get("expected_citation_audit"):
            observed = {key: audit["summary"][key] for key in expected if key in audit["summary"]}
            if observed != {key: expected[key] for key in observed}:
                add(Finding("critical", "citation_audit_drift", name, item_id, f"esperado={expected} observado={observed}"))

        for uid in row.get("gold_articles") or []:
            record = index.get_by_uid(uid)
            if record is None:
                gold_status["missing"] += 1
                add(Finding("critical", "gold_article_missing", name, item_id, uid))
                continue
            gold_status[record.status] += 1
            if record.status != "vigente":
                add(Finding(
                    "warning", "gold_article_not_vigente", name, item_id,
                    f"{uid} figura {record.status} en el corpus BCN.",
                ))

        for match in find_pii(text, include_names=not synthetic):
            if match.kind == "rut" and synthetic and not is_valid_rut(match.value):
                continue
            severity = "critical" if match.kind in {"rut", "email", "phone", "account"} else "warning"
            if not synthetic:
                severity = "critical"
            elif match.kind in {"address", "plate", "case"}:
                severity = "info"
            add(Finding(severity, f"pii_{match.kind}", name, item_id, "Coincidencia reservada"))

    report.stats = {
        "chars_min": min(lengths) if lengths else 0,
        "chars_median": statistics.median(lengths) if lengths else 0,
        "chars_max": max(lengths) if lengths else 0,
        "zero_citation_items": zero_citation,
        "zero_citation_rate": round(zero_citation / len(rows), 3) if rows else 0,
        "citation_categories": dict(categories),
        "gold_article_status": dict(gold_status),
        "labels": dict(sorted(labels.items())),
        "n_labels": len(labels),
        "n_sublabels": len(sublabels),
        "fueros": dict(sorted(fueros.items())),
    }
    return report


def summarize(audits: Iterable[DatasetAudit], cross_duplicates: list[tuple], digit_leaks: dict[str, list[str]]) -> dict[str, Any]:
    audits = list(audits)
    severities = Counter(f.severity for audit in audits for f in audit.findings)
    severities["critical"] += sum(1 for pair in cross_duplicates if pair[0] != pair[2])
    severities["critical"] += sum(len(v) for v in digit_leaks.values())
    return {
        "datasets": [
            {
                "name": a.name, "path": a.path, "sha256": a.sha256, "n": a.n, "stats": a.stats,
                "findings_by_check": dict(Counter(f.check for f in a.findings)),
                "findings": [f.as_dict() for f in a.findings],
            }
            for a in audits
        ],
        "near_duplicates": [
            {"dataset_a": a, "id_a": ia, "dataset_b": b, "id_b": ib, "jaccard": j, "cross_split": a != b}
            for a, ia, b, ib, j in cross_duplicates
        ],
        "taxonomy_digit_leaks": digit_leaks,
        "severity_counts": dict(severities),
    }
