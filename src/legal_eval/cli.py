"""CLI entrypoint for chilean-legal-eval."""

from __future__ import annotations

import argparse
import json
import os
from dataclasses import asdict
from datetime import datetime
from pathlib import Path

import numpy as np
from rich.console import Console
from rich.table import Table

from legal_eval.bcn_ingest import BCN_PROFILES, fetch_and_ingest_codes
from legal_eval.index import LegalCodeIndex
from legal_eval.omlx_client import OMLXClient
from legal_eval.report import write_run_report
from legal_eval.runner import load_models_config, run_benchmark

console = Console()


def cmd_ingest(args: argparse.Namespace) -> None:
    codes_dir = Path(args.codes_dir)
    manifest = fetch_and_ingest_codes(
        codes_dir, force=args.force, profile=args.profile, use_gzip=args.gzip
    )
    console.print(
        f"[green]Ingested {manifest['total_articles']} official BCN articles "
        f"({manifest['profile']}; {manifest['corpus_file']}). "
        "Sentinels passed; no UID collisions.[/green]"
    )
    for code, info in manifest["codes"].items():
        console.print(f"  - {code}: {info['article_count']} articles (idNorma={info['id_norma']})")
    idx = LegalCodeIndex(codes_dir)
    console.print(f"[green]SQLite FTS5 BM25 indexed {len(idx.all_articles())} articles.[/green]")


def _resolve_base_url(cli_base_url: str | None, cfg_base_url: str) -> str:
    return cli_base_url or os.environ.get("OMLX_BASE_URL") or cfg_base_url


def cmd_build_embeddings(args: argparse.Namespace) -> None:
    cfg = load_models_config(Path(args.models_config))
    base_url = _resolve_base_url(args.base_url, cfg["server"]["base_url"])
    emb_model = args.embedding_model or cfg["server"]["embedding_model"]

    idx = LegalCodeIndex(Path(args.codes_dir))
    articles = idx.all_articles()
    uids = [a["uid"] for a in articles]
    # Include hierarchy + code + text for richer semantic retrieval
    texts = [
        f"{a['code']} Art. {a['article_num']} | {' > '.join(a.get('hierarchy') or [])}\n{a['text'][:2200]}"
        for a in articles
    ]

    console.print(
        f"[cyan]Building dense embeddings for {len(texts)} articles using {emb_model} at {base_url}...[/cyan]"
    )
    with OMLXClient(base_url=base_url, timeout_seconds=300.0) as client:
        vecs = client.embed_texts(emb_model, texts, batch_size=args.batch_size)
    arr = np.asarray(vecs, dtype=np.float32)
    idx.save_embeddings(uids, arr, emb_model)
    console.print(f"[green]Saved embeddings shape={arr.shape} to {idx.emb_path}[/green]")


def cmd_preflight(args: argparse.Namespace) -> None:
    cfg = load_models_config(Path(args.models_config))
    base_url = _resolve_base_url(args.base_url, cfg["server"]["base_url"])
    models = cfg["models"]
    if args.models:
        wanted = set(args.models)
        models = [m for m in models if m["id"] in wanted or m["short_name"] in wanted]
    else:
        models = [m for m in models if m.get("tier") == "core"]

    table = Table(title=f"oMLX Preflight Probe ({base_url})")
    table.add_column("Model ID")
    table.add_column("Plain")
    table.add_column("JSON Schema")
    table.add_column("Warning")
    table.add_column("Tools")
    table.add_column("Latency (ms)", justify="right")

    reports = []
    with OMLXClient(base_url=base_url, timeout_seconds=180.0) as client:
        for m in models:
            console.print(f"[cyan]Probing {m['id']}...[/cyan]")
            rep = client.probe_model(
                m["id"],
                extra_body=m.get("disable_thinking_body"),
                max_tokens=min(256, int(m.get("max_tokens", 256))),
            )
            reports.append(asdict(rep))
            table.add_row(
                rep.model_id,
                "OK" if rep.plain_ok else "FAIL",
                "OK" if rep.schema_ok else "FAIL",
                rep.schema_warning or "none",
                "OK" if rep.tools_ok else "FAIL",
                f"{rep.plain_latency_ms:.0f}",
            )
            for note in rep.notes:
                console.print(f"  [yellow]note:[/yellow] {note}")

    console.print(table)
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(json.dumps(reports, indent=2, ensure_ascii=False), encoding="utf-8")


def cmd_run(args: argparse.Namespace) -> None:
    run_id = args.run_id or datetime.now().strftime("%Y%m%d-%H%M%S")
    run_dir = Path(args.runs_dir) / run_id
    pred_path = run_benchmark(
        run_dir=run_dir,
        run_id=run_id,
        models_cfg_path=Path(args.models_config),
        taxonomy_path=Path(args.taxonomy),
        dataset_path=Path(args.dataset),
        codes_dir=Path(args.codes_dir),
        selected_models=args.models,
        selected_conditions=args.conditions,
        base_url_override=args.base_url or os.environ.get("OMLX_BASE_URL"),
        limit=args.limit,
        concurrency=args.concurrency,
    )
    summary_path, md_path = write_run_report(run_dir, Path(args.taxonomy))
    console.print(f"[green]Run complete.[/green]\n  Predictions: {pred_path}\n  Summary: {summary_path}\n  Report: {md_path}")


def cmd_report(args: argparse.Namespace) -> None:
    run_dir = Path(args.run_dir)
    summary_path, md_path = write_run_report(run_dir, Path(args.taxonomy))
    console.print(f"[green]Report generated:[/green] {md_path} ({summary_path})")


def main() -> None:
    parser = argparse.ArgumentParser(prog="legal-eval")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_ing = sub.add_parser("ingest", help="Download and index official BCN statutes")
    p_ing.add_argument("--codes-dir", default="data/codes")
    p_ing.add_argument("--profile", choices=BCN_PROFILES, default="full")
    p_ing.add_argument("--gzip", action=argparse.BooleanOptionalAction, default=True)
    p_ing.add_argument("--force", action="store_true")
    p_ing.set_defaults(func=cmd_ingest)

    p_emb = sub.add_parser("build-embeddings", help="Build dense embeddings via oMLX")
    p_emb.add_argument("--codes-dir", default="data/codes")
    p_emb.add_argument("--models-config", default="configs/models.yaml")
    p_emb.add_argument("--base-url", default=None)
    p_emb.add_argument("--embedding-model", default=None)
    p_emb.add_argument("--batch-size", type=int, default=32)
    p_emb.set_defaults(func=cmd_build_embeddings)

    p_pre = sub.add_parser("preflight", help="Run oMLX preflight probes (plain, schema, tools)")
    p_pre.add_argument("--models-config", default="configs/models.yaml")
    p_pre.add_argument("--base-url", default=None)
    p_pre.add_argument("--models", nargs="*", default=None)
    p_pre.add_argument("--out", default="runs/preflight.json")
    p_pre.set_defaults(func=cmd_preflight)

    p_run = sub.add_parser("run", help="Run benchmark evaluation (resumable)")
    p_run.add_argument("--run-id", default=None)
    p_run.add_argument("--runs-dir", default="runs")
    p_run.add_argument("--models-config", default="configs/models.yaml")
    p_run.add_argument("--taxonomy", default="configs/taxonomy.yaml")
    p_run.add_argument("--dataset", default="data/dataset/test.jsonl")
    p_run.add_argument("--codes-dir", default="data/codes")
    p_run.add_argument("--base-url", default=None)
    p_run.add_argument("--models", nargs="*", default=None)
    p_run.add_argument("--conditions", nargs="*", default=None)
    p_run.add_argument("--limit", type=int, default=None)
    p_run.add_argument("--concurrency", type=int, default=1)
    p_run.set_defaults(func=cmd_run)

    p_rep = sub.add_parser("report", help="Recompute metrics and Markdown report for a run")
    p_rep.add_argument("run_dir")
    p_rep.add_argument("--taxonomy", default="configs/taxonomy.yaml")
    p_rep.set_defaults(func=cmd_report)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
