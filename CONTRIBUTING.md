# Contributing

Contributions that improve dataset coverage, retrieval quality, additional Chilean statutory codes (e.g., *Código del Trabajo*, *Código Procesal Penal*, *Ley 18.101*), or evaluations of new local models are welcome.

## Development Setup

```bash
uv sync --extra dev
uv run pytest -v
```

## Adding New Gold Cases

1. Never include real personal data (RUTs, real names, real court roles, or non-public filings).
2. Add synthetic filings in `scripts/dataset_cases_part1.py`, `scripts/dataset_cases_part2.py`, or a new split builder.
3. Ensure every `gold_articles` UID exists in `data/codes/corpus_articles.jsonl` and every `gold_label`/`gold_sublabel` matches `configs/taxonomy.yaml`.
4. Run validation and tests:
   ```bash
   uv run python scripts/build_gold_dataset.py
   uv run python scripts/build_hard_normative.py
   uv run pytest -v
   ```
