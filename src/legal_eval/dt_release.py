"""The public DT boundary. Never serialize a parsed ruling or a reviewer note."""

from __future__ import annotations

import hashlib
import json
import re
from collections import Counter
from pathlib import Path

from legal_eval.pii import residual_pii
from legal_eval.real_sources import DT_LICENSE_NOTE, DT_SOURCE_ORG, MATERIA_LABELS, SENTIDO_LABELS

# Independent of the generated manifests. Updating the reviewed questions or
# labels is an explicit change, never a side effect of fetching or rebuilding.
APPROVED = {
    "documents.jsonl": "927ab8dfc06a715898d954787ec8297c174219cb1a1b8fa654c9ab8fb1dc6fc5",
    "annotations_pass2.jsonl": "4595d7386781674af557b21a6c25c910e3e21083b87588426b86b95313122be5",
}
HOMEPAGE = "https://www.dt.gob.cl/"
SPLITS = {"dev_2023_2024", "holdout_2025_2026"}
FIELDS = {"doc_id", "split", "source_org", "consulta", "sentido", "materia", "gold_laws", "gold_articles"}
MIN_GROUP = 2


def build_track_b(documents: list[dict], reviews: list[dict]) -> list[dict]:
    """Join minimized snapshots, rejecting unexpected fields and singleton label combinations."""
    rows = []
    seen = set()
    groups = Counter()
    for n, (doc, review) in enumerate(zip(documents, reviews, strict=True), 1):
        if set(doc) != FIELDS or set(review) != {"doc_id", "sentido", "materia", "label_problem"}:
            raise ValueError("Unexpected DT fields")
        key = f"DT-Q{n:03d}"
        query = doc["consulta"]
        if (doc["doc_id"] != key or review["doc_id"] != key or doc["source_org"] != DT_SOURCE_ORG
                or doc["split"] not in SPLITS or query in seen):
            raise ValueError("Invalid DT linkage or attribution")
        if not re.fullmatch(r"¿[A-ZÁÉÍÓÚÑ][a-záéíóúñü ,]{25,220}\?", query) or residual_pii(query):
            raise ValueError("Unsafe DT question")
        seen.add(query)
        sentido, materia = doc["sentido"], doc["materia"]
        laws, articles = doc["gold_laws"], doc["gold_articles"]
        expected_problem = False if sentido else None
        if (sentido not in (*SENTIDO_LABELS, None) or materia not in (*MATERIA_LABELS, None)
                or review["sentido"] != sentido or review["materia"] != materia
                or review["label_problem"] is not expected_problem
                or not any((sentido, materia, laws, articles))):
            raise ValueError("Invalid or disputed DT labels")
        for values, pattern in [(laws, r"C_TRAB|LEY_\d{5}"), (articles, r"C_TRAB:\d{1,3}")]:
            if values != sorted(set(values)) or any(not re.fullmatch(pattern, v) for v in values):
                raise ValueError("Invalid DT references")
        groups[doc["split"], sentido, materia, tuple(laws), tuple(articles)] += 1
        rows.append({
            "id": f"B-Q{n:03d}", "track": "B", "split": doc["split"],
            "source_doc_id": key, "source_org": DT_SOURCE_ORG, "source_url": HOMEPAGE,
            "license_note": DT_LICENSE_NOTE, "consulta": query,
            "gold_sentido": sentido, "gold_materia": materia, "gold_laws": laws, "gold_articles": articles,
            "annotation": {
                "pass1": {"sentido": sentido, "materia": materia, "method": "regex"},
                "pass2": {k: review[k] for k in ("sentido", "materia", "label_problem")},
                "sentido_agreement": sentido is not None,
                "materia_agreement": materia is not None,
            },
        })
    if not groups or min(groups.values()) < MIN_GROUP:
        raise ValueError("Unique DT metadata combination")
    return rows


def release_manifest() -> dict:
    return {
        "source_org": DT_SOURCE_ORG, "source_url": HOMEPAGE,
        "representation": "generalized_questions", "license_note": DT_LICENSE_NOTE,
        "documents": 166, "minimum_metadata_group": MIN_GROUP,
        "documents_sha256": APPROVED["documents.jsonl"],
        "annotations_sha256": APPROVED["annotations_pass2.jsonl"],
    }


def load_release(directory: Path) -> list[dict]:
    inputs = []
    for name, expected in APPROVED.items():
        data = (directory / name).read_bytes()
        if hashlib.sha256(data).hexdigest() != expected:
            raise ValueError("DT input differs from the approved release")
        inputs.append([json.loads(line) for line in data.splitlines()])
    manifest = release_manifest()
    if (json.loads((directory / "manifest.json").read_bytes()) != manifest
            or len(inputs[0]) != manifest["documents"]):
        raise ValueError("Invalid DT release manifest")
    return build_track_b(*inputs)
