"""Shared statute metadata and canonical cross-references."""

from importlib.resources import files

import yaml

_CATALOG = yaml.safe_load(
    files("legal_eval").joinpath("data", "statutes_catalog.yaml").read_text(encoding="utf-8")
)
STATUTES = {row["code"]: row for row in _CATALOG["statutes"]}
CANONICAL_REFS = _CATALOG["canonical_cross_refs"]
