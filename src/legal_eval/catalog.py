"""Shared statutory metadata and catalogs packaged with legal-eval."""

from copy import deepcopy
from hashlib import sha256
from importlib.resources import files
from pathlib import Path

import yaml


def _catalog_bytes(name: str) -> bytes:
    try:
        return files("legal_eval").joinpath("data", name).read_bytes()
    except FileNotFoundError:
        return (Path(__file__).resolve().parents[2] / "configs" / name).read_bytes()


_CATALOG = yaml.safe_load(_catalog_bytes("statutes_catalog.yaml"))
STATUTES = {row["code"]: row for row in _CATALOG["statutes"]}
CANONICAL_REFS = _CATALOG["canonical_cross_refs"]

APPROVED_DEADLINES_CATALOG_SHA256 = "a9b3cf8b186c3dc40717497abe270e00279dca199ef08ed0c163a772e7ae0e9a"
try:
    _DEADLINES_BYTES = _catalog_bytes("deadlines_catalog.yaml")
except OSError:
    _DEADLINES_BYTES = b""
DEADLINES_CATALOG_SHA256 = sha256(_DEADLINES_BYTES).hexdigest()
_APPROVED_DEADLINES_CATALOG = (
    yaml.safe_load(_DEADLINES_BYTES) if DEADLINES_CATALOG_SHA256 == APPROVED_DEADLINES_CATALOG_SHA256 else {}
)
DEADLINES_CATALOG = deepcopy(_APPROVED_DEADLINES_CATALOG)


def verify_deadlines_catalog() -> bool:
    """Verify both the loaded bytes and the parsed catalog used by callers."""
    return (
        sha256(_DEADLINES_BYTES).hexdigest() == APPROVED_DEADLINES_CATALOG_SHA256
        and bool(_APPROVED_DEADLINES_CATALOG)
        and DEADLINES_CATALOG == _APPROVED_DEADLINES_CATALOG
    )
