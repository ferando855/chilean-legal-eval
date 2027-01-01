"""Resumable benchmark runner for Condition A, B1 (RAG), B2 (Tools), and B-Oracle."""

from __future__ import annotations

import hashlib
import json
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

import numpy as np
import yaml
from rich.console import Console
from rich.progress import (
    BarColumn,
    Progress,
    SpinnerColumn,
    TextColumn,
    TimeElapsedColumn,
)

from legal_eval.catalog import STATUTES
from legal_eval.errata import apply_corpus_drift, load_errata
from legal_eval.index import (
    LegalCodeIndex,
    RetrievedArticle,
    format_articles_block,
    normalize_code_name,
)
from legal_eval.omlx_client import OMLXClient
from legal_eval.paths import report_path
from legal_eval.prompts import (
    SPRINT2_FIELDS,
    MultiPetitionPrediction,
    build_response_format,
    build_system_prompt,
    build_user_prompt,
    load_taxonomy,
    parse_classification_json,
)
from legal_eval.tools import EXTENDED_TOOLS_SPEC, LEGAL_TOOLS_SPEC, LegalToolExecutor

console = Console()

VALID_CONDITIONS = ("A_closed", "B1_rag", "B1_graph_rag", "B2_tools", "B_oracle")


@dataclass(slots=True)
class PredictionRecord:
    run_id: str
    model_id: str
    model_short: str
    condition: str
    example_id: str
    tier: str
    gold_label: str
    gold_sublabel: str
    gold_articles: list[str]
    confusion_pair: str | None
    pred_label: str | None
    pred_sublabel: str | None
    cited_articles: list[str]
    confidence: float | None
    rationale: str | None
    is_valid_json: bool
    is_valid_schema: bool
    parse_error: str | None
    schema_warning: str | None
    finish_reason: str | None
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    latency_ms: float
    decode_tok_s: float | None
    retrieved_uids: list[str]
    tool_calls_count: int
    tool_rounds: int
    tool_trace: list[dict[str, Any]]
    hallucinated_citations: list[str]
    raw_content_preview: str
    api_error: str | None = None
    pred_otrosies: list[str] | None = None
    citation_alerts: list[str] | None = None
    has_problematic_citations: bool | None = None

    def to_dict(self, *, multi_petition: bool) -> dict[str, Any]:
        record = asdict(self)
        if not multi_petition:
            for key in ("pred_otrosies", "citation_alerts", "has_problematic_citations"):
                record.pop(key)
        return record


def load_dataset(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                rows.append(json.loads(line))
    return rows


def load_models_config(path: Path) -> dict[str, Any]:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def _normalize_cited_uid(raw: str) -> str:
    """Normalize 'CODE:NUM' answers for every catalogued statute ('c_trab:446' -> 'C_TRAB:446')."""
    code, sep, number = raw.strip().partition(":")
    if not sep:
        return raw.strip()
    key = code.strip().upper().replace(" ", "_").replace(".", "")
    canonical = key if key in STATUTES else normalize_code_name(code.strip())
    if canonical is None:
        return raw.strip()
    number = " ".join(number.lower().replace("°", "").replace("º", "").replace(".", "").split())
    return f"{canonical}:{number}"


def _find_hallucinated_citations(cited: list[str], index: LegalCodeIndex) -> list[str]:
    bad: list[str] = []
    for c in cited:
        norm = _normalize_cited_uid(c)
        if ":" in norm:
            code, num = norm.split(":", 1)
            if index.get_article(code, num) is None:
                bad.append(c)
        else:
            bad.append(c)
    return bad


def _load_completed_keys(pred_path: Path) -> set[tuple[str, str, str]]:
    done: set[tuple[str, str, str]] = set()
    if not pred_path.exists():
        return done
    with pred_path.open("r", encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            try:
                rec = json.loads(line)
                if rec.get("api_error"):
                    continue
                done.add((rec["model_id"], rec["condition"], rec["example_id"]))
            except Exception:
                continue
    return done


def run_benchmark(
    *,
    run_dir: Path,
    run_id: str,
    models_cfg_path: Path,
    taxonomy_path: Path = Path("configs/taxonomy.yaml"),
    dataset_path: Path,
    codes_dir: Path,
    selected_models: list[str] | None = None,
    selected_conditions: list[str] | None = None,
    base_url_override: str | None = None,
    limit: int | None = None,
    concurrency: int = 1,
    citation_audit: bool = True,
) -> Path:
    run_dir.mkdir(parents=True, exist_ok=True)
    pred_path = run_dir / "predictions.jsonl"

    models_cfg = load_models_config(models_cfg_path)
    taxonomy = load_taxonomy(taxonomy_path)
    dataset = load_dataset(dataset_path)
    sprint2_dataset = any(any(key in row for key in SPRINT2_FIELDS) for row in dataset)
    multi_petition = "otrosies_vocabulary" in taxonomy
    if sprint2_dataset and not multi_petition:
        raise ValueError("Sprint 2 datasets require --taxonomy configs/taxonomy_v2.yaml.")

    index = LegalCodeIndex(codes_dir)
    errata = load_errata(dataset_path.parent / "errata.yaml")
    dataset = apply_corpus_drift(dataset, errata, dataset_path.stem, index._corpus_sha256)
    s2_meta: dict[str, Any] = {}
    if multi_petition:
        taxonomy_classes = {row["id"]: row for row in taxonomy["classes"]}
        for row in dataset:
            cls = taxonomy_classes.get(row["gold_label"])
            if cls is None or row["gold_sublabel"] not in cls["subclasses"]:
                raise ValueError(f"Dataset label outside the selected taxonomy: {row['id']}")
        s2_meta = {
            "taxonomy_version": taxonomy["version"],
            "taxonomy_labels": list(taxonomy_classes),
            "taxonomy_sha256": hashlib.sha256(taxonomy_path.read_bytes()).hexdigest(),
            "dataset_sha256": hashlib.sha256(dataset_path.read_bytes()).hexdigest(),
            "corpus_sha256": index._corpus_sha256,
            "deterministic_citation_audit": citation_audit,
        }
    meta_path = run_dir / "run_meta.json"
    if pred_path.is_file() and pred_path.stat().st_size:
        previous_meta = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.is_file() else {}
        if (s2_meta or "taxonomy_sha256" in previous_meta) and (
            not s2_meta or any(previous_meta.get(key) != value for key, value in s2_meta.items())
        ):
            raise ValueError("Sprint 2 run configuration changed. Use a new run ID.")

    if limit:
        dataset = dataset[:limit]

    response_format = build_response_format(taxonomy)
    audits: dict[str, Any] = {}
    if citation_audit:
        fields = ("start", "end", "article_num", "uid", "subpart", "category")
        for ex in dataset:
            if any(key in ex for key in SPRINT2_FIELDS):
                audit = index.check_citations(ex["text"])
                audits[ex["id"]] = {
                    "summary": audit["summary"],
                    "citations": [{key: cite[key] for key in fields} for cite in audit["citations"]],
                }

    server_cfg = models_cfg["server"]
    defaults = models_cfg["defaults"]
    base_url = base_url_override or server_cfg["base_url"]
    emb_model = server_cfg.get("embedding_model")

    conditions = list(selected_conditions or VALID_CONDITIONS)
    for cond in conditions:
        if cond not in VALID_CONDITIONS:
            raise ValueError(f"Unknown condition '{cond}'. Valid: {VALID_CONDITIONS}")

    models_list = models_cfg["models"]
    if selected_models:
        wanted = set(selected_models)
        models_list = [
            m for m in models_list if m["id"] in wanted or m["short_name"] in wanted
        ]
    else:
        models_list = [m for m in models_list if m.get("tier") == "core"]

    completed = _load_completed_keys(pred_path)

    with OMLXClient(
        base_url=base_url,
        timeout_seconds=float(server_cfg.get("timeout_seconds", 180)),
    ) as client:
        # Precompute query embeddings for B1_rag (cached in run_dir so re-runs are instant)
        query_embeddings: dict[str, np.ndarray] = {}
        if {"B1_rag", "B1_graph_rag", "B2_tools"} & set(conditions) and index.has_dense_index and emb_model:
            q_cache = run_dir / "query_embeddings.npz"
            if q_cache.exists():
                loaded = np.load(q_cache, allow_pickle=False)
                for ex_id, vec in zip(loaded["ids"].tolist(), loaded["embeddings"]):
                    query_embeddings[str(ex_id)] = vec
            missing_exs = [ex for ex in dataset if ex["id"] not in query_embeddings]
            if missing_exs:
                console.print(
                    f"[cyan]Computing embeddings for {len(missing_exs)} filings via {emb_model}...[/cyan]"
                )
                vecs = client.embed_texts(
                    emb_model, [ex["text"] for ex in missing_exs], batch_size=16
                )
                for ex, vec in zip(missing_exs, vecs):
                    query_embeddings[ex["id"]] = np.asarray(vec, dtype=np.float32)
                np.savez_compressed(
                    q_cache,
                    ids=np.array(list(query_embeddings.keys())),
                    embeddings=np.stack(list(query_embeddings.values())),
                )

        # Precompute B1 retrieved articles once per dataset item (deterministic across all models!)
        b1_retrieved_cache: dict[tuple[str, str], list[RetrievedArticle]] = {}
        for ex in dataset:
            if "B1_rag" in conditions:
                b1_retrieved_cache["B1_rag", ex["id"]] = index.retrieve_hybrid(
                    ex["text"],
                    query_embedding=query_embeddings.get(ex["id"]),
                    top_k=int(defaults.get("rag_top_k", 5)),
                    include_explicit_citations=True,
                )
            if "B1_graph_rag" in conditions:
                b1_retrieved_cache["B1_graph_rag", ex["id"]] = index.retrieve_graph_rag(
                    ex["text"],
                    query_embedding=query_embeddings.get(ex["id"]),
                    top_k=int(defaults.get("rag_top_k", 5)),
                    hop_budget=int(defaults.get("graph_hop_budget", 3)),
                )

        def embed_single(q: str) -> list[float]:
            assert emb_model is not None
            return client.embed_texts(emb_model, [q], batch_size=1)[0]

        tool_executor = LegalToolExecutor(
            index=index,
            embed_fn=embed_single if (index.has_dense_index and emb_model) else None,
            max_result_chars=int(defaults.get("tool_result_max_chars", 2800)),
        )

        # Save run metadata
        meta = {
            "run_id": run_id,
            "base_url": base_url,
            "dataset_path": report_path(dataset_path),
            "dataset_size": len(dataset),
            "conditions": conditions,
            "models": [m["id"] for m in models_list],
            "has_dense_index": index.has_dense_index,
            "embedding_model": index.embedding_model_name,
            "concurrency": concurrency,
            "defaults": defaults,
            **s2_meta,
        }
        meta_path.write_text(
            json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8"
        )

        # Evaluate one model at a time (sequentially) to avoid memory contention & load-time skew
        for m_cfg in models_list:
            model_id = m_cfg["id"]
            model_short = m_cfg["short_name"]
            extra_body = m_cfg.get("disable_thinking_body") or {}
            max_tokens = int(m_cfg.get("max_tokens") or defaults.get("max_tokens", 512))

            pending_for_model = [
                (cond, ex)
                for cond in conditions
                for ex in dataset
                if (model_id, cond, ex["id"]) not in completed
            ]
            if not pending_for_model:
                console.print(f"[green]Skipping {model_short}: all items already completed.[/green]")
                continue

            # Warm-up request so model load time is excluded from benchmark latencies
            console.print(f"\n[bold blue]=== Warming up {model_id} ({len(pending_for_model)} evals pending) ===[/bold blue]")
            for _ in range(int(server_cfg.get("warmup_requests", 1))):
                w = client.chat_completion(
                    model=model_id,
                    messages=[{"role": "user", "content": "Responde OK."}],
                    max_tokens=32,
                    temperature=0.0,
                    extra_body=extra_body,
                )
                console.print(
                    f"  warm-up status={w.raw_status} latency={w.latency_ms:.0f}ms finish={w.finish_reason}"
                )

            with Progress(
                SpinnerColumn(),
                TextColumn("[progress.description]{task.description}"),
                BarColumn(),
                TextColumn("{task.completed}/{task.total}"),
                TimeElapsedColumn(),
                console=console,
            ) as progress:
                for cond in conditions:
                    cond_items = [
                        ex for ex in dataset if (model_id, cond, ex["id"]) not in completed
                    ]
                    if not cond_items:
                        continue
                    task = progress.add_task(f"{model_short} · {cond}", total=len(cond_items))
                    sys_prompt = build_system_prompt(taxonomy, cond)
                    write_lock = threading.Lock()

                    def _run_one(ex: dict[str, Any]) -> dict[str, Any]:
                        record = _evaluate_single(
                            client=client,
                            index=index,
                            tool_executor=tool_executor,
                            taxonomy=taxonomy,
                            response_format=response_format,
                            run_id=run_id,
                            model_id=model_id,
                            model_short=model_short,
                            condition=cond,
                            system_prompt=sys_prompt,
                            example=ex,
                            b1_retrieved=b1_retrieved_cache.get((cond, ex["id"])),
                            extra_body=extra_body,
                            max_tokens=max_tokens,
                            temperature=float(defaults.get("temperature", 0.0)),
                            seed=int(defaults.get("seed", 42)),
                            rag_max_chars=int(defaults.get("rag_max_chars", 7000)),
                            tool_max_rounds=int(defaults.get("tool_max_rounds", 3)),
                        )
                        result = record.to_dict(multi_petition=multi_petition)
                        if multi_petition:
                            result["taxonomy_version"] = taxonomy["version"]
                        if any(key in ex for key in SPRINT2_FIELDS):
                            result.update({key: ex[key] for key in (
                                *SPRINT2_FIELDS, "split", "sede", "procedimiento", "pair_id",
                                "variant", "target_mention", "expected_citations",
                            ) if key in ex})
                            if ex["id"] in audits:
                                result["citation_audit"] = audits[ex["id"]]
                        return result

                    if concurrency <= 1:
                        for ex in cond_items:
                            rec = _run_one(ex)
                            with pred_path.open("a", encoding="utf-8") as f:
                                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                            completed.add((model_id, cond, ex["id"]))
                            progress.advance(task)
                    else:
                        with ThreadPoolExecutor(max_workers=concurrency) as pool:
                            futs = {pool.submit(_run_one, ex): ex for ex in cond_items}
                            for fut in as_completed(futs):
                                ex = futs[fut]
                                rec = fut.result()
                                with write_lock:
                                    with pred_path.open("a", encoding="utf-8") as f:
                                        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                                    completed.add((model_id, cond, ex["id"]))
                                    progress.advance(task)

    return pred_path


def _evaluate_single(
    *,
    client: OMLXClient,
    index: LegalCodeIndex,
    tool_executor: LegalToolExecutor,
    taxonomy: dict[str, Any],
    response_format: dict[str, Any],
    run_id: str,
    model_id: str,
    model_short: str,
    condition: str,
    system_prompt: str,
    example: dict[str, Any],
    b1_retrieved: list[RetrievedArticle] | None,
    extra_body: dict[str, Any],
    max_tokens: int,
    temperature: float,
    seed: int,
    rag_max_chars: int,
    tool_max_rounds: int,
) -> PredictionRecord:
    retrieved_uids: list[str] = []
    tool_trace: list[dict[str, Any]] = []
    tool_calls_count = 0
    tool_rounds = 0

    total_pt = 0
    total_ct = 0
    total_latency_ms = 0.0
    warning_header: str | None = None
    finish_reason: str | None = None
    api_error: str | None = None
    final_content = ""

    if condition == "A_closed":
        messages: list[dict[str, Any]] = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": build_user_prompt(example["text"])},
        ]
        res = client.chat_completion(
            model=model_id,
            messages=messages,
            max_tokens=max_tokens,
            temperature=temperature,
            seed=seed,
            response_format=response_format,
            extra_body=extra_body,
        )
        total_pt += res.prompt_tokens
        total_ct += res.completion_tokens
        total_latency_ms += res.latency_ms
        warning_header = res.warning_header
        finish_reason = res.finish_reason
        api_error = res.error
        final_content = res.content

    elif condition in {"B1_rag", "B1_graph_rag", "B_oracle"}:
        if condition != "B_oracle":
            arts = b1_retrieved or []
        else:
            arts = []
            for uid in example.get("gold_articles") or []:
                art = index.get_by_uid(uid, source="oracle")
                if art is not None:
                    arts.append(art)
        retrieved_uids = [a.uid for a in arts]
        block = format_articles_block(arts, max_chars=rag_max_chars)
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": build_user_prompt(example["text"], retrieved_block=block)},
        ]
        res = client.chat_completion(
            model=model_id,
            messages=messages,
            max_tokens=max_tokens,
            temperature=temperature,
            seed=seed,
            response_format=response_format,
            extra_body=extra_body,
        )
        total_pt += res.prompt_tokens
        total_ct += res.completion_tokens
        total_latency_ms += res.latency_ms
        warning_header = res.warning_header
        finish_reason = res.finish_reason
        api_error = res.error
        final_content = res.content

    elif condition == "B2_tools":
        messages = [
            {"role": "system", "content": system_prompt},
            {
                "role": "user", "content": build_user_prompt(
                    example["text"], tools_enabled=True, multi_petition="otrosies_vocabulary" in taxonomy,
                ),
            },
        ]
        seen_uids: set[str] = set()
        t_start = time.perf_counter()
        for round_idx in range(tool_max_rounds):
            res = client.chat_completion(
                model=model_id,
                messages=messages,
                max_tokens=max_tokens,
                temperature=temperature,
                seed=seed,
                tools=EXTENDED_TOOLS_SPEC if "otrosies_vocabulary" in taxonomy else LEGAL_TOOLS_SPEC,
                tool_choice="auto",
                extra_body=extra_body,
            )
            total_pt += res.prompt_tokens
            total_ct += res.completion_tokens
            warning_header = res.warning_header or warning_header
            finish_reason = res.finish_reason
            api_error = res.error
            if res.error:
                final_content = res.content
                break

            if not res.tool_calls:
                final_content = res.content
                break

            tool_rounds += 1
            # Echo assistant tool calls with arguments preserved as JSON strings
            echo_calls = []
            for idx_tc, tc in enumerate(res.tool_calls[:4]):  # cap parallel calls per turn at 4
                fn = tc.get("function") or {}
                raw_args = fn.get("arguments", "{}")
                args_str = raw_args if isinstance(raw_args, str) else json.dumps(raw_args, ensure_ascii=False)
                tc_id = tc.get("id") or f"call_{round_idx}_{idx_tc}"
                echo_calls.append(
                    {
                        "id": tc_id,
                        "type": "function",
                        "function": {"name": fn.get("name", ""), "arguments": args_str},
                    }
                )
            messages.append({"role": "assistant", "content": res.content or "", "tool_calls": echo_calls})

            for tc in echo_calls:
                fn_name = tc["function"]["name"]
                fn_args = tc["function"]["arguments"]
                tool_calls_count += 1
                result_txt, uids = tool_executor.execute(fn_name, fn_args)
                for u in uids:
                    if u not in seen_uids:
                        seen_uids.add(u)
                        retrieved_uids.append(u)
                tool_trace.append(
                    {
                        "round": round_idx + 1,
                        "name": fn_name,
                        "arguments": fn_args[:300],
                        "uids": uids,
                    }
                )
                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tc["id"],
                        "content": result_txt,
                    }
                )

        # If loop ended without valid JSON final answer (either hit max rounds or model responded text after tools),
        # do one bounded structured-output finalization turn.
        pred_check, _, valid_schema_check, _ = parse_classification_json(final_content, taxonomy)
        if not valid_schema_check and not api_error:
            messages.append(
                {
                    "role": "user",
                    "content": (
                        "Con base en el escrito y la normativa consultada, entrega ahora ÚNICAMENTE "
                        "el objeto JSON estricto de clasificación."
                    ),
                }
            )
            res_final = client.chat_completion(
                model=model_id,
                messages=messages,
                max_tokens=max_tokens,
                temperature=temperature,
                seed=seed,
                response_format=response_format,
                extra_body=extra_body,
            )
            total_pt += res_final.prompt_tokens
            total_ct += res_final.completion_tokens
            warning_header = res_final.warning_header or warning_header
            finish_reason = res_final.finish_reason
            api_error = res_final.error
            final_content = res_final.content

        total_latency_ms = (time.perf_counter() - t_start) * 1000.0

    pred, is_valid_json, is_valid_schema, parse_error = parse_classification_json(
        final_content, taxonomy
    )
    if "otrosies_vocabulary" in taxonomy and api_error:
        is_valid_schema = False
    cited = pred.cited_articles if pred else []
    hallucinated = _find_hallucinated_citations(cited, index)
    decode_tok_s = (
        round(total_ct / (total_latency_ms / 1000.0), 2)
        if total_ct > 0 and total_latency_ms > 0
        else None
    )

    return PredictionRecord(
        run_id=run_id,
        model_id=model_id,
        model_short=model_short,
        condition=condition,
        example_id=example["id"],
        tier=example.get("tier", "unknown"),
        gold_label=example["gold_label"],
        gold_sublabel=example["gold_sublabel"],
        gold_articles=list(example.get("gold_articles") or []),
        confusion_pair=example.get("confusion_pair"),
        pred_label=pred.label if pred else None,
        pred_sublabel=pred.sublabel if pred else None,
        cited_articles=cited,
        confidence=pred.confidence if pred else None,
        rationale=pred.rationale if pred else None,
        is_valid_json=is_valid_json,
        is_valid_schema=is_valid_schema,
        parse_error=parse_error,
        schema_warning=warning_header,
        finish_reason=finish_reason,
        prompt_tokens=total_pt,
        completion_tokens=total_ct,
        total_tokens=total_pt + total_ct,
        latency_ms=round(total_latency_ms, 1),
        decode_tok_s=decode_tok_s,
        retrieved_uids=retrieved_uids,
        tool_calls_count=tool_calls_count,
        tool_rounds=tool_rounds,
        tool_trace=tool_trace,
        hallucinated_citations=hallucinated,
        raw_content_preview=(final_content or "")[:240],
        api_error=api_error,
        pred_otrosies=pred.otrosies if isinstance(pred, MultiPetitionPrediction) else None,
        citation_alerts=pred.citation_alerts if isinstance(pred, MultiPetitionPrediction) else None,
        has_problematic_citations=pred.has_problematic_citations if isinstance(pred, MultiPetitionPrediction) else None,
    )
