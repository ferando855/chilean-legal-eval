"""CLI entrypoint for chilean-legal-eval."""

from __future__ import annotations

import argparse
import json
import os
from dataclasses import asdict
from datetime import datetime
from pathlib import Path
from tempfile import NamedTemporaryFile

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
        citation_audit=args.citation_audit,
    )
    summary_path, md_path = write_run_report(run_dir, Path(args.taxonomy))
    console.print(f"[green]Run complete.[/green]\n  Predictions: {pred_path}\n  Summary: {summary_path}\n  Report: {md_path}")


def cmd_report(args: argparse.Namespace) -> None:
    run_dir = Path(args.run_dir)
    summary_path, md_path = write_run_report(run_dir, Path(args.taxonomy))
    console.print(f"[green]Report generated:[/green] {md_path} ({summary_path})")


def cmd_deadline_list(args: argparse.Namespace) -> None:
    from legal_eval.deadlines import list_deadlines

    rows = list_deadlines(fuero=args.fuero, code=args.code)
    if args.json:
        print(json.dumps(rows, ensure_ascii=False, indent=2))
        return
    table = Table(title="Plazos procesales")
    table.add_column("ID", no_wrap=True, min_width=max((len(row["id"]) for row in rows), default=2))
    table.add_column("Fuero")
    table.add_column("Fundamento")
    table.add_column("Plazo")
    for row in rows:
        table.add_row(row["id"], row["fuero"], row["uid"], row["name"])
    console.print(table)


def cmd_deadline_calc(args: argparse.Namespace) -> None:
    from legal_eval.deadlines import DeadlineContext, calculate_deadline

    context = DeadlineContext(
        ordinary_case_confirmed=not args.unconfirmed,
        outside_jurisdiction=args.outside_jurisdiction,
        multiple_parties=args.multiple_parties,
        procedural_suspension=args.procedural_suspension,
        court_includes_holidays=args.court_includes_holidays,
        administrative_claim=args.administrative_claim,
        prescription_interrupted=args.prescription_interrupted,
        prescription_suspended=args.prescription_suspended,
        special_case=args.special_case,
    )
    try:
        index = LegalCodeIndex(args.codes_dir)
    except (FileNotFoundError, ValueError):
        raise SystemExit("No se pudo verificar el corpus local de plazos.") from None
    result = calculate_deadline(args.deadline_id, args.start, index=index, context=context)
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        deadline = result["end_date"] or "fecha pendiente"
        print(f"{args.deadline_id} | {deadline} | {result['status']}")
        for warning in result["warnings"]:
            print(warning)
    if result["status"] == "invalid_input":
        raise SystemExit(2)


def cmd_analyze_pdf(args: argparse.Namespace) -> None:
    from legal_eval.ocr_pipeline import PDFLimits, analyze_pdf

    if args.out:
        if args.out.resolve() == args.pdf_path.resolve() or (
            args.out.exists() and args.pdf_path.exists() and args.out.samefile(args.pdf_path)
        ):
            raise SystemExit("La salida JSON debe ser distinta del PDF de entrada.")
    try:
        result = analyze_pdf(
            args.pdf_path, codes_dir=args.codes_dir, classify=args.classify, model=args.model,
            force_ocr=args.force_ocr, ocr_model=args.ocr_model, base_url=args.base_url,
            follow_references=args.cross_references,
            limits=PDFLimits(
                max_bytes=args.max_bytes, max_pages=args.max_pages, max_pixels_per_page=args.max_pixels_per_page,
                min_chars_per_page=args.min_chars_per_page, timeout_seconds=args.timeout_seconds,
            ),
        )
    except (FileNotFoundError, ValueError):
        raise SystemExit("Revisa los parámetros de análisis y el corpus local.") from None
    payload = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    if args.out:
        temporary = None
        try:
            with NamedTemporaryFile(
                mode="w", encoding="utf-8", dir=args.out.parent, prefix=".legal-eval-", delete=False,
            ) as stream:
                temporary = Path(stream.name)
                stream.write(payload)
            temporary.replace(args.out)
        except OSError:
            raise SystemExit("No se pudo escribir la salida JSON.") from None
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)
    else:
        print(payload, end="")


def cmd_v3_run(args: argparse.Namespace) -> None:
    from legal_eval.v3_eval import run_v3, summarize_v3

    run_id = args.run_id or datetime.now().strftime("v3_%Y%m%d_%H%M%S")
    run_dir = Path(args.runs_dir) / run_id
    pred_path = run_v3(
        manifest_path=Path(args.manifest), run_dir=run_dir, models_cfg_path=Path(args.models_config),
        codes_dir=Path(args.codes_dir), tracks=args.tracks, conditions=args.conditions, models=args.models,
        limit=args.limit, base_url=args.base_url,
    )
    summary = summarize_v3(pred_path)
    (run_dir / "metrics_v3.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    console.print(f"[green]v3 run written to {run_dir}[/green]")


def cmd_v3_report(args: argparse.Namespace) -> None:
    from legal_eval.v3_eval import summarize_v3

    run_dir = Path(args.run_dir)
    summary = summarize_v3(run_dir / "predictions.jsonl")
    (run_dir / "metrics_v3.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    console.print_json(json.dumps(summary))


def _add_v3_commands(sub: argparse._SubParsersAction) -> None:
    p_v3 = sub.add_parser("v3-run", help="Evaluate v3.0 tracks B-F (track A: `run --taxonomy configs/taxonomy_v3.yaml`)")
    p_v3.add_argument("--manifest", default="data/v3/manifest.json")
    p_v3.add_argument("--run-id", default=None)
    p_v3.add_argument("--runs-dir", default="runs")
    p_v3.add_argument("--models-config", default="configs/models.yaml")
    p_v3.add_argument("--codes-dir", default="data/codes")
    p_v3.add_argument("--base-url", default=None)
    p_v3.add_argument("--models", nargs="*", default=None)
    p_v3.add_argument("--tracks", nargs="*", choices=["B", "C", "D", "E", "F"], default=None)
    p_v3.add_argument("--conditions", nargs="*", choices=["A_closed", "B1_rag"], default=None)
    p_v3.add_argument("--limit", type=int, default=None)
    p_v3.set_defaults(func=cmd_v3_run)

    p_v3r = sub.add_parser("v3-report", help="Recompute v3.0 metrics for a run directory")
    p_v3r.add_argument("run_dir")
    p_v3r.set_defaults(func=cmd_v3_report)


def _add_sprint2_commands(sub: argparse._SubParsersAction) -> None:
    from legal_eval.ocr_pipeline import DEFAULT_OCR_MODEL, LOCAL_BASE_URL, PDFLimits

    p_deadline = sub.add_parser("deadline", help="List or calculate Chilean procedural deadlines")
    deadline_sub = p_deadline.add_subparsers(dest="deadline_cmd", required=True)
    p_list = deadline_sub.add_parser("list", help="List verified deadlines")
    p_list.add_argument("--fuero")
    p_list.add_argument("--code")
    p_list.add_argument("--json", action="store_true")
    p_list.set_defaults(func=cmd_deadline_list)

    p_calc = deadline_sub.add_parser("calc", help="Calculate from an effective trigger date")
    p_calc.add_argument("deadline_id")
    p_calc.add_argument("--start", required=True, help="Effective trigger date in YYYY-MM-DD")
    p_calc.add_argument("--codes-dir", type=Path, default=Path("data/codes"))
    p_calc.add_argument("--json", action="store_true")
    for option in (
        "unconfirmed", "outside-jurisdiction", "multiple-parties", "procedural-suspension",
        "court-includes-holidays", "administrative-claim", "prescription-interrupted",
        "prescription-suspended", "special-case",
    ):
        p_calc.add_argument(f"--{option}", action="store_true")
    p_calc.set_defaults(func=cmd_deadline_calc)

    limits = PDFLimits()
    p_pdf = sub.add_parser("analyze-pdf", help="Extract text and audit citations from a local PDF")
    p_pdf.add_argument("pdf_path", type=Path)
    p_pdf.add_argument("--codes-dir", type=Path, default=Path("data/codes"))
    p_pdf.add_argument("--force-ocr", action="store_true")
    p_pdf.add_argument("--ocr-model", default=DEFAULT_OCR_MODEL)
    p_pdf.add_argument("--base-url", default=LOCAL_BASE_URL)
    p_pdf.add_argument("--classify", action="store_true")
    p_pdf.add_argument("--model")
    p_pdf.add_argument("--out", type=Path)
    p_pdf.add_argument("--cross-references", action=argparse.BooleanOptionalAction, default=True)
    p_pdf.add_argument("--max-bytes", type=int, default=limits.max_bytes)
    p_pdf.add_argument("--max-pages", type=int, default=limits.max_pages)
    p_pdf.add_argument("--max-pixels-per-page", type=int, default=limits.max_pixels_per_page)
    p_pdf.add_argument("--min-chars-per-page", type=int, default=limits.min_chars_per_page)
    p_pdf.add_argument("--timeout-seconds", type=float, default=limits.timeout_seconds)
    p_pdf.set_defaults(func=cmd_analyze_pdf)


def main() -> None:
    parser = argparse.ArgumentParser(prog="legal-eval")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_ing = sub.add_parser("ingest", help="Download and index official BCN statutes")
    p_ing.add_argument("--codes-dir", default="data/codes")
    p_ing.add_argument("--profile", choices=BCN_PROFILES, default="full")
    p_ing.add_argument("--gzip", action=argparse.BooleanOptionalAction, default=True)
    p_ing.add_argument("--force", action="store_true")
    p_ing.set_defaults(func=cmd_ingest)

    p_emb = sub.add_parser("build-embeddings", aliases=["index"], help="Build dense embeddings via oMLX")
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
    p_run.add_argument("--citation-audit", action=argparse.BooleanOptionalAction, default=True)
    p_run.set_defaults(func=cmd_run)

    p_rep = sub.add_parser("report", help="Recompute metrics and Markdown report for a run")
    p_rep.add_argument("run_dir")
    p_rep.add_argument("--taxonomy", default="configs/taxonomy.yaml")
    p_rep.set_defaults(func=cmd_report)

    _add_sprint2_commands(sub)
    _add_v3_commands(sub)
    args = parser.parse_args()
    if args.cmd == "analyze-pdf" and args.classify and not args.model:
        parser.error("analyze-pdf --classify requires --model")
    args.func(args)


if __name__ == "__main__":
    main()
