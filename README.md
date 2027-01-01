# chilean-legal-eval

[![CI](https://github.com/ferando855/chilean-legal-eval/actions/workflows/ci.yml/badge.svg)](https://github.com/ferando855/chilean-legal-eval/actions/workflows/ci.yml)
[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

I started this project with a narrow empirical question: when local open-weight LLMs run on Apple Silicon (via **oMLX**) to classify Chilean court filings (*escritos judiciales*), how much does reading the actual text of the law change their answers?

Pulling on that thread turned a three-code benchmark into a local-first toolkit for Chilean legal work. Most of the interesting engineering lived in the edge cases that usually break legal AI prototypes: official BCN HTML that injects legislative footnotes right in the middle of Spanish words, active procedural rules that still point to repealed Civil Code articles (`CPC:680 N° 9` pointing to repealed `CC:945`), a single conflicting prompt sentence that silently stopped Gemma-4 from calling tools, and Chilean procedural deadlines where Saturdays count as business days under `CPC:66`.

Today the repository includes 3,360 published local-model evaluations, an audited 9,608-article snapshot of 21 official Chilean statutes from the *Biblioteca del Congreso Nacional* (BCN / LeyChile), a directed cross-reference graph, a deterministic citation verifier, an offline Chilean procedural deadlines engine, an eight-tool MCP server, a loopback-only PDF/OCR citation audit pipeline, and the 839-item **Chilean Judicial Benchmark v3.1** with six judicial tasks, including one built on generalized questions derived from Dirección del Trabajo rulings. The offline test suite checks the corpus, the datasets and the evaluators.

## How this project evolved

Each stage grew out of a concrete failure or gap exposed by the previous one:

| Stage | What changed | Why I built it |
|---|---|---|
| **v1.0 calibration** | 12-class civil taxonomy, BCN ingestion (`CC`, `CPC`, `COT`), `dev.jsonl` | Closed-book hit 100% on `dev` because subclass IDs accidentally leaked article numbers. I stripped every digit from the taxonomy and locked it with a unit test. |
| **v1.1 benchmark** | 4,163 collision-free BCN articles, `hard-v1`, `test-v1`, `v2-expanded` (3,360 total evals across 5 models) | Wanted statistically tested answers (stratified bootstrap CIs, exact McNemar + Holm-Bonferroni) on whether small 17-22 GB local models + retrieval beat a 104 GB model closed-book. |
| **10-statute graph & MCP** | 7,102 articles across 10 BCN statutes, 2,882 directed `article_refs` edges, `check_citations`, `chilean-legal-mcp` | Real filings cross between civil, commercial, water, lease, labor, and family law, and routinely cite repealed or partial provisions. Needed deterministic verification and reusable local tools. |
| **Multi-fuero, deadlines & local PDF** | Taxonomy v2.0 (16 classes, 41 subclasses, 9 *otrosíes*), 64-case paired citation-trap split, 18 BCN-verified deadlines, `analyze-pdf` | Real court filings bundle accessory petitions (*otrosíes*), arrive as PDFs or scans that cannot leave the host, and carry statutory deadlines where guessing a date is unacceptable. |
| **v3.1 judicial benchmark** | 21-statute corpus (9,608 articles), 46 deadlines, taxonomy v3 (18 classes, 38 subclasses), 839 frozen items across six tracks, generalized DT questions with a 2025-2026 temporal holdout | Classification alone had saturated (4 of 5 models at 100% L1 under `B2_tools`). A strong judicial benchmark also needs real rulings, citation auditing, multi-hop references, deadline computation with abstention, and scanned documents. |

---

## What the benchmarks showed

### Flagship run (`results/v2-expanded`: 72 cataloged cases × 5 models × 4 conditions = 1,440 evaluations)

Evaluated with the audited v1.1 harness (`4,163` collision-free BCN articles, 4-column FTS5 weights, `tool_result_max_chars=6000`, non-conflicting `B2_tools` user prompt, empty-completion retry, `--concurrency 2`) across all 12 classes and all 31 subclasses (`24 borderline`, `24 adversarial_distractor` with Civil Code distractors, `24 strict_normative`; 0 revoked gold articles):

![v2-expanded Benchmark Dashboard](results/v2-expanded/dashboard.png)

| Model (Size) | `A_closed` F1 / Sub | `B1_rag` F1 / Sub | `B2_tools` F1 / Sub (Calls) | `B_oracle` F1 / Sub | Δ Sub `A→B1` (`p` / `p_holm`) | Δ Sub `A→B2` (`p` / `p_holm`) | p50 `A → B1 → B2` |
|---|---:|---:|---:|---:|---:|---:|---:|
| `Inkling-2-Mini-oQ6e-mtp` (17.5 GB) | 98.6% / 90.3% | **100.0% / 98.6%** | **100.0% / 98.6%** (`1.53`) | 100.0% / 98.6% | +8.3 pp (`0.0312` / `0.0938`) | +8.3 pp (`0.0312` / `0.0938`) | 16.6s → 17.8s → **12.2s** |
| `Qwen3.8-27B-oQ4e-mtp` (17.1 GB) | 97.2% / 87.5% | 98.6% / **97.2%** | **100.0% / 98.6%** (`3.01`) | 98.6% / 98.6% | +9.7 pp (`0.0156` / `0.0625`) | **+11.1 pp** (`0.0078` / **`0.0391`**) | 7.2s → 14.9s → 23.6s |
| `Qwen3.8-Flash-Next-oQ4e-mtp` (103.9 GB) | 95.9% / 86.1% | 98.6% / **95.8%** | **100.0% / 98.6%** (`3.12`) | 98.6% / 95.8% | +9.7 pp (`0.0391` / `0.0938`) | **+12.5 pp** (`0.0117` / **`0.0469`**) | 9.0s → 24.3s → 39.0s |
| `Qwen3.6-35B-A3B-oQ6e-mtp` (29.7 GB) | 90.0% / 73.6% | 98.6% / **91.7%** | **100.0%** / 84.7% (`1.99`) | 97.2% / 91.7% | **+18.1 pp** (`0.0044` / **`0.0221`**) | +11.1 pp (`0.1153` / `0.2306`) | **3.3s → 3.6s → 4.9s** |
| `gemma-4-26B-A4B-it-oQ6e-mtp` (22.4 GB) | 94.4% / 80.6% | 97.2% / **91.7%** | **98.6%** / 88.9% (`1.21`) | 98.6% / 91.7% | +11.1 pp (`0.0768` / `0.0938`) | +8.3 pp (`0.1796` / `0.2306`) | **3.0s → 4.2s → 5.7s** |

Across all 1,440 evaluations (`100.0%` valid JSON Schema, `0` API errors, `100.0%` `B1_rag` Recall@5), every model gained between `+8.3` and `+18.1 pp` on Level-2 subclass accuracy, and 4 of 5 models hit `100.0%` Level-1 Macro-F1 under `B2_tools` (`gemma-4-26B-A4B` reached `98.6%`). Adding 24 adversarial Civil Code distractors did not break code-augmented inference: every model improved or held `100.0%` on `adversarial_distractor` (`gemma-4-26B`: `79.2% → 91.7%`; `Qwen3.6-35B`: `83.3% → 91.7%`; `Qwen3.8-27B`: `87.5% → 100.0%`; `Qwen3.8-Flash-Next`: `95.8% → 100.0%`; `Inkling-2-Mini`: `100.0% → 100.0%`).

Removing the conflicting "return only strict JSON" line from the `B2_tools` user prompt changed tool behavior immediately: `gemma-4-26B-A4B` went from `0.00` tool calls (`hard-v1`) to `1.21` calls (`98.6%` L1 / `88.9%` Subclase), and `Qwen3.6-35B-A3B` went from `0.42` to `1.99` calls (`100.0%` L1). Even so, on fast MoE models `B1_rag` still sits on the speed/quality frontier (`Qwen3.6-35B`: `91.7%` in `3.6s` vs `84.7%` in `4.9s`; `gemma-4-26B`: `91.7%` in `4.2s` vs `88.9%` in `5.7s`), while `B2_tools` matches or edges out `B1_rag` on `Qwen3.8-27B`, `Qwen3.8-Flash-Next`, and `Inkling-2-Mini` (`100.0%` L1 / `98.6%` Subclase).

Full artifacts: [`results/v2-expanded/report.md`](results/v2-expanded/report.md) · [`results/v2-expanded/dashboard.html`](results/v2-expanded/dashboard.html).

---

### Statutory challenge split (`results/hard-v1`: 5 local models × 4 conditions = 720 evaluations)

![Benchmark Dashboard](results/hard-v1/dashboard.png)

Four findings from `hard-v1` shaped the rest of the codebase:

1. **A 17-22 GB local model with statutory RAG beats a 104 GB model closed-book.** `Qwen3.8-Flash-Next` (103.9 GB) closed-book scored `91.5%` Macro-F1 / `77.8%` Level-2 subclass accuracy (`11.3s` p50). With deterministic hybrid RAG (`B1_rag`, Recall@5 = `95.8%`), `gemma-4-26B-A4B` (22.4 GB, 4.6× smaller) reached `94.3% / 86.1%` in `4.5s`, `Qwen3.8-27B` (17.1 GB, 6× smaller) reached `97.1% / 91.7%`, and `Inkling-2-Mini` (17.5 GB, 6× smaller) hit `100.0% / 100.0%` (`+25.0 pp` Level-2, exact McNemar `p = 0.0039`, Holm-Bonferroni `p_holm = 0.0196`).
2. **The real gap is fine-grained statutory precision (31 subclasses).** Closed-book models usually get the broad procedural family right, then miss 22% to 44% of specific statutory distinctions (`CPC:273 N° 5` prejudicial signature recognition vs `CPC:435` executive preparatory proceeding; `COT:195` *implicancia* vs `COT:196` *recusación*; `CPC:303/304` dilatory vs `CPC:464` executive opposition vs `CPC:310` anomalous defense). On `H04-01` (`CPC:273 N° 5`), all 5 models failed closed-book by confusing it with `CPC:435`; reading the official BCN text fixed `Inkling-2-Mini` and `Qwen3.8-27B` on the spot. Across the 5-model `A_closed → B1_rag` family, 4 of 5 models were significant at nominal `p < 0.05` and 2 survived Holm-Bonferroni (`Inkling-2-Mini p_holm = 0.0196`, `Qwen3.8-27B p_holm = 0.0469`).
3. **Deterministic RAG beat agentic tool-calling on non-thinking local models.** Even after passing an explicit tool-calling preflight check, `gemma-4-26B-A4B` made `0.00` tool calls per case under `tool_choice="auto"` and dropped `-2.6 pp` in Macro-F1 relative to closed-book (`85.5%` vs `88.2%`), while `B1_rag` lifted it to `94.3% / 86.1%` for `+1.4s` p50 latency. `Qwen3.6-35B-A3B` under-called tools (`0.42` calls/case, Recall `16.7%`) and lost `-22.2 pp` (`8/36`) in subclass accuracy vs `B1_rag`. Reasoning models used tools well: `Inkling-2-Mini` (`1.86` calls/case → `100.0% / 100.0%` in `13.5s`) and `Qwen3.8-27B` (`3.39` calls/case → `97.2%` subclass accuracy vs `A_closed` `p = 0.0034`, at `32.3s` p50 due to multi-round over-calling).
4. **Reading the statute occasionally hurt accuracy (*Hurt* cases).** On `CPC:304` (*excepciones mixtas*), reading that *cosa juzgada* and *transacción* can be reserved for final judgment pulled `gemma-4-26B` (RAG) and `Qwen3.8-27B` (Tools) away from `excepcion_dilatoria` toward `contestacion_defensa_fondo/excepcion_anomala`. On `CPC:438 N° 2` (pre-execution asset valuation), seeing art. 438 inside the Executive Proceeding title nudged `Qwen3.8-27B` from `gestion_preparatoria` to `demanda_ejecutiva`.

| Model (Size) | `A_closed` F1 / Sub | `B1_rag` F1 / Sub | `B2_tools` F1 / Sub (Calls) | `B_oracle` F1 / Sub | Δ Sub `A→B1` (`p` / `p_holm`) | Schema OK | p50 `A → B1 → B2` |
|---|---:|---:|---:|---:|---:|---:|---:|
| `Inkling-2-Mini-oQ6e-mtp` (17.5 GB) | 88.5% / 75.0% | **100.0% / 100.0%** | **100.0% / 100.0%** (`1.86`) | 100.0% / 100.0% | **+25.0 pp** (`0.0039` / **`0.0196`**) | 100.0% | 15.5s → 13.0s → 13.5s |
| `Qwen3.8-27B-oQ4e-mtp` (17.1 GB) | 85.2% / 66.7% | **97.1% / 91.7%** | **97.1% / 97.2%** (`3.39`) | 97.1% / 91.7% | **+25.0 pp** (`0.0117` / **`0.0469`**) | 100.0% | 5.3s → 8.1s → 32.3s |
| `gemma-4-26B-A4B-it-oQ6e-mtp` (22.4 GB) | 88.2% / 63.9% | **94.3% / 86.1%** | 85.5% / 58.3% (`0.00`) | 97.1% / 88.9% | +22.2 pp (`0.0386` / `0.0771`) | 100.0% | **3.1s → 4.5s → 4.1s** |
| `Qwen3.6-35B-A3B-oQ6e-mtp` (29.7 GB) | 78.2% / 55.6% | **94.3% / 80.6%** | 88.0% / 58.3% (`0.42`) | 94.3% / 80.6% | +25.0 pp (`0.0225` / `0.0674`) | 97.2–100% | 3.0s → 9.8s → 18.5s |
| `Qwen3.8-Flash-Next-oQ4e-mtp` (103.9 GB) | 91.5% / 77.8% | **97.1% / 86.1%** | **97.1% / 88.9%** (`2.67`) | 97.1% / 86.1% | +8.3 pp (`0.5078` / `0.5078`) | 100.0% | 11.3s → 15.0s → 33.8s |

100.0% of cited articles existed in the BCN index (`0.0%` non-existent UIDs; existence only, not currency or doctrinal fit). `results/hard-v1/preflight.json` recorded `schema_warning=null` on all 5 models. `B1_rag` chat latency excludes precomputed query embedding and retrieval overhead, while `B2_tools` includes full tool-loop wall time. Full report: [`results/hard-v1/report.md`](results/hard-v1/report.md) · [`results/hard-v1/dashboard.html`](results/hard-v1/dashboard.html).

---

### Stratified test split (`results/test-v1`: N = 120 standard vs borderline × 5 models = 1,200 evaluations)

To check whether injecting statutory text adds noise on routine courtroom filings (60 standard + 60 borderline), I evaluated all 5 local models on `data/dataset/test.jsonl` comparing `A_closed` vs `B1_rag` (`Recall@5 = 86.4%`):

![Stratified Test Dashboard](results/test-v1/dashboard.png)

| Model | `A_closed` F1 / Subclase | `B1_rag` F1 / Subclase | Standard L1 (`A → B1`) | Δ Subclase `A→B1` (`p` / `p_holm`) | Schema OK (`B1`) | p50 (`A → B1`) |
|---|---:|---:|---:|---:|---:|---:|
| `Inkling-2-Mini-oQ6e-mtp` | 100.0% / 91.7% | **100.0% / 98.3%** | 100% → 100% | **+6.7 pp** (`0.0078` / **`0.0312`**) | 100.0% | 17.3s → **10.6s** |
| `Qwen3.6-35B-A3B-oQ6e-mtp` | 96.6% / 87.5% | **99.2% / 95.8%** | 100% → 100% | **+8.3 pp** (`0.0020` / **`0.0097`**) | 99.2% | 3.1s → 4.4s |
| `Qwen3.8-27B-oQ4e-mtp` | 100.0% / 93.3% | **100.0% / 96.7%** | 100% → 100% | +3.3 pp (`0.2891` / `0.5781`) | 100.0% | 16.3s → 39.3s |
| `gemma-4-26B-A4B-it-oQ6e-mtp` | 98.3% / 89.2% | 97.7% / **95.0%** | 100% → 100% | +5.8 pp (`0.0923` / `0.2769`) | 97.5%* | 3.2s → 4.8s |
| `Qwen3.8-Flash-Next-oQ4e-mtp` | 99.2% / 92.5% | 99.2% / **94.2%** | 100% → 100% | +1.7 pp (`0.7539` / `0.7539`) | 100.0% | 4.7s → 8.2s |

Adding official BCN articles caused zero Level-1 regressions on standard filings (`100% → 100%` across all 5 models; at Level-2 Standard, `Qwen3.8-Flash-Next` moved from `58/60` to `57/60` on `C04-S04`/`C08-S03`) and delivered Holm-significant Level-2 gains on `Qwen3.6-35B` (`+8.3 pp`, `p_holm = 0.0097`) and `Inkling-2-Mini` (`+6.7 pp`, `p_holm = 0.0312`). On `Inkling-2-Mini`, median latency actually dropped 39% under RAG (`17.3s → 10.6s`), likely because reading the article directly shortened internal reasoning.

*The 3 Level-1 drops on `gemma-4-26B-A4B` in `B1_rag` (`C07-B03`, `C07-B04`, `C07-B05`) were operational empty completions (`completion_tokens=0`, `prompt_tokens=0`, `finish_reason=None`) under concurrency on long `CPC:464` prompts, which led directly to adding schema checks and bounded retries in v1.1. Across all `2,580` citations in `test-v1`, `0.0%` referenced non-existent UIDs. Full report: [`results/test-v1/report.md`](results/test-v1/report.md).

---

## What is inside the toolkit

### 21-statute BCN corpus, cross-reference graph, and citation verifier

The corpus expands beyond the original `CC` / `CPC` / `COT` trio to 21 official statutes from BCN / LeyChile, including the Constitution, the Criminal and Criminal Procedure Codes, consumer, insolvency, administrative-procedure, tax and family statutes: **9,608 articles** (8,714 `vigente`, 823 `derogado`, 71 `parcialmente_derogado`) stored as [compressed JSON Lines](data/codes/corpus_articles.jsonl.gz). Loading enforces an exact SHA-256 and article-count match against [the manifest](data/codes/manifest.json).

On top of the corpus sits a directed SQLite graph (`article_refs`, **5,228 edges**, 4,916 of them literal references, with **91 of 91 canonical cross-reference pairs** verified) and a deterministic verifier, `check_citations(text)`. It classifies every mention into `valid_vigente`, `derogado`, `parcialmente_derogado`, `not_found`, or `ambiguous_code`, separates historical *Código de Comercio* Libro IV articles from active Book I articles, catches repealed *incisos* (including editorial-note derogations), refuses to certify unverified subdivisions on repealed stubs, and marks excluded transitory provisions as `not_found` with an explicit coverage warning. Mentions of decrees and *DFL* ("artículo 3° del decreto con fuerza de ley N° 251") are treated as external bodies instead of being resolved to an article of the surrounding code.

### Local MCP server (`chilean-legal-mcp`)

The corpus, graph, citation verifier, and procedural deadline engine are exposed as an eight-tool local MCP server over `stdio` or localhost Streamable HTTP (`127.0.0.1:8765/mcp`). Responses are capped at 32 KiB with explicit truncation markers, input arguments are bounded, and internal exceptions are sanitized so local paths and tracebacks never cross the wire.

Install the optional extra with `uv sync --extra mcp`. See [`docs/mcp-server.md`](docs/mcp-server.md) for client configuration and tool schemas.

### Cross-fuero and multi-petition evaluation (`taxonomy_v2.yaml` & `sprint2_multifuero.jsonl`)

Real filings rarely contain one isolated request. [Taxonomy v2.0](configs/taxonomy_v2.yaml) preserves the 12 civil classes and 31 subclasses from [frozen v1.1](configs/taxonomy.yaml), then adds four cross-fuero classes (urban lease *monitorio*, labor, family, and electronic appearance) and nine types of accessory petitions (*otrosíes*) for 16 principal classes and 41 subclasses in total. Like v1.1, its definitions contain zero article numbers.

The sealed multi-fuero split ([`data/dataset/sprint2_multifuero.jsonl`](data/dataset/sprint2_multifuero.jsonl)) contains 64 synthetic filings across eight balanced classes arranged in 32 control/trap pairs, where each pair keeps the facts, principal petition, and *otrosíes* identical and swaps a single citation. Reports track principal and subclass accuracy, set agreement for *otrosíes*, macro-F1 by taxonomic *fuero* and effective court jurisdiction, and signed trap-minus-control deltas. Full contract: [`docs/sprint2-legal-spec.md`](docs/sprint2-legal-spec.md).

```bash
uv run legal-eval run --run-id sprint2-multifuero \
  --taxonomy configs/taxonomy_v2.yaml \
  --dataset data/dataset/sprint2_multifuero.jsonl
```

### Chilean Judicial Benchmark v3.1 (`data/v3/`)

The v3.1 suite has **839 items** across six tracks, frozen by SHA-256 in [`data/v3/manifest.json`](data/v3/manifest.json) and rebuilt byte for byte from fixed seeds. It leaves the v1, v2 and Sprint 2 splits untouched (corpus drift in their gold labels is recorded in [`data/dataset/errata.yaml`](data/dataset/errata.yaml) and applied in memory only).

| Track | N | Task |
|---|---:|---|
| A | 228 | Classify long cross-fuero filings (taxonomy v3: 18 classes, 38 subclasses, nine *fueros*); 41.7% cite no article at all. |
| B | 166 | Predict outcome, subject and decisive laws/articles from generalized questions derived from Dirección del Trabajo rulings. The 2025–2026 holdout has 59 items. |
| C | 240 | Audit citations in 120 control/trap pairs: repealed, non-existent, partially repealed, ambiguous code, historical CPC numbering, non-existent *inciso*. |
| D | 88 | Follow two-hop express references, cross-statute references, and supplementary-law rules. |
| E | 75 | Compute 46 deadlines exactly and abstain with `needs_review` on 29 cases that require facts the filing does not give. |
| F | 42 | Classify filings delivered as native PDF, clean scan, and degraded scan (WER baseline included). |

**Privacy and comparability.** Earlier releases included identifying details despite automatic redaction. Track B now ships rewritten questions, internal keys and selected labels. The original documents, case links, dates, signatures and reviewer notes are excluded. The 166 questions retain 77 outcome labels and 106 subject labels with agreement between the original rule-based pass and an independent LLM pass. These passes evaluated the original rulings. The shorter prompts may omit decisive facts, and matching against external sources may still be possible. Use a new run ID and report v3.1 separately from v3.0. See the [selection and scoring limits](docs/v3-benchmark-spec.md#track-b) before interpreting results.

```bash
uv run python scripts/check_release.py                  # DT data, derived files and local paths
uv run python scripts/build_v3_suite.py --check            # files on disk match the frozen manifest
uv run python scripts/audit_datasets.py --suite v3 --strict # 0 critical findings, 0 cross-split near-duplicates
uv run legal-eval run --dataset data/v3/track_a_classification.jsonl --taxonomy configs/taxonomy_v3.yaml
uv run legal-eval v3-run --tracks B C D E F --conditions A_closed B1_rag
```

The B–F evaluator validates each answer against the requested JSON Schema. Missing answers earn zero credit, including on clean citations and calculable deadlines. The report includes scored sample sizes by temporal split and OCR variant. Resume with the same `--run-id` and settings.

Full contract, sources, and review log: [`docs/v3-benchmark-spec.md`](docs/v3-benchmark-spec.md) (Spanish) · audits: [`docs/data-audit-v2.md`](docs/data-audit-v2.md), [`results/audit/v3.md`](results/audit/v3.md).

### Offline Chilean procedural deadlines (`legal-eval deadline`)

Calculating a Chilean procedural deadline by hand or with a generic LLM is error-prone: judicial business days run Monday to Saturday under `CPC:66` and `C_TRAB:435`, holiday shifts follow Ley 19.668 and Ley 20.299, and *Día Nacional de los Pueblos Indígenas* tracks the winter solstice in Santiago (Ley 21.357).

The offline engine computes 46 BCN-verified deadlines across calendar days, Monday-to-Saturday judicial business days, Monday-to-Friday administrative business days (Ley 19.880, tax code), months, and years using a 2024-2030 national calendar. Its catalog is verified against a pinned SHA-256 digest before returning a date, and cases that depend on unverified facts (such as *tabla de emplazamiento*, administrative suspension under `C_TRAB:168`, or `LEY_19968:58`) fail closed with `needs_review` and a null due date. Confirm the effective trigger and any extraordinary or territorial holidays before relying on a date. Both `list_deadlines` and `calculate_deadline` are also exposed through `chilean-legal-mcp`. [Catalog](configs/deadlines_catalog.yaml) · [MCP setup](docs/mcp-server.md)

```bash
uv run legal-eval deadline list --fuero civil --code CPC
uv run legal-eval deadline calc cpc_contestacion_ordinario --start 2026-03-30 --json
```

That example returns `2026-04-22` under the ordinary nationwide calendar, along with every skipped Sunday/holiday and its statutory source.

### Local-only PDF and OCR citation audit (`legal-eval analyze-pdf`)

```bash
# Native text extraction and deterministic citation audit (fully offline)
uv run legal-eval analyze-pdf escrito.pdf --out analisis.json

# Force local OCR on all pages and run opt-in classification on localhost
uv run legal-eval analyze-pdf escrito.pdf --force-ocr --ocr-model GLM-OCR \
  --classify --model local-model --base-url http://127.0.0.1:8000/v1 --out analisis.json
```

Native extraction uses `pypdf`. Empty pages, pages below 20 alphanumeric characters, or pages exceeding 2% Unicode replacement characters fall back to OCR via Poppler's `pdftoppm` (or `pypdfium2` + Pillow) and a local OpenAI-compatible VLM server ([GLM-OCR reference](https://huggingface.co/zai-org/GLM-OCR#prompt-limited)). Both OCR and optional classification accept only HTTP or HTTPS loopback endpoints (`127.0.0.1`, `localhost`, `::1`), rejecting external hosts before sending a single request so page images and transcripts stay on the machine.

When OCR runs on a page that already had native text, the pipeline checks for critical polarity or citation conflicts (like `"No procede."` turning into `"Procede."` or `"Art. 945 del CC."` losing its article number) and flags `needs_review` instead of classifying silently. Output JSON contains the transcription, page offsets, citation audit, optional one-hop cross-references, and candidate deadlines with their legal triggers (never inventing a due date without a verified trigger). Defaults cap processing at 25 MiB, 50 pages, 4 million pixels per rendered page, and 120 seconds. Because the JSON includes the transcript, store it with the same access controls as the source PDF.

---

## Things that broke and what I fixed

Keeping an honest record of what broke along the way mattered more to me than polishing away the rough edges:

- **Prompt leakage during `dev` calibration (v1.0 → v1.1).** Early `A_closed` runs hit 100% accuracy because subclass IDs and descriptions included article numbers (`CPC art. 303`, `otra_464`). I removed every digit from `taxonomy.yaml` and `taxonomy_v2.yaml` and added a unit test that fails CI if any article number creeps back into closed-book prompts.
- **BCN mid-word footnotes and colliding identifiers.** LeyChile inserts `<span class="n">` modification notes right inside words (`Deroga<span class="n">...</span>do.`) and repeats numbers across hyphenated, lettered, and Book IV articles (`CC:1792-8`, `COT:323 bis A`, `C_COM:libro-iv/1`, `LEY_19968:102 a`). Fixing the HTML cleaner, unifying normalization, and adding fail-closed `id_parte` checks recovered 39 colliding articles in v1.1 and verified round-trip lookup across all 7,102 UIDs (9,608 after the v3.1 expansion).
- **Silent tool-calling refusal and concurrency empty completions.** `gemma-4-26B` made zero tool calls in `hard-v1` because the user prompt contradicted `tool_choice="auto"`, and long `CPC:464` prompts triggered occasional 0-token completions under concurrency. Separating the tool-loop prompt, raising `tool_result_max_chars` to `6,000` (so 18-numeral articles like `COT:196` and `CPC:464` are never truncated), and adding schema-checked retries fixed both.
- **Frozen `v1` dataset errata.** After an independent legal audit of `v1`, four doctrinal quirks surfaced in the original splits: `H01-03`/`C01-B06` cite repealed `CC:945` (now `C_AGUAS:56`), `C03-S06` maps to `CPC:438 N° 3` rather than N° 2 (and `H03-03`/`C03-B05` cite `CPC:439` without a partly liquid debt), `C11-B04`/`H11-02` direct `CPC:201 inc. 2°` reconsideration to a *Juzgado Civil* instead of the *Corte de Apelaciones*, and `C01-B02`/`C07-B02` pair a promissory note with `CC:2515` instead of `LEY_18092:98/107`. Rather than quietly mutating published v1 numbers, I kept `dev`/`test`/`hard_normative` frozen and addressed every one in `v2_expanded` (72 cases) and `sprint2_multifuero` (64 cases).

---

## Architecture

```mermaid
flowchart LR
    BCN["BCN / LeyChile API<br/>21 statutes"] --> Ingest["bcn_ingest.py<br/>9,608 articles"]
    Ingest --> Index["index.py + graph.py<br/>Citations, SQLite FTS5 BM25, RRF, 5,228 cross-refs"]
    Index --> MCP["chilean-legal-mcp<br/>8 local tools"]
    Deadlines["deadlines.py<br/>46 BCN terms + 2024-2030 holidays"] --> MCP
    Index --> PDF["ocr_pipeline.py<br/>Loopback PDF / OCR citation audit"]
    Deadlines --> PDF
    Dataset["Benchmark datasets<br/>dev (24) · test (120) · hard_normative (36) · v2_expanded (72) · sprint2_multifuero (64) · v3 (839)"] --> Runner["runner.py (Resumable)"]
    Index -->|"B1_rag / B1_graph_rag / B_oracle"| Runner
    Index -->|"B2_tools (3 tools; 7 with citation, graph and deadline tools)"| Runner
    Runner --> OMLX["Local OpenAI-Compatible Server<br/>(oMLX / vLLM / Ollama)"]
    Runner --> Metrics["metrics.py<br/>Stratified Bootstrap CI · Exact McNemar + Holm · Otrosíes & Traps"]
    Metrics --> Report["report.py + visualize.py<br/>Markdown + HTML Dashboard"]
```

Detailed design notes live in [`docs/methodology.md`](docs/methodology.md), [`docs/sprint1-legal-spec.md`](docs/sprint1-legal-spec.md), [`docs/sprint2-legal-spec.md`](docs/sprint2-legal-spec.md), and [`docs/v3-benchmark-spec.md`](docs/v3-benchmark-spec.md).

---

## Quickstart

### 1. Offline verification (no GPU or server required)

CI runs the tests, validates the four legacy dataset builders against the BCN snapshot, checks the frozen v3 manifest, audits all splits together and regenerates the three published evaluation reports from stored predictions.

```bash
uv sync --locked --extra dev --extra mcp
uv run pytest -v

# Regenerate Markdown report, JSON metrics, and HTML dashboard from checked-in predictions
uv run legal-eval report results/hard-v1
uv run legal-eval report results/test-v1
uv run legal-eval report results/v2-expanded
```

### 2. Run against a local OpenAI-compatible server (oMLX, vLLM, Ollama, LM Studio)

```bash
cp .env.example .env
export OMLX_BASE_URL="http://127.0.0.1:8000/v1"
export OMLX_API_KEY="your-local-api-key"

# Optional: refresh the 21-statute snapshot directly from BCN / LeyChile
uv run legal-eval ingest --profile full

# Build local dense embeddings for the active corpus
uv run legal-eval build-embeddings --batch-size 16

# Verify plain chat, strict JSON Schema enforcement, and tool calling
uv run legal-eval preflight

# Run a resumable evaluation (for example on v2_expanded.jsonl)
uv run legal-eval run \
  --run-id v2-run \
  --dataset data/dataset/v2_expanded.jsonl \
  --concurrency 3
```

---

## Repository layout

```text
chilean-legal-eval/
├── configs/
│   ├── deadlines_catalog.yaml       # 46 BCN-verified deadlines and Chilean holiday rules
│   ├── models.yaml                  # Local model matrix, reasoning policy, token budgets
│   ├── statutes_catalog.yaml        # 21-statute metadata, aliases, sentinels, 91 canonical refs
│   ├── taxonomy.yaml                # Frozen v1.1 civil taxonomy (12 classes, 31 subclasses)
│   ├── taxonomy_v2.yaml             # Cross-fuero v2.0 taxonomy (16 classes, 41 subclasses, 9 otrosíes)
│   └── taxonomy_v3.yaml             # v3.0 taxonomy (18 classes, 38 subclasses, digit-free)
├── data/
│   ├── codes/
│   │   ├── corpus_articles.jsonl.gz # Compressed snapshot of 9,608 official BCN articles
│   │   └── manifest.json            # BCN idNorma provenance and SHA-256 verification hashes
│   ├── dataset/
│   │   ├── dev.jsonl                # 24 calibration cases (12 standard / 12 borderline)
│   │   ├── test.jsonl               # 120 stratified cases (60 standard / 60 borderline)
│   │   ├── hard_normative.jsonl     # 36 strict-statutory challenge cases
│   │   ├── v2_expanded.jsonl        # 72 cataloged cases (24 borderline / 24 adversarial / 24 strict)
│   │   ├── sprint2_multifuero.jsonl # 64 synthetic filings in 32 control/trap citation pairs
│   │   └── errata.yaml              # Corpus-drift errata for frozen splits (applied in memory)
│   ├── real/dt/                     # Generalized DT questions and minimized labels
│   └── v3/                          # 839-item v3.1 suite (six tracks, PDFs) + frozen manifest
├── docs/
│   ├── data-audit-v2.md             # Deterministic audit of the 316 legacy cases
│   ├── mcp-server.md                # Local MCP server setup and 8-tool reference
│   ├── methodology.md               # Anti-leakage design, BCN HTML parsing, statistical tests
│   ├── sprint1-legal-spec.md        # 10-statute corpus, citation verifier, and graph contract
│   ├── sprint2-legal-spec.md        # Multi-petition, deadlines, and local PDF/OCR contract
│   └── v3-benchmark-spec.md         # v3.1 tracks, real-data sources, anonymization, review log
├── results/
│   ├── audit/                       # Dataset audits (legacy, v3, combined)
│   ├── v3/                          # Track F extraction baseline
│   ├── v2-expanded/                 # 1,440 evals: 72 cataloged cases across 31 subclasses
│   ├── hard-v1/                     # 720 evals: 4-arm A vs B1_rag vs B2_tools vs B_oracle
│   └── test-v1/                     # 1,200 evals: 120 stratified standard vs borderline
├── scripts/                         # Deterministic dataset builders and BCN cross-validators
├── src/legal_eval/                  # Corpus, graph, deadlines, PDF/OCR, MCP, eval, and reports
└── tests/                           # Automated tests (corpus, benchmarks, deadlines, MCP, PDF, v3)
```

## License

MIT — see [`LICENSE`](LICENSE). Statutory texts in `data/codes/corpus_articles.jsonl.gz` are public-domain Chilean legislation sourced from the *Biblioteca del Congreso Nacional* (BCN). Questions in `data/real/dt/` are derived from administrative acts of the [Dirección del Trabajo](https://www.dt.gob.cl/). Attribution is institutional. No open license for the underlying rulings is implied.
