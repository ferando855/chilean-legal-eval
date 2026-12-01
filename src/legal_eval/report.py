"""Generate Markdown and JSON evaluation reports from benchmark runs."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from legal_eval.metrics import evaluate_run
from legal_eval.prompts import load_taxonomy
from legal_eval.visualize import write_dashboard


def _pct(val: float | None) -> str:
    if val is None:
        return "—"
    return f"{val * 100:.1f}%"


def generate_markdown_report(summary: dict[str, Any], run_meta: dict[str, Any] | None = None) -> str:
    lines: list[str] = []
    lines.append("# Benchmark: Clasificación de Escritos Judiciales Chilenos (oMLX Local)")
    lines.append("")
    if run_meta:
        lines.append(
            f"- **Run ID:** `{run_meta.get('run_id')}` · **Dataset:** `{run_meta.get('dataset_path')}` "
            f"(N={run_meta.get('dataset_size')}) · **Dense index:** `{run_meta.get('embedding_model')}`"
        )
        lines.append("")

    lines.append("## 1. Resultados principales por modelo y condición")
    lines.append("")
    lines.append(
        "| Modelo | Condición | Macro-F1 (IC95%) | Acc Global | Acc Subclase | "
        "Acc Estándar | Acc Frontera | Schema OK | Latencia p50 / p95 (ms) | tok/s | Recall@k / Tools |"
    )
    lines.append("|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|")

    cond_order = ["A_closed", "B1_rag", "B2_tools", "B_oracle"]
    for model_id, conds in summary["models"].items():
        for cond in cond_order:
            if cond not in conds:
                continue
            m = conds[cond]
            ci = m.get("macro_f1_ci95") or [0.0, 0.0]
            f1_str = f"**{m['macro_f1']*100:.1f}%** ({ci[0]*100:.1f}–{ci[1]*100:.1f})"
            std_acc = (m.get("tiers") or {}).get("standard", {}).get("accuracy")
            bdr_acc = (m.get("tiers") or {}).get("borderline", {}).get("accuracy")
            lat_str = f"{m['latency_p50_ms']:.0f} / {m['latency_p95_ms']:.0f}" if m.get("latency_p50_ms") is not None else "—"
            toks = f"{m['decode_tok_s_median']:.1f}" if m.get("decode_tok_s_median") is not None else "—"
            aux = "—"
            if cond in {"B1_rag", "B_oracle"}:
                aux = f"R={_pct(m.get('avg_retrieval_recall'))}"
            elif cond == "B2_tools":
                aux = f"{m.get('avg_tool_calls', 0):.2f} calls (R={_pct(m.get('avg_retrieval_recall'))})"

            lines.append(
                f"| `{model_id}` | `{cond}` | {f1_str} | {_pct(m['accuracy'])} | "
                f"{_pct(m['sublabel_accuracy'])} | {_pct(std_acc)} | {_pct(bdr_acc)} | "
                f"{_pct(m['valid_schema_rate'])} | {lat_str} | {toks} | {aux} |"
            )

    lines.append("")
    lines.append("## 2. Impacto pareado A (Closed-book) → B (Code-augmented) y test de McNemar")
    lines.append("")
    lines.append(
        "| Modelo | Comparación | Helped / Hurt (N1) | Δ Acc N1 | p (N1) | "
        "Helped / Hurt (Subclase) | Δ Subclase | p (Subclase) | Neto Estándar / Frontera |"
    )
    lines.append("|---|---|---:|---:|---:|---:|---:|---:|---:|")

    for model_id, comps in summary.get("paired_comparisons", {}).items():
        for comp_name, c in comps.items():
            std_t = (c.get("by_tier") or {}).get("standard", {})
            bdr_t = (c.get("by_tier") or {}).get("borderline", {})
            sub_c = c.get("sublabel") or {}
            sig1 = " *" if c["mcnemar_p_value"] < 0.05 else ""
            sub_p = sub_c.get("mcnemar_p_value", 1.0)
            sig2 = " **" if sub_p < 0.01 else (" *" if sub_p < 0.05 else "")
            lines.append(
                f"| `{model_id}` | `{comp_name}` | +{c['helped']} / -{c['hurt']} ({c['net_gain']:+d}) | "
                f"{c['delta_accuracy']*100:+.1f} pp | {c['mcnemar_p_value']:.4f}{sig1} | "
                f"+{sub_c.get('helped', 0)} / -{sub_c.get('hurt', 0)} ({sub_c.get('net_gain', 0):+d}) | "
                f"{sub_c.get('delta_accuracy', 0.0)*100:+.1f} pp | {sub_p:.4f}{sig2} | "
                f"{std_t.get('net_gain', 0):+d} / {bdr_t.get('net_gain', 0):+d} |"
            )

    lines.append("")
    lines.append("## 3. Análisis cualitativo de transiciones (dónde leer los códigos ayuda vs. confunde)")
    lines.append("")
    for model_id, comps in summary.get("paired_comparisons", {}).items():
        lines.append(f"### `{model_id}`")
        for comp_name, c in comps.items():
            if not c["helped_examples"] and not c["hurt_examples"]:
                continue
            lines.append(f"- **`{comp_name}`** (+{c['helped']} / -{c['hurt']}):")
            if c["helped_examples"]:
                ex_str = "; ".join(
                    f"`{e['id']}` [{e['tier']}]: A=`{e['a_pred']}` → B=`{e['b_pred']}` (gold `{e['gold']}`, norm={e['retrieved'][:3]})"
                    for e in c["helped_examples"][:4]
                )
                lines.append(f"  - *Helped:* {ex_str}")
            if c["hurt_examples"]:
                ex_str = "; ".join(
                    f"`{e['id']}` [{e['tier']}]: A=`{e['a_pred']}` → B=`{e['b_pred']}` (gold `{e['gold']}`, norm={e['retrieved'][:3]})"
                    for e in c["hurt_examples"][:4]
                )
                lines.append(f"  - *Hurt:* {ex_str}")
        lines.append("")

    lines.append("## 4. Top confusiones y tasa de alucinación de citas")
    lines.append("")
    for model_id, conds in summary["models"].items():
        for cond in cond_order:
            if cond not in conds:
                continue
            m = conds[cond]
            confs = ", ".join(
                f"`{x['gold']}`→`{x['pred']}` ({x['count']})"
                for x in (m.get("top_confusions") or [])[:4]
            ) or "ninguna"
            lines.append(
                f"- `{model_id}` · `{cond}`: citas alucinadas={_pct(m.get('citation_hallucination_rate'))} "
                f"(de {m.get('total_cited', 0)} citas) · confusiones: {confs}"
            )
    lines.append("")
    return "\n".join(lines)


def write_run_report(run_dir: Path, taxonomy_path: Path) -> tuple[Path, Path]:
    taxonomy = load_taxonomy(taxonomy_path)
    labels = [c["id"] for c in taxonomy["classes"]]
    pred_path = run_dir / "predictions.jsonl"
    meta_path = run_dir / "run_meta.json"
    run_meta = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.exists() else None

    summary = evaluate_run(pred_path, labels)
    summary_path = run_dir / "summary.json"
    summary_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")

    md = generate_markdown_report(summary, run_meta=run_meta)
    md_path = run_dir / "report.md"
    md_path.write_text(md, encoding="utf-8")
    write_dashboard(run_dir, summary, run_meta=run_meta)
    return summary_path, md_path
