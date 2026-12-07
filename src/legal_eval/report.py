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


def _write_sprint2_sections(
    lines: list[str], groups: list[tuple[str, str, dict[str, Any]]],
) -> None:
    lines += [
        "## 5. Sprint 2 · Petición principal y otrosíes", "",
        "| Modelo | Condición | N | Inválidas | Acc. primaria | Acc. subclase | "
        "N con otrosíes anotados | F1 por escrito | F1 micro | F1 macro | Coincidencia exacta |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for model, cond, m in groups:
        lines.append(
            f"| `{model}` | `{cond}` | {m['n']} | {m['invalid_predictions']} | "
            f"{_pct(m['primary_acc'])} | {_pct(m['subclass_acc'])} | {m.get('otrosies_n', '—')} | "
            f"{_pct(m.get('otrosies_sample_f1'))} | {_pct(m.get('otrosies_micro_f1'))} | "
            f"{_pct(m.get('otrosies_macro_f1'))} | {_pct(m.get('otrosies_exact_match'))} |"
        )

    lines += [
        "", "### Fuero taxonómico y sede efectiva", "",
        "| Modelo | Condición | Estrato | N | Inválidas | Acc. primaria | Acc. subclase | Macro-F1 |",
        "|---|---|---|---:|---:|---:|---:|---:|",
    ]
    for model, cond, m in groups:
        for axis in ("fuero", "sede"):
            for label, row in m[f"per_{axis}"].items():
                lines.append(
                    f"| `{model}` | `{cond}` | {axis} · {label} | {row['n']} | {row['invalid']} | "
                    f"{_pct(row['primary_acc'])} | {_pct(row['subclass_acc'])} | {_pct(row['macro_f1'])} |"
                )

    trap_groups = [(m, c, row["citation_traps"]) for m, c, row in groups if "citation_traps" in row]
    if not trap_groups:
        return
    lines += [
        "", "### Citas de control y trampa", "",
        "| Modelo | Condición | Pares completos | Misma clase primaria | Ambos aciertos primarios | "
        "Acc. control | Acc. trampa | Δ trampa − control |",
        "|---|---|---:|---:|---:|---:|---:|---:|",
    ]
    for model, cond, audit in trap_groups:
        delta = audit["trap_accuracy_delta"]
        delta_pp = f"{delta * 100:+.1f} pp" if delta is not None else "—"
        lines.append(
            f"| `{model}` | `{cond}` | {audit['n_pairs']} | "
            f"{audit['pairs_primary_stable']} | {audit['pairs_both_primary_correct']} | "
            f"{_pct(audit['control_accuracy'])} | {_pct(audit['trap_accuracy'])} | {delta_pp} |"
        )
    lines += [
        "",
        "| Modelo | Condición | Casos | N | Acierto alerta modelo | Categorías exactas modelo | "
        "Resumen determinista exacto | Menciones deterministas exactas |",
        "|---|---|---|---:|---:|---:|---:|---:|",
    ]
    for model, cond, audit in trap_groups:
        for label, row in [
            ("Total", audit), *audit["by_variant"].items(), *audit["by_trap_category"].items(),
        ]:
            lines.append(
                f"| `{model}` | `{cond}` | {label} | {row['n']} | "
                f"{_pct(row['model_flag_accuracy'])} | {_pct(row['model_alerts_exact_match'])} | "
                f"{_pct(row['deterministic_summary_exact_match'])} | "
                f"{_pct(row['deterministic_mentions_exact_match'])} |"
            )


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
    sprint2_groups = [
        (model, cond, m)
        for model, conditions in summary["models"].items()
        for cond, m in conditions.items()
        if "invalid_predictions" in m
    ]
    if sprint2_groups:
        _write_sprint2_sections(lines, sprint2_groups)
        lines.append("")
    return "\n".join(lines)


def write_run_report(run_dir: Path, taxonomy_path: Path) -> tuple[Path, Path]:
    pred_path = run_dir / "predictions.jsonl"
    meta_path = run_dir / "run_meta.json"
    run_meta = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.exists() else None

    labels = (run_meta or {}).get("taxonomy_labels")
    if labels is None:
        taxonomy = load_taxonomy(taxonomy_path)
        labels = [c["id"] for c in taxonomy["classes"]]
    summary = evaluate_run(pred_path, labels)
    summary_path = run_dir / "summary.json"
    summary_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")

    md = generate_markdown_report(summary, run_meta=run_meta)
    md_path = run_dir / "report.md"
    md_path.write_text(md, encoding="utf-8")
    write_dashboard(run_dir, summary, run_meta=run_meta)
    return summary_path, md_path
