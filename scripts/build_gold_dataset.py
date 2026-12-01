"""Validate and materialize data/dataset/dev.jsonl (24 cases) and test.jsonl (120 cases).

Every gold_article UID is strictly cross-checked against data/codes/corpus_articles.jsonl,
and every label/sublabel pair is validated against configs/taxonomy.yaml.
"""

from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

import yaml

# Allow importing sibling scripts
sys.path.insert(0, str(Path(__file__).resolve().parent))
from dataset_cases_part1 import CASES_PART_1
from dataset_cases_part2 import CASES_PART_2


def main() -> None:
    root = Path(__file__).resolve().parent.parent
    taxonomy = yaml.safe_load((root / "configs/taxonomy.yaml").read_text(encoding="utf-8"))
    valid_map = {c["id"]: set(c["subclasses"]) for c in taxonomy["classes"]}

    corpus_path = root / "data/codes/corpus_articles.jsonl"
    valid_uids = {
        json.loads(line)["uid"]
        for line in corpus_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    }

    all_cases = CASES_PART_1 + CASES_PART_2
    seen_ids: set[str] = set()
    seen_texts: set[str] = set()
    errors: list[str] = []

    for c in all_cases:
        cid = c["id"]
        if cid in seen_ids:
            errors.append(f"Duplicate id: {cid}")
        seen_ids.add(cid)

        txt_key = c["text"].strip()
        if txt_key in seen_texts:
            errors.append(f"Duplicate text in: {cid}")
        seen_texts.add(txt_key)

        lbl = c["gold_label"]
        sub = c["gold_sublabel"]
        if lbl not in valid_map:
            errors.append(f"{cid}: invalid label '{lbl}'")
        elif sub not in valid_map[lbl]:
            errors.append(f"{cid}: invalid sublabel '{sub}' for label '{lbl}'")

        if c["tier"] not in {"standard", "borderline"}:
            errors.append(f"{cid}: invalid tier '{c['tier']}'")
        if c["split"] not in {"dev", "test"}:
            errors.append(f"{cid}: invalid split '{c['split']}'")

        for uid in c.get("gold_articles") or []:
            if uid not in valid_uids:
                errors.append(f"{cid}: gold_article '{uid}' not found in official BCN corpus!")

    if errors:
        print("DATASET VALIDATION ERRORS:")
        for e in errors:
            print("  -", e)
        sys.exit(1)

    out_dir = root / "data/dataset"
    out_dir.mkdir(parents=True, exist_ok=True)

    for split_name in ("dev", "test"):
        subset = [c for c in all_cases if c["split"] == split_name]
        out_path = out_dir / f"{split_name}.jsonl"
        with out_path.open("w", encoding="utf-8") as f:
            for c in subset:
                f.write(json.dumps(c, ensure_ascii=False) + "\n")
        by_class = Counter(c["gold_label"] for c in subset)
        by_tier = Counter(c["tier"] for c in subset)
        print(
            f"Wrote {out_path} ({len(subset)} cases) | classes={len(by_class)} "
            f"(min={min(by_class.values())}, max={max(by_class.values())}) | tiers={dict(by_tier)}"
        )

    print("ALL 144 GOLD CASES VALIDATED AGAINST BCN CORPUS & TAXONOMY (0 errors).")


if __name__ == "__main__":
    main()
