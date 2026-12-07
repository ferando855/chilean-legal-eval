# chilean-legal-eval

[![CI](https://github.com/ferando855/chilean-legal-eval/actions/workflows/ci.yml/badge.svg)](https://github.com/ferando855/chilean-legal-eval/actions/workflows/ci.yml)
[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

**A reproducible benchmark and evaluation harness measuring how statutory code retrieval affects local LLMs on Chilean civil judicial filing classification (*escritos judiciales civiles*).**

The published benchmarks compare **Closed-book** and **Code-augmented** inference on Apple Silicon via **oMLX**. They use a snapshot of **Código Civil (CC)**, **Código de Procedimiento Civil (CPC)**, and **Código Orgánico de Tribunales (COT)** from Chile's *Biblioteca del Congreso Nacional* (BCN / LeyChile).

## Sprint 1 statutory corpus and local tools

- **Official BCN corpus.** Ten statutes and **7,102 articles** (6,334 `vigente`, 738 `derogado`, 30 `parcialmente_derogado`). The zero-PII corpus is stored as [compressed JSON Lines](data/codes/corpus_articles.jsonl.gz). Loading requires an exact SHA-256 and article count match against [the manifest](data/codes/manifest.json).
- **Cross-reference graph.** SQLite's `article_refs` contains **2,882 directed edges** with **32 of 32 canonical pairs** verified. Search can follow one outgoing hop from the cited article or division.
- **Deterministic citation verification.** `check_citations` reports `valid_vigente`, `derogado`, `parcialmente_derogado`, `not_found`, or `ambiguous_code`. It disambiguates historical Libro IV citations, identifies repealed incisos, and treats transitory provisions outside the indexed scope as `not_found`.
- **Local MCP server.** `chilean-legal-mcp` exposes eight tools over stdio or localhost Streamable HTTP. Install the extra with `uv sync --extra mcp`. [Setup and tool reference](docs/mcp-server.md)

---

## Sprint 2 multi-fuero evaluation and local PDF analysis

Taxonomy v2.0 defines 16 principal classes, 41 subclasses, and nine types of *otrosíes*. It adds urban lease monitorio, labor, family, and electronic appearance filings. Closed-book prompts use conceptual definitions. The frozen runs below use taxonomy v1.1. [Taxonomy v2.0](configs/taxonomy_v2.yaml) · [Taxonomy v1.1](configs/taxonomy.yaml)

The sealed Sprint 2 split contains 64 synthetic filings across eight balanced classes. Each of the 32 pairs differs in one citation. Evaluation tracks principal and subclass accuracy, set agreement for *otrosíes*, and citation-trap outcomes. Reports show macro-F1 by taxonomic fuero and effective court jurisdiction, plus citation scores for model alerts and the deterministic verifier. [Sealed split](data/dataset/sprint2_multifuero.jsonl) · [Adjudication and scoring rules](docs/sprint2-legal-spec.md)

```bash
uv run legal-eval run --run-id sprint2-multifuero \
  --taxonomy configs/taxonomy_v2.yaml \
  --dataset data/dataset/sprint2_multifuero.jsonl
```

### Procedural deadlines

The offline engine computes 18 BCN-verified terms. It supports calendar days, Monday-to-Saturday business days, months, and years. The national calendar covers 2024–2030. Confirm the effective trigger and check applicable extraordinary and territorial holidays. The eight-tool MCP server includes `list_deadlines` and `calculate_deadline`. [Catalog](configs/deadlines_catalog.yaml) · [MCP setup](docs/mcp-server.md)

```bash
uv run legal-eval deadline list --fuero civil --code CPC
uv run legal-eval deadline calc cpc_contestacion_ordinario --start 2026-03-30 --json
```

The example returns 2026-04-22 under the ordinary nationwide calendar, with omitted dates and legal sources in the JSON.

### Local PDF citation audit

```bash
# Native PDF and deterministic audit
uv run legal-eval analyze-pdf escrito.pdf --out analisis.json

# Request OCR for all pages and classify using a model ID available on the local server
uv run legal-eval analyze-pdf escrito.pdf --force-ocr --ocr-model GLM-OCR \
  --classify --model local-model --base-url http://127.0.0.1:8000/v1 --out analisis.json
```

Native extraction uses the bundled Python dependency `pypdf`. Empty or short pages and pages with too many replacement characters use OCR. OCR requires Poppler's `pdftoppm` or both `pypdfium2` and Pillow, plus an OpenAI-compatible server with the configured OCR model. OCR and optional classification use only HTTP or HTTPS loopback endpoints at `127.0.0.1`, `localhost`, or `::1`. Page images and transcriptions stay on the host. [GLM-OCR model documentation](https://huggingface.co/zai-org/GLM-OCR#prompt-limited)

The JSON contains the transcription, page offsets, citation audit, optional outgoing cross-references, and candidate deadlines with their trigger events. Supply a verified trigger separately to `deadline calc` to compute a date. When classification is requested, `audit_result` contains the schema-defined audit record with page methods and citation offsets. Processing failures return a typed review issue and a null classification. The full JSON includes the transcript, so store that file with the same access controls as the source PDF.

Defaults are 25 MiB, 50 pages, 4 million pixels per rendered page, and 120 seconds. The OCR threshold is 20 alphanumeric characters or more than 2% Unicode replacement characters per page. See `analyze-pdf --help` for limit and cross-reference options. The output records the extractor and renderer versions, model IDs, and verified corpus hash.

---

## Flagship Benchmark (`results/v2-expanded`: 72 Cataloged Cases × 5 Models × 4 Conditions = 1,440 Evaluations)

Evaluated with the audited v1.1 harness (`4,163` collision-free BCN articles, fixed 4-column FTS5 weights, `tool_result_max_chars=6000`, non-conflicting `B2_tools` user prompt, empty-completion retry, `--concurrency 2`) across **all 12 classes and all 31 subclasses** (`24 borderline`, `24 adversarial_distractor` with Civil Code distractors, `24 strict_normative`; **0 revoked gold articles**):

![v2-expanded Benchmark Dashboard](results/v2-expanded/dashboard.png)

| Model (Size) | `A_closed` F1 / Sub | `B1_rag` F1 / Sub | `B2_tools` F1 / Sub (Calls) | `B_oracle` F1 / Sub | Δ Sub `A→B1` (`p` / `p_holm`) | Δ Sub `A→B2` (`p` / `p_holm`) | p50 `A → B1 → B2` |
|---|---:|---:|---:|---:|---:|---:|---:|
| `Inkling-2-Mini-oQ6e-mtp` (17.5 GB) | 98.6% / 90.3% | **100.0% / 98.6%** | **100.0% / 98.6%** (`1.53`) | 100.0% / 98.6% | +8.3 pp (`0.0312` / `0.0938`) | +8.3 pp (`0.0312` / `0.0938`) | 16.6s → 17.8s → **12.2s** |
| `Qwen3.8-27B-oQ4e-mtp` (17.1 GB) | 97.2% / 87.5% | 98.6% / **97.2%** | **100.0% / 98.6%** (`3.01`) | 98.6% / 98.6% | +9.7 pp (`0.0156` / `0.0625`) | **+11.1 pp** (`0.0078` / **`0.0391`**) | 7.2s → 14.9s → 23.6s |
| `Qwen3.8-Flash-Next-oQ4e-mtp` (103.9 GB) | 95.9% / 86.1% | 98.6% / **95.8%** | **100.0% / 98.6%** (`3.12`) | 98.6% / 95.8% | +9.7 pp (`0.0391` / `0.0938`) | **+12.5 pp** (`0.0117` / **`0.0469`**) | 9.0s → 24.3s → 39.0s |
| `Qwen3.6-35B-A3B-oQ6e-mtp` (29.7 GB) | 90.0% / 73.6% | 98.6% / **91.7%** | **100.0%** / 84.7% (`1.99`) | 97.2% / 91.7% | **+18.1 pp** (`0.0044` / **`0.0221`**) | +11.1 pp (`0.1153` / `0.2306`) | **3.3s → 3.6s → 4.9s** |
| `gemma-4-26B-A4B-it-oQ6e-mtp` (22.4 GB) | 94.4% / 80.6% | 97.2% / **91.7%** | **98.6%** / 88.9% (`1.21`) | 98.6% / 91.7% | +11.1 pp (`0.0768` / `0.0938`) | +8.3 pp (`0.1796` / `0.2306`) | **3.0s → 4.2s → 5.7s** |

**Headline takeaways from `v2-expanded` (1,440 evals · `100.0%` schema OK · `0` API errors · `100.0%` `B1_rag` Recall@5):**
- **Every single model gained `+8.3` to `+18.1 pp` on Level-2 subclass accuracy**, and **4 of 5 models reached `100.0%` Level-1 Macro-F1** under `B2_tools` (`gemma-4-26B-A4B` hit `98.6%`).
- **Adversarial Civil Code distractors (`24` cases) did not derail code-augmented models:** subclass accuracy on `adversarial_distractor` improved across the board (`gemma-4-26B`: `79.2% → 91.7%`; `Qwen3.6-35B`: `83.3% → 91.7%`; `Qwen3.8-27B`: `87.5% → 100.0%`; `Qwen3.8-Flash-Next`: `95.8% → 100.0%`; `Inkling-2-Mini`: `100.0% → 100.0%`).
- **Prompt alignment unlocked tool calling for Gemma-4 and Qwen3.6:** removing the conflicting *"return only strict JSON"* instruction from the `B2_tools` user prompt raised `gemma-4-26B-A4B` from `0.00` tool calls (`hard-v1`) to `1.21` calls (`98.6%` L1 / `88.9%` Subclase) and `Qwen3.6-35B-A3B` from `0.42` to `1.99` calls (`100.0%` L1).
- **Speed/quality Pareto:** `B1_rag` still beats `B2_tools` on Level-2 subclass accuracy and latency for fast MoE models (`Qwen3.6-35B`: `91.7%` in `3.6s` vs `84.7%` in `4.9s`; `gemma-4-26B`: `91.7%` in `4.2s` vs `88.9%` in `5.7s`), whereas `B2_tools` matches or edges out `B1_rag` on `Qwen3.8-27B`, `Qwen3.8-Flash-Next`, and `Inkling-2-Mini` (`100.0%` L1 / `98.6%` Subclase). Full report: [`results/v2-expanded/report.md`](results/v2-expanded/report.md) · [`results/v2-expanded/dashboard.html`](results/v2-expanded/dashboard.html).

---

## Key Empirical Findings (`hard-v1`: 5 Local Models × 4 Conditions = 720 Evaluations)

![Benchmark Dashboard](results/hard-v1/dashboard.png)

1. **A 17–22 GB local model + statutory RAG outperforms a 4.6×–6× larger 104 GB model closed-book.**
   - `Qwen3.8-Flash-Next` (103.9 GB) closed-book achieves **91.5% Macro-F1 / 77.8% Level-2 subclass accuracy** (`11.3s` p50).
   - With deterministic hybrid RAG (`B1_rag`, Recall@5 = `95.8%`), **`gemma-4-26B-A4B`** (22.4 GB, 4.6× smaller) reaches **94.3% / 86.1%** in **`4.5s`** (2.5× faster), **`Qwen3.8-27B`** (17.1 GB, 6× smaller) reaches **97.1% / 91.7%**, and **`Inkling-2-Mini`** (17.5 GB, 6× smaller) achieves **100.0% / 100.0%** (`+25.0 pp` Level-2, exact McNemar `p = 0.0039`, Holm-Bonferroni `p_holm = 0.0196`).
2. **The decisive gain is fine-grained legal precision (Level-2 subclass across 31 subclasses).**
   - Closed-book models often identify the broad procedural family but miss 22%–44% of fine-grained statutory distinctions (`CPC:273 N° 5` prejudicial signature recognition vs. `CPC:435` executive preparatory proceeding; `COT:195` *implicancia* vs. `COT:196` *recusación*; `CPC:303/304` dilatory vs. `CPC:464` executive opposition vs. `CPC:310` anomalous defense).
   - Across the 5-model `hard-v1` `A_closed → B1_rag` Level-2 family, **4 of 5 models** are significant at nominal `p < 0.05` and **2 of 5 survive Holm-Bonferroni correction** (`Inkling-2-Mini p_holm = 0.0196`, `Qwen3.8-27B p_holm = 0.0469`).
   - On `H04-01` (`CPC:273 N° 5`), **all 5 models failed closed-book** by confusing it with `CPC:435`; reading the official BCN text immediately corrected `Inkling-2-Mini` and `Qwen3.8-27B`.
3. **Deterministic Hybrid RAG (`B1_rag`) beats Agentic Tool-Calling (`B2_tools`) on fast non-thinking local models.**
   - Despite passing an explicit tool-calling preflight probe, **`gemma-4-26B-A4B`** made **`0.00` tool calls/case** under `tool_choice="auto"`, scoring **-2.6 pp worse** in Macro-F1 than closed-book (`85.5%` vs `88.2%`), while `B1_rag` boosted it to `94.3% / 86.1%` for `+1.4s` p50 chat latency.
   - **`Qwen3.6-35B-A3B`** under-called tools (`0.42` calls/case, Recall `16.7%`), losing `-22.2 pp` (`8/36`) in subclass accuracy relative to `B1_rag`.
   - Conversely, reasoning-capable models used tools effectively: **`Inkling-2-Mini`** (`1.86` calls/case → `100.0% / 100.0%` in `13.5s`) and **`Qwen3.8-27B`** (`3.39` calls/case → `97.2%` subclass accuracy vs. `A_closed` `p = 0.0034`; descriptively above `B_oracle` `+3/-1`, `p = 0.625`, at `32.3s` p50 due to multi-round over-calling).
4. **Where reading the code introduced confusion (*Hurt* cases):**
   - `CPC:304` (*excepciones mixtas*): reading that *cosa juzgada* and *transacción* may be reserved for final judgment if complex shifted `gemma-4-26B` (RAG) and `Qwen3.8-27B` (Tools) from `excepcion_dilatoria` toward `contestacion_defensa_fondo/excepcion_anomala`.
   - `CPC:438 N° 2` (pre-execution asset valuation): because art. 438 sits inside the Executive Proceeding title, reading it shifted `Qwen3.8-27B` from `gestion_preparatoria` to `demanda_ejecutiva`.

---

## Summary Table (`results/hard-v1`)

| Model (Size) | `A_closed` F1 / Sub | `B1_rag` F1 / Sub | `B2_tools` F1 / Sub (Calls) | `B_oracle` F1 / Sub | Δ Sub `A→B1` (`p` / `p_holm`) | Schema OK | p50 `A → B1 → B2` |
|---|---:|---:|---:|---:|---:|---:|---:|
| `Inkling-2-Mini-oQ6e-mtp` (17.5 GB) | 88.5% / 75.0% | **100.0% / 100.0%** | **100.0% / 100.0%** (`1.86`) | 100.0% / 100.0% | **+25.0 pp** (`0.0039` / **`0.0196`**) | 100.0% | 15.5s → 13.0s → 13.5s |
| `Qwen3.8-27B-oQ4e-mtp` (17.1 GB) | 85.2% / 66.7% | **97.1% / 91.7%** | **97.1% / 97.2%** (`3.39`) | 97.1% / 91.7% | **+25.0 pp** (`0.0117` / **`0.0469`**) | 100.0% | 5.3s → 8.1s → 32.3s |
| `gemma-4-26B-A4B-it-oQ6e-mtp` (22.4 GB) | 88.2% / 63.9% | **94.3% / 86.1%** | 85.5% / 58.3% (`0.00`) | 97.1% / 88.9% | +22.2 pp (`0.0386` / `0.0771`) | 100.0% | **3.1s → 4.5s → 4.1s** |
| `Qwen3.6-35B-A3B-oQ6e-mtp` (29.7 GB) | 78.2% / 55.6% | **94.3% / 80.6%** | 88.0% / 58.3% (`0.42`) | 94.3% / 80.6% | +25.0 pp (`0.0225` / `0.0674`) | 97.2–100% | 3.0s → 9.8s → 18.5s |
| `Qwen3.8-Flash-Next-oQ4e-mtp` (103.9 GB) | 91.5% / 77.8% | **97.1% / 86.1%** | **97.1% / 88.9%** (`2.67`) | 97.1% / 86.1% | +8.3 pp (`0.5078` / `0.5078`) | 100.0% | 11.3s → 15.0s → 33.8s |

- **Corpus index citation existence:** `100.0%` of cited articles existed in the BCN index (`0.0%` non-existent UIDs; note this measures index existence, not statutory currency or doctrinal relevance).
- **Preflight checks:** `results/hard-v1/preflight.json` recorded `schema_warning=null` on all 5 models; `B1_rag` chat latency excludes precomputed query embedding/retrieval overhead, while `B2_tools` includes full tool-loop wall time.
- Full statistical report: [`results/hard-v1/report.md`](results/hard-v1/report.md) · Interactive dashboard: [`results/hard-v1/dashboard.html`](results/hard-v1/dashboard.html).

---

## Stratified Benchmark (`results/test-v1`: N = 120 Standard vs. Borderline × 5 Models = 1,200 Evaluations)

To test whether injecting statutory codes introduces noise on **standard** courtroom filings (60 standard + 60 contextual borderline), we evaluated all 5 local models on `data/dataset/test.jsonl` comparing `A_closed` vs. `B1_rag` (`Recall@5 = 86.4%`):

![Stratified Test Dashboard](results/test-v1/dashboard.png)

| Model | `A_closed` F1 / Subclase | `B1_rag` F1 / Subclase | Standard L1 (`A → B1`) | Δ Subclase `A→B1` (`p` / `p_holm`) | Schema OK (`B1`) | p50 (`A → B1`) |
|---|---:|---:|---:|---:|---:|---:|
| `Inkling-2-Mini-oQ6e-mtp` | 100.0% / 91.7% | **100.0% / 98.3%** | 100% → 100% | **+6.7 pp** (`0.0078` / **`0.0312`**) | 100.0% | 17.3s → **10.6s** |
| `Qwen3.6-35B-A3B-oQ6e-mtp` | 96.6% / 87.5% | **99.2% / 95.8%** | 100% → 100% | **+8.3 pp** (`0.0020` / **`0.0097`**) | 99.2% | 3.1s → 4.4s |
| `Qwen3.8-27B-oQ4e-mtp` | 100.0% / 93.3% | **100.0% / 96.7%** | 100% → 100% | +3.3 pp (`0.2891` / `0.5781`) | 100.0% | 16.3s → 39.3s |
| `gemma-4-26B-A4B-it-oQ6e-mtp` | 98.3% / 89.2% | 97.7% / **95.0%** | 100% → 100% | +5.8 pp (`0.0923` / `0.2769`) | 97.5%* | 3.2s → 4.8s |
| `Qwen3.8-Flash-Next-oQ4e-mtp` | 99.2% / 92.5% | 99.2% / **94.2%** | 100% → 100% | +1.7 pp (`0.7539` / `0.7539`) | 100.0% | 4.7s → 8.2s |

**Highlights from `test-v1`:**
- **Zero Level-1 regression on Standard filings (`100% → 100%` across all 5 models):** adding official BCN articles preserved 100% Level-1 accuracy on standard filings (at Level-2 Standard, `Qwen3.8-Flash-Next` moved from `58/60` to `57/60` on `C04-S04`/`C08-S03`) while delivering Holm-significant Level-2 gains on `Qwen3.6-35B` (`+8.3 pp`, `p_holm = 0.0097`) and `Inkling-2-Mini` (`+6.7 pp`, `p_holm = 0.0312`).
- **Observed latency speedup on `Inkling-2-Mini`:** median latency dropped `39%` under RAG (`17.3s → 10.6s`, hypothesis: direct access to the statutory text reduced internal reasoning length).
- **\*Operational failure mode caught:** `gemma-4-26B-A4B`'s 3 Level-1 regressions in `B1_rag` (`C07-B03`, `C07-B04`, `C07-B05`) were empty responses (`completion_tokens=0`, `prompt_tokens=0`, `finish_reason=None`) under concurrency on long `CPC:464` prompts—underscoring why production pipelines need schema-check + bounded retry.
- **Corpus index citation existence:** `0.0%` non-existent UIDs across all `2,580` citations in `test-v1`. Full report: [`results/test-v1/report.md`](results/test-v1/report.md).

---

## Expanded Cataloged Benchmark Split (`data/dataset/v2_expanded.jsonl` — 72 New Cases)

To support harder, contamination-free follow-up benchmarks without modifying the frozen `v1` splits, `scripts/build_v2_expanded.py` provides **72 newly authored, zero-PII cataloged cases** covering **all 12 classes and all 31 subclasses** (6 per class: `24 borderline`, `24 adversarial_distractor` with Civil Code context distractors, `24 strict_normative`), tagged with `difficulty_tags`, `court_level`, `procedural_stage`, and `confusion_pair`, verified against the collision-free `4,163`-article BCN corpus with zero revoked `gold_articles`.

---

## Audit Log & `v1` Errata

An independent legal and code audit (conducted after publishing `v1`) verified full reproducibility of all `hard-v1`/`test-v1` metrics and surfaced key engineering and doctrinal improvements now fixed in `main`:

- **Fixed in `main` (v1.1):**
  - `bcn_ingest.py`: added full support for hyphenated and lettered Chilean articles (`CC:1792-8`, `CC:225-2`, `COT:323 bis A`; recovering 39 previously-colliding BCN nodes → `4,163` total) and fail-closed `id_parte` collision detection.
  - `index.py`: fixed 4-column SQLite FTS5 `bm25(articles_fts, 0.0, 0.0, 2.0, 1.0)` weights, strict full-match `get_article()`, and list-citation regex (`artículos 303 N° 4 y 305 del CPC`).
  - `tools.py`: raised `tool_result_max_chars` to `6,000` so full 18-numeral articles (`COT:196`, `CPC:464`) are never truncated, plus strict malformed-argument handling.
  - `metrics.py`: upgraded to stratified per-class bootstrap CIs and Holm-Bonferroni adjusted p-values (recomputed cleanly on `results/hard-v1` and `results/test-v1`).
- **Known `v1` dataset errata (preserved frozen in `dev`/`test`/`hard_normative` for `v1` comparability; addressed in `v2_expanded`):**
  - `H01-03` & `C01-B06` reference `CC:945` (revoked in CC; current substantive rule is art. 56 *Código de Aguas*).
  - `C03-S06` (400 quintales de trigo) maps doctrinally to `CPC:438 N° 3` (*género determinado*) rather than N° 2; `H03-03`/`C03-B05` include `CPC:439` without a partly liquid debt.
  - `C11-B04` & `H11-02` address the `CPC:201 inc. 2°` special reconsideration to a *Juzgado Civil* rather than the appellate court (*Corte de Apelaciones*).
  - `C01-B02` & `C07-B02` pair a promissory note (*pagaré*) with `CC:2515` rather than Ley 18.092 arts. 98 & 107.

---

## Experimental Architecture

```mermaid
flowchart LR
    BCN["BCN / LeyChile API<br/>10 statutes"] --> Ingest["bcn_ingest.py<br/>7,102 articles"]
    Ingest --> Index["index.py<br/>Citation lookup, SQLite FTS5 BM25, local embeddings (RRF), cross-references"]
    Index --> MCP["chilean-legal-mcp<br/>8 local tools"]
    Dataset["Zero-PII Gold Datasets<br/>dev (24) · test (120) · hard_normative (36) · v2_expanded (72) · sprint2_multifuero (64)"] --> Runner["runner.py (Resumable)"]
    Index -->|"B1_rag / B_oracle"| Runner
    Index -->|"B2_tools (3 bounded tools)"| Runner
    Runner --> OMLX["Local OpenAI-Compatible Server<br/>(oMLX / vLLM / Ollama)"]
    Runner --> Metrics["metrics.py<br/>Stratified Bootstrap CI · Exact McNemar + Holm · Helped/Hurt"]
    Metrics --> Report["report.py + visualize.py<br/>Markdown + HTML Dashboard"]
```

### Taxonomy (12 Primary Civil Procedural Classes + 31 Fine-Grained Subclasses)
`demanda_declarativa` · `demanda_ejecutiva` · `gestion_preparatoria` · `medida_prejudicial_o_precautoria` · `contestacion_defensa_fondo` · `excepcion_dilatoria` · `oposicion_excepciones_ejecutivo` · `incidente_nulidad_procesal` · `incidente_termino_anormal` · `inhabilidad_o_competencia_organica` · `recurso_ordinario` · `recurso_extraordinario`

See [`docs/methodology.md`](docs/methodology.md) for full methodology, BCN HTML parsing details, and statistical design.

---

## Quickstart

### 1. Offline Verification (No GPU or Server Required)

CI runs 198 tests, verifies all four dataset builders, and regenerates the three frozen evaluation reports from stored predictions.

```bash
uv sync --locked --extra dev --extra mcp
uv run pytest -v

# Regenerate Markdown report, JSON metrics, and HTML dashboard from checked-in predictions
uv run legal-eval report results/hard-v1
uv run legal-eval report results/test-v1
uv run legal-eval report results/v2-expanded
```

### 2. Run Against Your Own Local OpenAI-Compatible Server (oMLX, vLLM, Ollama, LM Studio)
```bash
cp .env.example .env
export OMLX_BASE_URL="http://127.0.0.1:8000/v1"
export OMLX_API_KEY="your-local-api-key"

# (Optional) Refresh the ten-statute corpus from BCN / LeyChile
uv run legal-eval ingest --profile full

# Build local dense embeddings for the loaded corpus
uv run legal-eval build-embeddings --batch-size 16

# Verify plain chat, strict JSON Schema enforcement, and tool calling
uv run legal-eval preflight

# Run resumable evaluation (e.g. on v2_expanded.jsonl)
uv run legal-eval run \
  --run-id v2-run \
  --dataset data/dataset/v2_expanded.jsonl \
  --concurrency 3
```

---

## Repository Layout

```text
chilean-legal-eval/
├── configs/
│   ├── deadlines_catalog.yaml       # Verified deadlines and holiday rules
│   ├── models.yaml                  # Model matrix, reasoning policy, budgets
│   ├── statutes_catalog.yaml        # Coverage, statute metadata, and canonical references
│   ├── taxonomy.yaml                # Frozen v1.1 civil taxonomy
│   └── taxonomy_v2.yaml             # 16 primary classes, 41 subclasses, nine otrosíes
├── data/
│   ├── codes/
│   │   ├── corpus_articles.jsonl.gz # Compressed snapshot of 7,102 official BCN articles
│   │   └── manifest.json            # BCN idNorma provenance & SHA-256 hashes
│   └── dataset/
│       ├── dev.jsonl                # 24 calibration cases (12 standard / 12 borderline)
│       ├── test.jsonl               # 120 stratified cases (60 standard / 60 borderline)
│       ├── hard_normative.jsonl     # 36 strict-statutory challenge cases
│       ├── v2_expanded.jsonl        # 72 cataloged cases (24 borderline / 24 adversarial / 24 strict)
│       └── sprint2_multifuero.jsonl  # 64 synthetic filings in 32 citation pairs
├── docs/
│   ├── mcp-server.md                # Local MCP setup and tool reference
│   ├── methodology.md              # Anti-leakage design, BCN parsing, statistical tests
│   ├── sprint1-legal-spec.md        # Corpus and legal acceptance cases
│   └── sprint2-legal-spec.md        # Multi-petition, deadline, and PDF audit contract
├── results/
│   ├── v2-expanded/                 # 1,440 evals: 72 cataloged cases across 31 subclasses (v1.1 harness)
│   ├── hard-v1/                     # 720 evals: 4-arm A vs B1_rag vs B2_tools vs B_oracle
│   └── test-v1/                     # 1,200 evals: 120 stratified standard vs borderline (A vs B1_rag)
├── scripts/                         # Deterministic dataset builders & BCN cross-validators
├── src/legal_eval/                  # Corpus, deadline engine, PDF pipeline, MCP, evaluation and reports
└── tests/                           # Corpus, benchmarks, deadlines, MCP, and local PDF pipeline
```

## License

MIT — see [`LICENSE`](LICENSE). Statutory texts in `data/codes/corpus_articles.jsonl.gz` are public-domain Chilean legislation sourced from the Biblioteca del Congreso Nacional (BCN).
