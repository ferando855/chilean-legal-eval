"""Generate a self-contained HTML visual dashboard from runs/<run_id>/summary.json."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def render_dashboard_html(summary: dict[str, Any], run_meta: dict[str, Any] | None = None) -> str:
    payload_json = json.dumps({"summary": summary, "meta": run_meta or {}}, ensure_ascii=False)
    return f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>Chilean Legal Eval — oMLX Benchmark Dashboard</title>
<style>
  :root {{
    --bg: #0d1117;
    --panel: #161b22;
    --border: #2a323d;
    --text: #e6edf3;
    --muted: #8b949e;
    --a: #6e7681;
    --b1: #58a6ff;
    --b2: #a371f7;
    --bo: #3fb950;
    --hurt: #f85149;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0; padding: 20px 24px;
    background: var(--bg); color: var(--text);
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    line-height: 1.45;
  }}
  h1 {{ font-size: 20px; margin: 0 0 6px; }}
  .sub {{ color: var(--muted); font-size: 13px; margin-bottom: 18px; }}
  .grid {{ display: grid; grid-template-columns: 1fr; gap: 16px; }}
  .card {{
    background: var(--panel); border: 1px solid var(--border);
    border-radius: 10px; padding: 16px 18px;
  }}
  .card h2 {{ font-size: 15px; margin: 0 0 12px; color: var(--text); }}
  .legend {{ display: flex; gap: 16px; flex-wrap: wrap; font-size: 12px; color: var(--muted); margin-bottom: 12px; }}
  .dot {{ display: inline-block; width: 10px; height: 10px; border-radius: 2px; margin-right: 6px; vertical-align: middle; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 12.5px; }}
  th, td {{ padding: 7px 8px; border-bottom: 1px solid var(--border); text-align: right; }}
  th:first-child, td:first-child, th:nth-child(2), td:nth-child(2) {{ text-align: left; }}
  th {{ color: var(--muted); font-weight: 600; }}
  .pos {{ color: var(--bo); font-weight: 600; }}
  .neg {{ color: var(--hurt); font-weight: 600; }}
  .neu {{ color: var(--muted); }}
  svg {{ width: 100%; height: auto; display: block; }}
</style>
</head>
<body>
  <h1>Benchmark Local oMLX — Clasificación de Escritos Judiciales Chilenos</h1>
  <div class="sub" id="subtitle"></div>
  <div class="grid">
    <div class="card">
      <h2>Macro-F1 por Modelo y Condición (Closed-book vs. CC/CPC/COT)</h2>
      <div class="legend">
        <span><i class="dot" style="background:var(--a)"></i>A_closed (Closed-book)</span>
        <span><i class="dot" style="background:var(--b1)"></i>B1_rag (Híbrido BM25+Emb)</span>
        <span><i class="dot" style="background:var(--b2)"></i>B2_tools (Tool-calling)</span>
        <span><i class="dot" style="background:var(--bo)"></i>B_oracle (Artículos gold)</span>
      </div>
      <div id="chart-f1"></div>
    </div>

    <div class="card">
      <h2>Precisión en Subclase Fina (Nivel 2) — Distinción normativa exacta (CC/CPC/COT)</h2>
      <div id="chart-sublabel"></div>
    </div>

    <div class="card">
      <h2>Transiciones pareadas A → B (Test exacto de McNemar) y Latencia p50</h2>
      <div id="table-wrap"></div>
    </div>
  </div>

<script>
const DATA = {payload_json};
const summary = DATA.summary;
const meta = DATA.meta || {{}};
const models = Object.keys(summary.models || {{}});
const conds = ["A_closed", "B1_rag", "B2_tools", "B_oracle"];
const colors = {{ A_closed: "#6e7681", B1_rag: "#58a6ff", B2_tools: "#a371f7", B_oracle: "#3fb950" }};

document.getElementById("subtitle").textContent =
  `Run: ${{meta.run_id || "—"}} · N=${{meta.dataset_size || "—"}} · Embeddings: ${{meta.embedding_model || "BM25"}}`;

function shortModel(id) {{
  return id.replace("-oQ4e-mtp","").replace("-oQ6e-mtp","").replace("-it","");
}}

function renderGroupedBar(containerId, valueFn) {{
  const W = 700, H = 250, padL = 44, padR = 16, padT = 18, padB = 46;
  const plotW = W - padL - padR, plotH = H - padT - padB;
  const gCount = Math.max(1, models.length);
  const groupW = plotW / gCount;
  const barW = Math.min(24, (groupW - 18) / conds.length);

  let svg = `<svg viewBox="0 0 ${{W}} ${{H}}">`;
  for (let p = 0; p <= 100; p += 20) {{
    const y = padT + plotH * (1 - p / 100);
    svg += `<line x1="${{padL}}" y1="${{y}}" x2="${{W - padR}}" y2="${{y}}" stroke="#2a323d" stroke-dasharray="3,3"/>`;
    svg += `<text x="${{padL - 8}}" y="${{y + 4}}" fill="#8b949e" font-size="10.5" text-anchor="end">${{p}}%</text>`;
  }}

  models.forEach((m, mi) => {{
    const gx = padL + mi * groupW;
    const active = conds.filter(c => summary.models[m] && summary.models[m][c]);
    const totalBarsW = active.length * (barW + 3);
    const startX = gx + (groupW - totalBarsW) / 2;
    active.forEach((c, ci) => {{
      const v = valueFn(summary.models[m][c]) || 0;
      const pct = Math.max(0, Math.min(100, v * 100));
      const bh = plotH * (pct / 100);
      const bx = startX + ci * (barW + 3);
      const by = padT + plotH - bh;
      svg += `<rect x="${{bx}}" y="${{by}}" width="${{barW}}" height="${{bh}}" rx="3" fill="${{colors[c]}}"/>`;
      svg += `<text x="${{bx + barW/2}}" y="${{Math.max(padT + 10, by - 4)}}" fill="#e6edf3" font-size="9.5" text-anchor="middle">${{pct.toFixed(1)}}</text>`;
    }});
    svg += `<text x="${{gx + groupW/2}}" y="${{H - 14}}" fill="#c9d1d9" font-size="11" text-anchor="middle">${{shortModel(m)}}</text>`;
  }});
  svg += `</svg>`;
  document.getElementById(containerId).innerHTML = svg;
}}

renderGroupedBar("chart-f1", m => m.macro_f1);
renderGroupedBar("chart-sublabel", m => m.sublabel_accuracy);

let rowsHtml = `<table><thead><tr>
  <th>Modelo</th><th>Condición</th><th>Macro-F1</th><th>Acc Global</th><th>Acc Subclase</th>
  <th>Frontera</th><th>Helped / Hurt (Sub)</th><th>p (Subclase)</th><th>p50 (ms)</th><th>tok/s</th>
</tr></thead><tbody>`;

models.forEach(m => {{
  conds.forEach(c => {{
    const d = summary.models[m] && summary.models[m][c];
    if (!d) return;
    const comp = (summary.paired_comparisons && summary.paired_comparisons[m] && summary.paired_comparisons[m]["A_vs_" + c]) || null;
    const subc = (comp && comp.sublabel) ? comp.sublabel : comp;
    const bdr = (d.tiers && d.tiers.borderline) ? d.tiers.borderline.accuracy : null;
    let hh = `<span class="neu">baseline</span>`;
    let pval = "—";
    if (subc) {{
      const cls = subc.net_gain > 0 ? "pos" : (subc.net_gain < 0 ? "neg" : "neu");
      hh = `<span class="${{cls}}">+${{subc.helped}} / -${{subc.hurt}} (${{subc.net_gain >= 0 ? "+" : ""}}${{subc.net_gain}})</span>`;
      const p = subc.mcnemar_p_value;
      pval = p.toFixed(4) + (p < 0.01 ? " **" : (p < 0.05 ? " *" : ""));
    }}
    rowsHtml += `<tr>
      <td>${{shortModel(m)}}</td>
      <td>${{c}}</td>
      <td>${{(d.macro_f1*100).toFixed(1)}}%</td>
      <td>${{(d.accuracy*100).toFixed(1)}}%</td>
      <td>${{(d.sublabel_accuracy*100).toFixed(1)}}%</td>
      <td>${{bdr !== null ? (bdr*100).toFixed(1) + "%" : "—"}}</td>
      <td>${{hh}}</td>
      <td>${{pval}}</td>
      <td>${{d.latency_p50_ms != null ? d.latency_p50_ms.toFixed(0) : "—"}}</td>
      <td>${{d.decode_tok_s_median != null ? d.decode_tok_s_median.toFixed(1) : "—"}}</td>
    </tr>`;
  }});
}});
rowsHtml += `</tbody></table>`;
document.getElementById("table-wrap").innerHTML = rowsHtml;
</script>
</body>
</html>
"""


def write_dashboard(run_dir: Path, summary: dict[str, Any], run_meta: dict[str, Any] | None = None) -> Path:
    out_path = run_dir / "dashboard.html"
    out_path.write_text(render_dashboard_html(summary, run_meta=run_meta), encoding="utf-8")
    return out_path
