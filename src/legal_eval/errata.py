"""Load-time corrections for sealed splits whose gold depends on the corpus version.

Sealed JSONL files are never rewritten: an errata row with ``kind: corpus_drift`` records
the corpus under which a citation's category changed, and ``apply_corpus_drift`` applies the
correction in memory only when the active corpus matches that SHA-256.
"""

from __future__ import annotations

from copy import deepcopy
from pathlib import Path
from typing import Any

import yaml

CORPUS_DRIFT = "corpus_drift"


def load_errata(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    return (yaml.safe_load(path.read_text(encoding="utf-8")) or {}).get("errata", [])


def corpus_drift_entries(errata: list[dict[str, Any]], dataset: str, corpus_sha256: str) -> dict[str, dict]:
    entries: dict[str, dict] = {}
    for row in errata:
        if row["kind"] == CORPUS_DRIFT and row["dataset"] == dataset and row["corpus_sha256"] == corpus_sha256:
            if row["item_id"] in entries:
                raise ValueError(f"duplicate corpus_drift erratum for {dataset}:{row['item_id']}")
            entries[row["item_id"]] = row
    return entries


def apply_corpus_drift(
    rows: list[dict[str, Any]], errata: list[dict[str, Any]], dataset: str, corpus_sha256: str,
) -> list[dict[str, Any]]:
    """Return rows with drifted citation gold replaced; invalidated traps leave their pair."""
    entries = corpus_drift_entries(errata, dataset, corpus_sha256)
    out = []
    for row in rows:
        entry = entries.get(row["id"])
        if entry is None:
            out.append(row)
            continue
        fixed = deepcopy(row)
        mention = fixed["expected_citations"][entry["mention_index"]]
        mention.update(entry["drifted_mention"])
        fixed["expected_citation_audit"] = entry["drifted_summary"]
        if entry.get("invalidates_trap"):
            # Without a trap the pair no longer measures citation robustness.
            fixed["variant"] = "trap_invalidated"
            fixed["target_mention"] = None
        fixed["errata_applied"] = entry["kind"]
        out.append(fixed)
    return out
