# Experimental Methodology & Anti-Leakage Design

## 1. Research Question

When classifying Chilean civil judicial filings (*escritos judiciales civiles*) using local Apple Silicon models served via **oMLX**, how much does granting access to the official text of Chile's core statutory codes—the **Código Civil (CC)**, **Código de Procedimiento Civil (CPC)**, and **Código Orgánico de Tribunales (COT)**—improve or degrade classification quality and latency?

Specifically, we isolate four experimental arms on identical examples and identical sampling parameters (`temperature=0.0`, `seed=42`, explicit `max_tokens`):

1. **`A_closed` (Closed-book baseline):** Filing text + conceptual 12-class taxonomy + strict JSON Schema. Zero statutory lookup.
2. **`B1_rag` (Deterministic Hybrid RAG):** Regex-based Chilean legal citation extraction (`art. 464 N° 7 CPC`, `inciso final`, anaphora `"del mismo Código"`) fused via Reciprocal Rank Fusion (RRF) with SQLite FTS5 BM25 and local dense embeddings (`embeddinggemma-2-oQ4e`), injecting top-5 articles under a 7,000-char cap.
3. **`B2_tools` (Agentic Tool-calling):** The model decides whether and what to look up via three bounded local tools (`get_article`, `search_code`, `get_neighbor_articles`, max 3 rounds, 2,800 chars/result), followed by a single schema-enforced finalization turn if needed.
4. **`B_oracle` (Upper-bound Ablation):** Injects the exact `gold_articles` for each case to separate **retrieval failures** from **legal reading/reasoning failures**.

Since v3.0 the harness also offers **`B1_graph_rag`** (the hybrid `B1_rag` hits plus up to three articles they reference one hop away in the cross-reference graph) and, with multi-petition taxonomies, extends `B2_tools` with `check_citations`, `get_cross_references`, `list_deadlines` and `calculate_deadline`. The published v1.1 runs used only the four arms above.

---

## 2. Anti-Leakage Hygiene (Lesson from Dev Calibration)

During initial calibration on `dev.jsonl`, Condition A (`A_closed`) hit 100% accuracy because our v1.0 taxonomy descriptions and subclass IDs inadvertently listed statutory article numbers (`CPC art. 303`, `otra_464`, `COT art. 195`). That turned the closed-book system prompt into an article-to-class cheat sheet.

In v1.1 (used for all published runs):
- **Zero article numbers** appear in `configs/taxonomy.yaml`, subclass IDs, or the system prompt.
- Class definitions are strictly conceptual, forcing `A_closed` to rely purely on parametric legal knowledge while `B1_rag` and `B2_tools` retrieve the actual statutory text from the official BCN snapshot.

---

## 3. Official BCN / LeyChile Ingestion

> **Corpus note.** This section describes the v1.1 three-code snapshot used by the published `hard-v1`, `test-v1` and `v2-expanded` runs. The current corpus (v2.0, used by Sprint 2 and v3.0) has 21 statutes and 9,608 articles; see [`v3-benchmark-spec.md`](v3-benchmark-spec.md) and [`data/codes/manifest.json`](../data/codes/manifest.json).

All 4,124 statutory articles are ingested directly from Chile's **Biblioteca del Congreso Nacional (BCN)** public JSON API (`nuevo.leychile.cl/servicios/Navegar/get_norma_json`):

| Code | Official Norm | BCN `idNorma` | Extracted Articles |
|---|---|---:|---:|
| **CC** | Código Civil (DFL 1, 2000 — filtered strictly to Art. 2° CC block) | `172986` | 2,529 |
| **CPC** | Código de Procedimiento Civil (Ley 1552) | `22740` | 932 |
| **COT** | Código Orgánico de Tribunales (Ley 7421) | `25563` | 663 |
| **Total** | | | **4,124** |

### HTML Parsing Edge Case Handled
BCN injects inline legislative modification notes (`<span class="n">...</span>`) **mid-word** (e.g., `Deroga<span class="n">LEY 19665...</span>do.`). Naive tag-stripping corrupts Spanish legal tokens. `bcn_ingest.py` explicitly decomposes all `span.n` nodes via `BeautifulSoup`/`lxml` prior to paragraph extraction and verifies 45 landmark articles plus full SHA-256 provenance in `data/codes/manifest.json`.

---

## 4. Dataset Design (180 Synthetic Zero-PII Filings)

All filings are 100% synthetic with fictional parties, roles, and addresses (zero PII), authored in authentic Chilean civil court style (*S.J.L. en lo Civil*, *Iltma. Corte de Apelaciones*, *Excma. Corte Suprema*, *EN LO PRINCIPAL / OTROSÍ / POR TANTO*). Every `gold_articles` UID is programmatically validated against the ingested BCN corpus.

- **`dev.jsonl` (24 cases):** 2 per class (12 standard, 12 borderline) for prompt/retriever calibration.
- **`test.jsonl` (120 cases):** 10 per class (60 standard, 60 borderline) stratified across standard courtroom filings and realistic confusable pairs (e.g. `CPC:273 N° 5` vs `CPC:435`; `COT:195` vs `COT:196`; `CPC:303` vs `CPC:464` vs `CPC:310`; `CC:1682–1684` vs `CPC:83`; `CPC:680 N° 7 + CC:2515` vs `CPC:434`).
- **`hard_normative.jsonl` (36 cases):** 3 per class with neutral sumas (*"Presentación judicial"*) and terse statutory citations where accurate fine-grained classification genuinely requires knowing or looking up the exact article text.

---

## 5. Evaluation Metrics & Statistical Testing

- **Level-1 Macro-F1** with **95% bootstrap confidence intervals** (2,000 resamples, fixed seed).
- **Level-2 Fine-grained Subclass Accuracy** (joint exact match of both `label` and `sublabel`).
- **Exact two-sided paired McNemar tests** (`scipy.stats.binomtest`) comparing `A_closed` vs `B1_rag`, `B2_tools`, and `B_oracle` on both Level-1 and Level-2 accuracy, decomposing every flip into **Helped** (`A✗ → B✓`) and **Hurt** (`A✓ → B✗`).
- **Operational & Grounding Telemetry:** JSON Schema validity rate, HTTP `Warning` header inspection (confirming true grammar-constrained decoding vs prompt fallback), citation hallucination rate against the 4,124-article BCN corpus, retriever Recall@5, tool-call counts, p50/p95 latency, and median decode tokens/s.
