# chilean-legal-eval

[![CI](https://github.com/ferando855/chilean-legal-eval/actions/workflows/ci.yml/badge.svg)](https://github.com/ferando855/chilean-legal-eval/actions/workflows/ci.yml)
[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

**A reproducible benchmark and evaluation harness measuring how statutory code retrieval affects local LLMs on Chilean civil judicial filing classification (*escritos judiciales civiles*).**

Compares **Closed-book** inference against **Code-augmented** inference over Chile's three foundational civil/procedural statutes—**Código Civil (CC)**, **Código de Procedimiento Civil (CPC)**, and **Código Orgánico de Tribunales (COT)** (`4,124` official articles ingested directly from Chile's *Biblioteca del Congreso Nacional — BCN / LeyChile*)—served locally on Apple Silicon via **oMLX**.

---

## Key Empirical Findings (`hard-v1`: 5 Local Models × 4 Conditions = 720 Evaluations)

![Benchmark Dashboard](results/hard-v1/dashboard.png)

1. **A 17–22 GB local model + statutory RAG beats a 6× larger 104 GB model closed-book.**
   - `Qwen3.8-Flash-Next` (103.9 GB) closed-book achieves **91.5% Macro-F1 / 77.8% Level-2 subclass accuracy** (`11.3s` p50).
   - With deterministic hybrid RAG (`B1_rag`, Recall@5 = `95.8%`), **`gemma-4-26B-A4B`** (22.4 GB) reaches **94.3% / 86.1%** in **`4.5s`** (2.5× faster), **`Qwen3.8-27B`** (17.1 GB) reaches **97.1% / 91.7%**, and **`Inkling-2-Mini`** (17.5 GB) achieves **100.0% / 100.0%** (`+25.0 pp` Level-2, exact McNemar `p = 0.0039`).
2. **The decisive gain is fine-grained legal precision (Level-2 subclass), statistically significant across 4 of 5 models (`p < 0.04`).**
   - Closed-book models often guess the broad procedural family but miss 22%–44% of fine-grained statutory distinctions (e.g., `CPC:273 N° 5` prejudicial signature recognition vs. `CPC:435` executive preparatory proceeding; `COT:195` *implicancia* vs. `COT:196` *recusación*; `CPC:303/304` dilatory vs. `CPC:464` executive opposition vs. `CPC:310` anomalous defense).
   - On `H04-01` (`CPC:273 N° 5`), **all 5 models failed closed-book** by confusing it with `CPC:435`; reading the official BCN text immediately corrected `Inkling-2-Mini` and `Qwen3.8-27B`.
3. **Deterministic Hybrid RAG (`B1_rag`) beats Agentic Tool-Calling (`B2_tools`) on fast non-thinking local models.**
   - Despite passing an explicit tool-calling preflight probe, **`gemma-4-26B-A4B`** made **`0.00` tool calls/case** under `tool_choice="auto"`, scoring **-2.7 pp worse** than closed-book (`85.5%` vs `88.2%`), while `B1_rag` boosted it to `94.3% / 86.1%` for only `+1.4s` latency.
   - **`Qwen3.6-35B-A3B`** severely under-called tools (`0.42` calls/case, Recall `16.7%`), losing `-22.3 pp` in subclass accuracy relative to `B1_rag`.
   - Conversely, reasoning-capable models used tools effectively: **`Inkling-2-Mini`** (`1.86` calls/case → `100.0% / 100.0%` in `13.5s`) and **`Qwen3.8-27B`** (`3.39` calls/case → `97.2%` subclass accuracy, `p = 0.0034`, surpassing even `B_oracle` by reading adjacent articles—at `32.3s` p50 due to over-calling).
4. **Where reading the code introduced confusion (*Hurt* cases):**
   - `CPC:304` (*excepciones mixtas*): reading that *cosa juzgada* and *transacción* may be reserved for final judgment if complex pulled `gemma-4-26B` (RAG) and `Qwen3.8-27B` (Tools) from `excepcion_dilatoria` toward `contestacion_defensa_fondo/excepcion_anomala`.
   - `CPC:438 N° 2` (pre-execution asset valuation): because art. 438 lives inside the Executive Proceeding title, reading it shifted `Qwen3.8-27B` from `gestion_preparatoria` to `demanda_ejecutiva`.

---

## Summary Table (`results/hard-v1`)

| Model (Size) | `A_closed` F1 / Sub | `B1_rag` F1 / Sub | `B2_tools` F1 / Sub (Calls) | `B_oracle` F1 / Sub | Δ Sub `A→B1` (McNemar) | Schema OK | p50 `A → B1 → B2` |
|---|---:|---:|---:|---:|---:|---:|---:|
| `Inkling-2-Mini-oQ6e-mtp` (17.5 GB) | 88.5% / 75.0% | **100.0% / 100.0%** | **100.0% / 100.0%** (`1.86`) | 100.0% / 100.0% | **+25.0 pp** (`p=0.0039 **`) | 100.0% | 15.5s → 13.0s → 13.5s |
| `Qwen3.8-27B-oQ4e-mtp` (17.1 GB) | 85.2% / 66.7% | **97.1% / 91.7%** | **97.1% / 97.2%** (`3.39`) | 97.1% / 91.7% | **+25.0 pp** (`p=0.0117 *`) | 100.0% | 5.3s → 8.1s → 32.3s |
| `gemma-4-26B-A4B-it-oQ6e-mtp` (22.4 GB) | 88.2% / 63.9% | **94.3% / 86.1%** | 85.5% / 58.3% (`0.00`) | 97.1% / 88.9% | **+22.2 pp** (`p=0.0386 *`) | 100.0% | **3.1s → 4.5s → 4.1s** |
| `Qwen3.6-35B-A3B-oQ6e-mtp` (29.7 GB) | 78.1% / 55.6% | **94.3% / 80.6%** | 88.0% / 58.3% (`0.42`) | 94.3% / 80.6% | **+25.0 pp** (`p=0.0225 *`) | 97.2–100% | 3.0s → 9.8s → 18.5s |
| `Qwen3.8-Flash-Next-oQ4e-mtp` (103.9 GB) | 91.5% / 77.8% | **97.1% / 86.1%** | **97.1% / 88.9%** (`2.67`) | 97.1% / 86.1% | +8.3 pp (`p=0.5078`) | 100.0% | 11.3s → 15.0s → 33.8s |

- **Citation hallucination rate:** `0.0%` across all 720 evaluations (verified against all 4,124 official BCN articles).
- **Grammar enforcement:** Verified via HTTP `Warning` header inspection in `results/hard-v1/preflight.json` (`Warning: none` on all 5 models).
- Full statistical report: [`results/hard-v1/report.md`](results/hard-v1/report.md) · Interactive dashboard: [`results/hard-v1/dashboard.html`](results/hard-v1/dashboard.html).

---

## Experimental Architecture

```mermaid
flowchart LR
    BCN["BCN / LeyChile API<br/>CC (172986) · CPC (22740) · COT (25563)"] --> Ingest["bcn_ingest.py<br/>4,124 clean articles"]
    Ingest --> Index["index.py<br/>Regex Citations + SQLite FTS5 BM25 + Local Embeddings (RRF)"]
    Dataset["Zero-PII Gold Datasets<br/>dev (24) · test (120) · hard_normative (36)"] --> Runner["runner.py (Resumable)"]
    Index -->|"B1_rag / B_oracle"| Runner
    Index -->|"B2_tools (3 bounded tools)"| Runner
    Runner --> OMLX["Local OpenAI-Compatible Server<br/>(oMLX / vLLM / Ollama)"]
    Runner --> Metrics["metrics.py<br/>Macro-F1 Bootstrap CI · Exact McNemar · Helped/Hurt"]
    Metrics --> Report["report.py + visualize.py<br/>Markdown + HTML Dashboard"]
```

### Four Experimental Conditions
- **`A_closed`**: Filing text + conceptual 12-class taxonomy (zero article numbers in prompt/schema to prevent leakage).
- **`B1_rag`**: Deterministic hybrid retrieval (explicit Chilean citation extractor + BM25 + local dense embeddings via RRF, top-5 articles, 7,000-char cap).
- **`B2_tools`**: Active lookup via `get_article`, `search_code`, and `get_neighbor_articles` (max 3 rounds, bounded payloads).
- **`B_oracle`**: Injects `gold_articles` directly to isolate retrieval errors from reasoning errors.

### Taxonomy (12 Primary Civil Procedural Classes + 29 Fine-Grained Subclasses)
`demanda_declarativa` · `demanda_ejecutiva` · `gestion_preparatoria` · `medida_prejudicial_o_precautoria` · `contestacion_defensa_fondo` · `excepcion_dilatoria` · `oposicion_excepciones_ejecutivo` · `incidente_nulidad_procesal` · `incidente_termino_anormal` · `inhabilidad_o_competencia_organica` · `recurso_ordinario` · `recurso_extraordinario`

See [`docs/methodology.md`](docs/methodology.md) for the complete methodology, BCN mid-word `<span class="n">` HTML parsing edge case, anti-leakage audit, and statistical design.

---

## Quickstart

### 1. Offline Verification (No GPU or Server Required)
```bash
uv sync --extra dev
uv run pytest -v

# Regenerate Markdown report, JSON metrics, and HTML dashboard from checked-in predictions
uv run legal-eval report results/hard-v1
```

### 2. Run Against Your Own Local OpenAI-Compatible Server (oMLX, vLLM, Ollama, LM Studio)
```bash
cp .env.example .env
export OMLX_BASE_URL="http://127.0.0.1:8000/v1"
export OMLX_API_KEY="your-local-api-key"

# (Optional) Refresh official CC, CPC, and COT directly from BCN / LeyChile
uv run legal-eval ingest

# Build local dense embeddings over all 4,124 statutory articles
uv run legal-eval build-embeddings --batch-size 16

# Verify plain chat, strict JSON Schema enforcement, and tool calling
uv run legal-eval preflight

# Run resumable evaluation
uv run legal-eval run \
  --run-id my-run \
  --dataset data/dataset/hard_normative.jsonl \
  --concurrency 3
```

---

## Repository Layout

```text
chilean-legal-eval/
├── configs/
│   ├── models.yaml                  # Model matrix, reasoning policy, budgets
│   └── taxonomy.yaml                # 12 conceptual classes + 29 subclasses (zero article leakage)
├── data/
│   ├── codes/
│   │   ├── corpus_articles.jsonl    # 4,124 cleaned official BCN articles (CC, CPC, COT)
│   │   └── manifest.json            # BCN idNorma provenance & SHA-256 hashes
│   └── dataset/
│       ├── dev.jsonl                # 24 calibration cases (12 standard / 12 borderline)
│       ├── test.jsonl               # 120 stratified cases (60 standard / 60 borderline)
│       └── hard_normative.jsonl     # 36 strict-statutory challenge cases
├── docs/
│   └── methodology.md               # Anti-leakage design, BCN parsing, statistical tests
├── results/
│   └── hard-v1/                     # Checked-in predictions, summary, report & dashboard
├── scripts/                         # Deterministic dataset builders & BCN cross-validators
├── src/legal_eval/                  # Core package (ingest, hybrid index, client, tools, runner, metrics, report)
└── tests/                           # Offline unit tests + dataset/anti-leakage integrity checks
```

## License

MIT — see [`LICENSE`](LICENSE). Statutory texts in `data/codes/corpus_articles.jsonl` are public-domain Chilean legislation sourced from the Biblioteca del Congreso Nacional (BCN).
