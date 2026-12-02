"""Statistical metrics, bootstrap CIs, exact paired McNemar tests, and A->B error analysis."""

from __future__ import annotations

import json
import math
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import numpy as np
from scipy.stats import binomtest
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score


def load_predictions(pred_path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with pred_path.open("r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                rows.append(json.loads(line))
    # Deduplicate by (model_id, condition, example_id) keeping latest
    latest: dict[tuple[str, str, str], dict[str, Any]] = {}
    for r in rows:
        latest[(r["model_id"], r["condition"], r["example_id"])] = r
    return list(latest.values())


def bootstrap_macro_f1_ci(
    y_true: list[str],
    y_pred: list[str],
    labels: list[str],
    n_boot: int = 2000,
    seed: int = 42,
) -> tuple[float, float, float]:
    """Stratified per-class bootstrap 95% CI for Macro-F1 so balanced splits never drop classes."""
    point = float(f1_score(y_true, y_pred, labels=labels, average="macro", zero_division=0))
    n = len(y_true)
    if n == 0:
        return 0.0, 0.0, 0.0
    rng = np.random.default_rng(seed)
    yt = np.array(y_true)
    yp = np.array(y_pred)
    class_indices = [np.where(yt == lbl)[0] for lbl in labels]
    class_indices = [arr for arr in class_indices if len(arr) > 0]
    scores = np.empty(n_boot, dtype=np.float64)
    for i in range(n_boot):
        idx = np.concatenate([rng.choice(arr, size=len(arr), replace=True) for arr in class_indices])
        scores[i] = f1_score(yt[idx], yp[idx], labels=labels, average="macro", zero_division=0)
    lo, hi = np.percentile(scores, [2.5, 97.5])
    return round(point, 4), round(float(lo), 4), round(float(hi), 4)


def holm_bonferroni(p_values: dict[str, float]) -> dict[str, float]:
    """Compute Holm-Bonferroni step-down adjusted p-values for a family of tests."""
    m = len(p_values)
    if m == 0:
        return {}
    ordered = sorted(p_values.items(), key=lambda kv: kv[1])
    adjusted: dict[str, float] = {}
    running_max = 0.0
    for rank, (key, p) in enumerate(ordered):
        adj = min(1.0, (m - rank) * p)
        running_max = max(running_max, adj)
        adjusted[key] = round(running_max, 5)
    return adjusted


def exact_mcnemar(
    base_records: dict[str, dict[str, Any]],
    aug_records: dict[str, dict[str, Any]],
    *,
    include_sublabel: bool = False,
) -> dict[str, Any]:
    """Paired McNemar test comparing baseline A vs augmented condition B on shared example IDs."""
    shared = sorted(set(base_records.keys()) & set(aug_records.keys()))
    both_right = 0
    both_wrong = 0
    helped = 0  # A wrong, B right
    hurt = 0  # A right, B wrong
    helped_ids: list[str] = []
    hurt_ids: list[str] = []
    both_wrong_ids: list[str] = []

    for ex_id in shared:
        a = base_records[ex_id]
        b = aug_records[ex_id]
        gold_l = a.get("gold_label")
        gold_s = a.get("gold_sublabel")
        if not gold_l or gold_l != b.get("gold_label") or gold_s != b.get("gold_sublabel"):
            raise ValueError(f"Missing or divergent gold labels for example_id={ex_id}")
        if include_sublabel:
            a_ok = (a.get("pred_label") == gold_l) and (a.get("pred_sublabel") == gold_s)
            b_ok = (b.get("pred_label") == gold_l) and (b.get("pred_sublabel") == gold_s)
        else:
            a_ok = a.get("pred_label") == gold_l
            b_ok = b.get("pred_label") == gold_l
        if a_ok and b_ok:
            both_right += 1
        elif (not a_ok) and b_ok:
            helped += 1
            helped_ids.append(ex_id)
        elif a_ok and (not b_ok):
            hurt += 1
            hurt_ids.append(ex_id)
        else:
            both_wrong += 1
            both_wrong_ids.append(ex_id)

    discordant = helped + hurt
    if discordant > 0:
        p_val = float(binomtest(helped, discordant, 0.5, alternative="two-sided").pvalue)
    else:
        p_val = 1.0

    n = len(shared)
    delta_acc = ((helped - hurt) / n) if n else 0.0
    return {
        "n_paired": n,
        "both_right": both_right,
        "both_wrong": both_wrong,
        "helped": helped,
        "hurt": hurt,
        "net_gain": helped - hurt,
        "delta_accuracy": round(delta_acc, 4),
        "mcnemar_p_value": round(p_val, 5),
        "helped_ids": helped_ids,
        "hurt_ids": hurt_ids,
        "both_wrong_ids": both_wrong_ids,
    }


def _percentile(values: list[float], p: float) -> float | None:
    if not values:
        return None
    return round(float(np.percentile(values, p)), 1)


def compute_group_metrics(
    records: list[dict[str, Any]],
    all_labels: list[str],
    n_boot: int = 2000,
) -> dict[str, Any]:
    n = len(records)
    if n == 0:
        return {"n": 0}

    y_true = [r["gold_label"] for r in records]
    y_pred = [r["pred_label"] or "__INVALID__" for r in records]
    sub_ok = [
        (r["pred_label"] == r["gold_label"]) and (r["pred_sublabel"] == r["gold_sublabel"])
        for r in records
    ]

    macro_f1, ci_lo, ci_hi = bootstrap_macro_f1_ci(y_true, y_pred, all_labels, n_boot=n_boot)
    acc = float(accuracy_score(y_true, y_pred))
    sub_acc = float(sum(sub_ok) / n)

    # Tier breakdown (dynamic so standard/borderline/adversarial_distractor/strict_normative all appear)
    tiers: dict[str, dict[str, Any]] = {}
    present_tiers = sorted({str(r.get("tier") or "unknown") for r in records})
    for tier in present_tiers:
        sub = [r for r in records if r["tier"] == tier]
        if sub:
            yt = [r["gold_label"] for r in sub]
            yp = [r["pred_label"] or "__INVALID__" for r in sub]
            t_sub_ok = sum(
                (r["pred_label"] == r["gold_label"]) and (r["pred_sublabel"] == r["gold_sublabel"])
                for r in sub
            )
            tiers[tier] = {
                "n": len(sub),
                "accuracy": round(float(accuracy_score(yt, yp)), 4),
                "sublabel_accuracy": round(float(t_sub_ok / len(sub)), 4),
                "macro_f1": round(
                    float(f1_score(yt, yp, labels=all_labels, average="macro", zero_division=0)), 4
                ),
            }

    # Per-class F1
    per_class_vals = f1_score(y_true, y_pred, labels=all_labels, average=None, zero_division=0)
    per_class_f1 = {lbl: round(float(val), 4) for lbl, val in zip(all_labels, per_class_vals)}

    # Confusion matrix (top confusions)
    cm = confusion_matrix(y_true, y_pred, labels=all_labels)
    top_confusions: list[dict[str, Any]] = []
    for i, gold_lbl in enumerate(all_labels):
        for j, pred_lbl in enumerate(all_labels):
            if i != j and cm[i, j] > 0:
                top_confusions.append(
                    {"gold": gold_lbl, "pred": pred_lbl, "count": int(cm[i, j])}
                )
    top_confusions.sort(key=lambda x: -x["count"])

    # Operational metrics
    latencies = [float(r["latency_ms"]) for r in records if r.get("latency_ms") is not None]
    tok_s_vals = [float(r["decode_tok_s"]) for r in records if r.get("decode_tok_s") is not None]
    valid_json_rate = sum(1 for r in records if r.get("is_valid_json")) / n
    valid_schema_rate = sum(1 for r in records if r.get("is_valid_schema")) / n
    warning_rate = sum(1 for r in records if r.get("schema_warning")) / n

    # Retrieval recall (proportion of gold_articles present in retrieved_uids)
    recalls: list[float] = []
    for r in records:
        g_arts = set(r.get("gold_articles") or [])
        if g_arts:
            ret = set(r.get("retrieved_uids") or [])
            recalls.append(len(g_arts & ret) / len(g_arts))
    avg_retrieval_recall = round(float(np.mean(recalls)), 4) if recalls else None

    # Citation grounding
    total_cited = sum(len(r.get("cited_articles") or []) for r in records)
    total_halluc = sum(len(r.get("hallucinated_citations") or []) for r in records)
    citation_halluc_rate = round(total_halluc / total_cited, 4) if total_cited else 0.0

    # Tool stats
    tool_counts = [int(r.get("tool_calls_count") or 0) for r in records]
    tool_std = [int(r.get("tool_calls_count") or 0) for r in records if r["tier"] == "standard"]
    tool_bdr = [int(r.get("tool_calls_count") or 0) for r in records if r["tier"] == "borderline"]

    return {
        "n": n,
        "macro_f1": macro_f1,
        "macro_f1_ci95": [ci_lo, ci_hi],
        "accuracy": round(acc, 4),
        "sublabel_accuracy": round(sub_acc, 4),
        "tiers": tiers,
        "per_class_f1": per_class_f1,
        "top_confusions": top_confusions[:12],
        "valid_json_rate": round(valid_json_rate, 4),
        "valid_schema_rate": round(valid_schema_rate, 4),
        "grammar_warning_rate": round(warning_rate, 4),
        "latency_p50_ms": _percentile(latencies, 50),
        "latency_p95_ms": _percentile(latencies, 95),
        "decode_tok_s_median": _percentile(tok_s_vals, 50),
        "avg_prompt_tokens": round(float(np.mean([r["prompt_tokens"] for r in records])), 1),
        "avg_completion_tokens": round(float(np.mean([r["completion_tokens"] for r in records])), 1),
        "avg_retrieval_recall": avg_retrieval_recall,
        "total_cited": total_cited,
        "citation_hallucination_rate": citation_halluc_rate,
        "avg_tool_calls": round(float(np.mean(tool_counts)), 2),
        "avg_tool_calls_standard": round(float(np.mean(tool_std)), 2) if tool_std else 0.0,
        "avg_tool_calls_borderline": round(float(np.mean(tool_bdr)), 2) if tool_bdr else 0.0,
    }


def evaluate_run(
    pred_path: Path,
    all_labels: list[str],
    n_boot: int = 2000,
) -> dict[str, Any]:
    records = load_predictions(pred_path)
    by_model_cond: dict[str, dict[str, list[dict[str, Any]]]] = defaultdict(lambda: defaultdict(list))
    for r in records:
        by_model_cond[r["model_id"]][r["condition"]].append(r)

    summary: dict[str, Any] = {"models": {}, "paired_comparisons": {}}

    for model_id, cond_map in sorted(by_model_cond.items()):
        summary["models"][model_id] = {}
        for cond, recs in sorted(cond_map.items()):
            summary["models"][model_id][cond] = compute_group_metrics(recs, all_labels, n_boot=n_boot)

        if "A_closed" in cond_map:
            base_by_id = {r["example_id"]: r for r in cond_map["A_closed"]}
            summary["paired_comparisons"][model_id] = {}
            for cond in ("B1_rag", "B2_tools", "B_oracle"):
                if cond in cond_map:
                    aug_by_id = {r["example_id"]: r for r in cond_map[cond]}
                    comp = exact_mcnemar(base_by_id, aug_by_id)
                    sub_comp = exact_mcnemar(base_by_id, aug_by_id, include_sublabel=True)
                    comp["sublabel"] = {
                        "helped": sub_comp["helped"],
                        "hurt": sub_comp["hurt"],
                        "net_gain": sub_comp["net_gain"],
                        "delta_accuracy": sub_comp["delta_accuracy"],
                        "mcnemar_p_value": sub_comp["mcnemar_p_value"],
                    }
                    # Also split flips by tier (dynamic)
                    tier_flips: dict[str, dict[str, Any]] = {}
                    for tier in sorted({str(v.get("tier") or "unknown") for v in base_by_id.values()}):
                        b_t = {k: v for k, v in base_by_id.items() if v["tier"] == tier}
                        a_t = {k: v for k, v in aug_by_id.items() if v["tier"] == tier}
                        mc_t = exact_mcnemar(b_t, a_t)
                        mc_ts = exact_mcnemar(b_t, a_t, include_sublabel=True)
                        tier_flips[tier] = {
                            "helped": mc_t["helped"],
                            "hurt": mc_t["hurt"],
                            "net_gain": mc_t["net_gain"],
                            "delta_accuracy": mc_t["delta_accuracy"],
                            "p_value": mc_t["mcnemar_p_value"],
                            "sublabel_net_gain": mc_ts["net_gain"],
                            "sublabel_delta_accuracy": mc_ts["delta_accuracy"],
                            "sublabel_p_value": mc_ts["mcnemar_p_value"],
                        }
                    comp["by_tier"] = tier_flips
                    # Sample qualitative examples for helped & hurt
                    comp["helped_examples"] = [
                        {
                            "id": ex_id,
                            "tier": base_by_id[ex_id]["tier"],
                            "gold": f"{base_by_id[ex_id]['gold_label']}/{base_by_id[ex_id]['gold_sublabel']}",
                            "a_pred": f"{base_by_id[ex_id]['pred_label']}/{base_by_id[ex_id]['pred_sublabel']}",
                            "b_pred": f"{aug_by_id[ex_id]['pred_label']}/{aug_by_id[ex_id]['pred_sublabel']}",
                            "retrieved": aug_by_id[ex_id]["retrieved_uids"][:5],
                        }
                        for ex_id in comp["helped_ids"][:6]
                    ]
                    comp["hurt_examples"] = [
                        {
                            "id": ex_id,
                            "tier": base_by_id[ex_id]["tier"],
                            "gold": f"{base_by_id[ex_id]['gold_label']}/{base_by_id[ex_id]['gold_sublabel']}",
                            "a_pred": f"{base_by_id[ex_id]['pred_label']}/{base_by_id[ex_id]['pred_sublabel']}",
                            "b_pred": f"{aug_by_id[ex_id]['pred_label']}/{aug_by_id[ex_id]['pred_sublabel']}",
                            "retrieved": aug_by_id[ex_id]["retrieved_uids"][:5],
                        }
                        for ex_id in comp["hurt_ids"][:6]
                    ]
                    summary["paired_comparisons"][model_id][f"A_vs_{cond}"] = comp

    # Attach Holm-Bonferroni adjusted p-values per condition family across models
    for cond in ("B1_rag", "B2_tools", "B_oracle"):
        comp_key = f"A_vs_{cond}"
        p_l1 = {
            m: summary["paired_comparisons"][m][comp_key]["mcnemar_p_value"]
            for m in summary["paired_comparisons"]
            if comp_key in summary["paired_comparisons"][m]
        }
        p_l2 = {
            m: summary["paired_comparisons"][m][comp_key]["sublabel"]["mcnemar_p_value"]
            for m in summary["paired_comparisons"]
            if comp_key in summary["paired_comparisons"][m]
            and "sublabel" in summary["paired_comparisons"][m][comp_key]
        }
        adj_l1 = holm_bonferroni(p_l1)
        adj_l2 = holm_bonferroni(p_l2)
        for m, val in adj_l1.items():
            summary["paired_comparisons"][m][comp_key]["holm_p_value"] = val
        for m, val in adj_l2.items():
            summary["paired_comparisons"][m][comp_key]["sublabel"]["holm_p_value"] = val

    return summary
