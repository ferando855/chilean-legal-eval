"""Audit benchmark datasets deterministically against the BCN corpus.

Usage:
    uv run python scripts/audit_datasets.py                       # legacy v1/v2 + sprint2 datasets
    uv run python scripts/audit_datasets.py --suite v3 --strict   # v3 suite, fail on critical findings

Writes a JSON report (results/audit/<suite>.json) and, with --markdown, a Markdown summary.
Frozen splits are never modified: errata are reported, not fixed in place.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import yaml

from legal_eval.audit import (
    audit_dataset,
    load_jsonl,
    near_duplicates,
    summarize,
    taxonomy_digit_leaks,
)
from legal_eval.dt_release import load_release
from legal_eval.errata import load_errata
from legal_eval.index import LegalCodeIndex
from legal_eval.paths import report_path

ROOT = Path(__file__).resolve().parents[1]
# name: (path, taxonomy, text field, real data?)
LEGACY = {
    "dev": ("data/dataset/dev.jsonl", "configs/taxonomy.yaml", "text", False),
    "test": ("data/dataset/test.jsonl", "configs/taxonomy.yaml", "text", False),
    "hard_normative": ("data/dataset/hard_normative.jsonl", "configs/taxonomy.yaml", "text", False),
    "v2_expanded": ("data/dataset/v2_expanded.jsonl", "configs/taxonomy.yaml", "text", False),
    "sprint2_multifuero": ("data/dataset/sprint2_multifuero.jsonl", "configs/taxonomy_v2.yaml", "text", False),
}


def v3_datasets() -> dict[str, tuple[str, str | None, str, bool]]:
    manifest_path = ROOT / "data" / "v3" / "manifest.json"
    if not manifest_path.is_file():
        return {}
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    return {
        f"v3_track_{track.lower()}": (entry["path"], entry.get("taxonomy"), entry["text_field"], entry["real_data"])
        for track, entry in manifest["tracks"].items()
    }


def _markdown(summary: dict, suite: str) -> str:
    lines = [
        f"# Auditoría determinista de datasets — suite `{suite}`",
        "",
        ("Generado por `scripts/audit_datasets.py`. Los splits congelados no se modifican: las erratas "
         "se documentan aquí y se corrigen sólo en versiones nuevas."),
        "",
        "## Resumen",
        "",
        "| Dataset | N | chars (mín/med/máx) | sin citas | etiquetas | críticos | advertencias |",
        "|---|---:|---|---:|---:|---:|---:|",
    ]
    for ds in summary["datasets"]:
        st = ds["stats"]
        crit = sum(1 for f in ds["findings"] if f["severity"] == "critical")
        warn = sum(1 for f in ds["findings"] if f["severity"] == "warning")
        lines.append(
            f"| `{ds['name']}` | {ds['n']} | {st['chars_min']}/{st['chars_median']:.0f}/{st['chars_max']} | "
            f"{st['zero_citation_items']} ({st['zero_citation_rate']:.0%}) | {st['n_labels']} | {crit} | {warn} |"
        )
    sev = summary["severity_counts"]
    lines += [
        "",
        (f"**Hallazgos críticos:** {sev.get('critical', 0)} · **advertencias:** {sev.get('warning', 0)} · "
         f"**informativos:** {sev.get('info', 0)}"),
        "",
        "## Fugas de dígitos en taxonomías",
        "",
    ]
    leaks = summary["taxonomy_digit_leaks"]
    lines += [f"- `{path}`: {', '.join(v) if v else 'sin fugas'}" for path, v in leaks.items()]
    lines += ["", "## Casi-duplicados (Jaccard de 5-gramas ≥ 0,80)", ""]
    cross = [p for p in summary["near_duplicates"] if p["cross_split"]]
    within = [p for p in summary["near_duplicates"] if not p["cross_split"]]
    lines.append(f"- Entre splits distintos: **{len(cross)}**")
    lines += [f"  - `{p['dataset_a']}:{p['id_a']}` ↔ `{p['dataset_b']}:{p['id_b']}` ({p['jaccard']})" for p in cross[:20]]
    lines.append(f"- Dentro de un mismo split (excluye pares control/trampa declarados): **{len(within)}**")
    lines += [f"  - `{p['dataset_a']}:{p['id_a']}` ↔ `{p['id_b']}` ({p['jaccard']})" for p in within[:20]]
    errata_path = ROOT / "data" / "dataset" / "errata.yaml"
    if suite in ("legacy", "all") and errata_path.is_file():
        errata = yaml.safe_load(errata_path.read_text(encoding="utf-8"))["errata"]
        lines += ["", "## Erratas confirmadas (registro `data/dataset/errata.yaml`)", "",
                  "| Dataset | ID | Tipo | Detalle | Corrección propuesta |", "|---|---|---|---|---|"]
        for row in errata:
            lines.append(
                f"| `{row['dataset']}` | `{row['item_id']}` | `{row['kind']}` | {' '.join(row['detail'].split())} | "
                f"{row['correction'] or '—'} |"
            )
    lines += ["", "## Hallazgos por dataset", ""]
    for ds in summary["datasets"]:
        lines += [f"### `{ds['name']}`", "", f"SHA-256 `{ds['sha256']}`", ""]
        st = ds["stats"]
        lines.append(f"- Categorías de citas en el texto: `{json.dumps(st['citation_categories'], ensure_ascii=False)}`")
        lines.append(f"- Estado de `gold_articles`: `{json.dumps(st['gold_article_status'], ensure_ascii=False)}`")
        lines.append(f"- Fueros/sedes: `{json.dumps(st['fueros'], ensure_ascii=False)}`")
        if not ds["findings"]:
            lines += ["- Sin hallazgos.", ""]
            continue
        lines += ["", "| Severidad | Chequeo | ID | Detalle |", "|---|---|---|---|"]
        for f in sorted(ds["findings"], key=lambda f: ({"critical": 0, "warning": 1, "info": 2}[f["severity"]], f["check"], f["item_id"] or "")):
            detail = f["detail"].replace("|", "\\|")
            lines.append(f"| {f['severity']} | `{f['check']}` | `{f['item_id']}` | {detail} |")
        lines.append("")
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--suite", choices=("legacy", "v3", "all"), default="legacy")
    parser.add_argument("--codes-dir", type=Path, default=ROOT / "data" / "codes")
    parser.add_argument("--out", type=Path, default=None)
    parser.add_argument("--markdown", type=Path, default=None)
    parser.add_argument("--strict", action="store_true", help="Exit 1 when critical findings exist.")
    args = parser.parse_args()

    selected: dict[str, tuple[str, str | None, str, bool]] = {}
    if args.suite in ("legacy", "all"):
        selected.update(LEGACY)
    if args.suite in ("v3", "all"):
        v3 = v3_datasets()
        if not v3:
            print("No v3 manifest at data/v3/manifest.json", file=sys.stderr)
            return 2
        approved = load_release(ROOT / "data/real/dt")
        if load_jsonl(ROOT / v3["v3_track_b"][0]) != approved:
            raise SystemExit("Unapproved Track B input. Aborting before writing reports.")
        selected.update(v3)

    index = LegalCodeIndex(args.codes_dir)
    errata = load_errata(ROOT / "data" / "dataset" / "errata.yaml")
    audits, dedup_items, taxonomies = [], [], {}
    for name, (rel_path, taxonomy_rel, text_field, real) in selected.items():
        path = ROOT / rel_path
        taxonomy = None
        if taxonomy_rel:
            taxonomy = yaml.safe_load((ROOT / taxonomy_rel).read_text(encoding="utf-8"))
            taxonomies[taxonomy_rel] = ROOT / taxonomy_rel
        audits.append(audit_dataset(name, path, index, taxonomy=taxonomy, text_field=text_field,
                                    synthetic=not real, errata=errata))
        for row in load_jsonl(path):
            dedup_items.append((name, str(row["id"]), str(row.get(text_field) or ""), row.get("pair_id")))

    pairs = near_duplicates([(d, i, t) for d, i, t, _ in dedup_items])
    pair_ids = {(d, i): p for d, i, _, p in dedup_items}
    pairs = [
        p for p in pairs
        if not (p[0] == p[2] and pair_ids.get((p[0], p[1])) and pair_ids.get((p[0], p[1])) == pair_ids.get((p[2], p[3])))
    ]
    leaks = {rel: taxonomy_digit_leaks(path) for rel, path in taxonomies.items()}
    summary = summarize(audits, pairs, leaks)
    summary["suite"] = args.suite
    summary["corpus_sha256"] = index._corpus_sha256

    out = args.out or ROOT / "results" / "audit" / f"{args.suite}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    if args.markdown:
        args.markdown.write_text(_markdown(summary, args.suite), encoding="utf-8")
    sev = summary["severity_counts"]
    print(json.dumps({"out": report_path(out), **sev}, ensure_ascii=False))
    return 1 if args.strict and sev.get("critical", 0) else 0


if __name__ == "__main__":
    raise SystemExit(main())
