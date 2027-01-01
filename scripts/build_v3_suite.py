#!/usr/bin/env python3
"""Build and freeze the Chilean Judicial Benchmark v3.1 suite (tracks A-F).

    uv run python scripts/build_v3_suite.py            # (re)build data/v3 and its manifest
    uv run python scripts/build_v3_suite.py --check    # verify files on disk match the frozen manifest
    uv run python scripts/build_v3_suite.py --verify-rebuild  # rebuild in a temp dir, compare bytes

Every track is built from fixed seeds against a fixed BCN corpus SHA-256 and a fixed snapshot of
generalized Dirección del Trabajo questions, so a rebuild is byte-identical.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import sys
import tempfile
from collections import Counter
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))

from v3_tracks import (
    build_track_a,
    build_track_c,
    build_track_d,
    build_track_e,
    build_track_f,
)

from legal_eval.audit import load_jsonl, near_duplicates
from legal_eval.bcn_ingest import read_corpus
from legal_eval.catalog import (
    APPROVED_DEADLINES_CATALOG_SHA256,
    DEADLINES_CATALOG_SHA256,
    verify_deadlines_catalog,
)
from legal_eval.dt_release import load_release
from legal_eval.index import LegalCodeIndex

VERSION = "3.1"
SEEDS = {"A": 2025, "C": 2026, "D": 2027, "E": 2028, "F": 2029}
TAXONOMY = "configs/taxonomy_v3.yaml"
DT_DOCUMENTS = "data/real/dt/documents.jsonl"
# Independent blind second annotation pass of track B (LLM reviewer, not a human lawyer); see docs.
DT_ANNOTATIONS = "data/real/dt/annotations_pass2.jsonl"
# track: (file, description, text field the model reads, taxonomy, real data?)
TRACKS = {
    "A": ("track_a_classification.jsonl", "Clasificación interfuero y multi-petición en escritos largos",
          "text", TAXONOMY, False),
    "B": ("track_b_real_rulings.jsonl", "Preguntas generales derivadas de dictámenes DT: sentido, materia, norma",
          "consulta", None, True),
    "C": ("track_c_citation_traps.jsonl", "Citas alteradas, derogadas, ambiguas y de numeración histórica",
          "text", None, False),
    "D": ("track_d_multihop.jsonl", "Remisiones multi-salto y supletoriedad entre cuerpos legales",
          "question", None, False),
    "E": ("track_e_deadlines.jsonl", "Cómputo de plazos y abstención needs_review", "question", None, False),
    "F": ("track_f_pdf_ocr.jsonl", "Auditoría de PDF nativos y escaneados (OCR)", "expected_text", TAXONOMY, False),
}
F_POOL_PER_SUBCLASS = 2
MIN_TOTAL_ITEMS = 750


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _write_jsonl(path: Path, rows: list[dict]) -> None:
    path.write_text("".join(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n" for r in rows), encoding="utf-8")


def build(out_dir: Path) -> dict:
    if not verify_deadlines_catalog():
        # An unapproved catalog makes list_deadlines() empty, which would silently drop track E.
        raise RuntimeError("deadlines catalog does not match its approved SHA-256")
    index = LegalCodeIndex(ROOT / "data/codes")
    taxonomy = yaml.safe_load((ROOT / TAXONOMY).read_text(encoding="utf-8"))
    questions = load_release((ROOT / DT_DOCUMENTS).parent)
    out_dir.mkdir(parents=True, exist_ok=True)
    pdf_dir = out_dir / "pdf"
    for stale in pdf_dir.glob("*.pdf"):
        stale.unlink()

    rows: dict[str, list[dict]] = {}
    rows["A"] = build_track_a(index, random.Random(SEEDS["A"]), taxonomy)
    rows["B"] = questions
    rows["C"] = build_track_c(index, random.Random(SEEDS["C"]))
    rows["D"] = build_track_d(index, random.Random(SEEDS["D"]))
    rows["E"] = build_track_e(random.Random(SEEDS["E"]))
    # Track F renders a separate pool of filings (own seed), so no text is shared with track A.
    f_pool = build_track_a(index, random.Random(SEEDS["F"]), taxonomy, per_subclass=F_POOL_PER_SUBCLASS)
    rows["F"] = build_track_f(f_pool, random.Random(SEEDS["F"]), pdf_dir)
    for track, items in rows.items():
        for row in items:
            row["track"] = track
            row.setdefault("split", f"v3_track_{track.lower()}")

    manifest: dict = {
        "suite": "chilean-judicial-benchmark",
        "version": VERSION,
        "corpus_sha256": index._corpus_sha256,
        "deadlines_catalog_sha256": APPROVED_DEADLINES_CATALOG_SHA256,
        "taxonomy": {"path": TAXONOMY, "sha256": sha256_file(ROOT / TAXONOMY)},
        "real_sources": {"path": DT_DOCUMENTS, "sha256": sha256_file(ROOT / DT_DOCUMENTS), "documents": len(questions)},
        "annotations_pass2": {"path": DT_ANNOTATIONS, "sha256": sha256_file(ROOT / DT_ANNOTATIONS),
                              "annotator": "agente LLM independiente, ciego al oro (no revisión humana)"},
        "seeds": SEEDS,
        "tracks": {},
    }
    for track, (name, description, text_field, taxonomy_path, real) in TRACKS.items():
        path = out_dir / name
        _write_jsonl(path, rows[track])
        manifest["tracks"][track] = {
            "path": f"data/v3/{name}", "description": description, "n": len(rows[track]),
            "sha256": sha256_file(path), "text_field": text_field, "taxonomy": taxonomy_path, "real_data": real,
        }
    manifest["pdf_sha256"] = {p.name: sha256_file(p) for p in sorted(pdf_dir.glob("*.pdf"))}
    manifest["total_items"] = sum(len(items) for items in rows.values())
    a = rows["A"]
    manifest["stats"] = {
        "track_a_zero_citation_share": round(sum(r["zero_citation"] for r in a) / len(a), 3),
        "track_b_splits": dict(sorted(Counter(r["split"] for r in rows["B"]).items())),
        "track_b_sentido": dict(sorted(Counter(str(r["gold_sentido"]) for r in rows["B"]).items())),
        "track_b_materia": dict(sorted(Counter(str(r["gold_materia"]) for r in rows["B"]).items())),
        "track_b_scored": {
            field: sum(bool(r[field]) for r in rows["B"])
            for field in ("gold_sentido", "gold_materia", "gold_laws", "gold_articles")
        },
        "track_c_trap_types": dict(sorted(Counter(r.get("trap_type") or "control" for r in rows["C"]).items())),
        "track_e_status": dict(sorted(Counter(r["expected_status"] for r in rows["E"]).items())),
        "track_f_variants": dict(sorted(Counter(r["variant"] for r in rows["F"]).items())),
    }
    texts = [(t, r["id"], r[TRACKS[t][2]]) for t, items in rows.items() for r in items]
    duplicates = [d for d in near_duplicates(texts) if d[0] != d[2]]
    manifest["cross_track_near_duplicates"] = len(duplicates)
    if duplicates:
        raise RuntimeError(f"Cross-track near-duplicates: {duplicates[:5]}")
    if manifest["total_items"] < MIN_TOTAL_ITEMS:
        raise RuntimeError(f"Suite has {manifest['total_items']} items, below {MIN_TOTAL_ITEMS}")
    (out_dir / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return manifest


def check(out_dir: Path) -> list[str]:
    """Differences between files on disk and the frozen manifest (empty list: suite intact)."""
    manifest = json.loads((out_dir / "manifest.json").read_text(encoding="utf-8"))
    problems = []
    try:
        approved = load_release((ROOT / DT_DOCUMENTS).parent)
        if load_jsonl(out_dir / TRACKS["B"][0]) != approved:
            problems.append("Track B differs from the approved DT release")
    except (OSError, ValueError):
        problems.append("Invalid DT release")
    for track, entry in manifest["tracks"].items():
        path = out_dir / Path(entry["path"]).name
        if not path.is_file() or sha256_file(path) != entry["sha256"]:
            problems.append(f"track {track}: {entry['path']} differs from manifest")
    for name, digest in manifest["pdf_sha256"].items():
        path = out_dir / "pdf" / name
        if not path.is_file() or sha256_file(path) != digest:
            problems.append(f"pdf {name} differs from manifest")
    extra = {p.name for p in (out_dir / "pdf").glob("*.pdf")} - set(manifest["pdf_sha256"])
    problems += [f"pdf {name} not in manifest" for name in sorted(extra)]
    for key in ("taxonomy", "real_sources", "annotations_pass2"):
        path = manifest[key]["path"]
        if sha256_file(ROOT / path) != manifest[key]["sha256"]:
            problems.append(f"{key}: {path} differs from manifest")
    # read_corpus validates the corpus file against its own manifest without (re)building the sqlite index.
    if read_corpus(ROOT / "data/codes")[1]["corpus_sha256"] != manifest["corpus_sha256"]:
        problems.append("BCN corpus SHA-256 differs from manifest")
    if DEADLINES_CATALOG_SHA256 != manifest["deadlines_catalog_sha256"]:
        problems.append("deadlines catalog SHA-256 differs from manifest")
    return problems


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out-dir", type=Path, default=ROOT / "data/v3")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="Verify the frozen suite against its manifest.")
    mode.add_argument("--verify-rebuild", action="store_true", help="Rebuild in a temp dir and compare bytes.")
    args = parser.parse_args()

    if args.check:
        problems = check(args.out_dir)
        print("\n".join(problems) or "v3 suite matches its frozen manifest")
        return 1 if problems else 0
    if args.verify_rebuild:
        frozen = json.loads((args.out_dir / "manifest.json").read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as tmp:
            rebuilt = build(Path(tmp))
        same = rebuilt == frozen
        print("rebuild is byte-identical" if same else "rebuild DIFFERS from frozen manifest")
        return 0 if same else 1
    manifest = build(args.out_dir)
    print(json.dumps({k: manifest[k] for k in ("total_items", "stats")} | {
        "tracks": {t: e["n"] for t, e in manifest["tracks"].items()}}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
