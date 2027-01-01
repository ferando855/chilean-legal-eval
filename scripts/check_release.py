"""Check the public DT projection and portable paths, without printing matched data."""

from __future__ import annotations

import gzip
import hashlib
import json
import re
import subprocess
from pathlib import Path

from legal_eval.dt_release import APPROVED, load_release
from legal_eval.paths import LOCAL_PATH_RE, ROOT

DT = Path("data/real/dt")
TRACK = Path("data/v3/track_b_real_rulings.jsonl")
# Independent of the redactor. Check the complete serialized rows, including annotation fields.
FORBIDDEN = re.compile(
    r"\d[\d.]{6,}\s*[-‐‑–—−]\s*[\dk]|\b(?:r\.?i\.?t|rol|causa|expediente)\b.{0,20}\d|"
    r"\d{1,4}[./-]\d{1,2}[./-]\d{2,4}|@|w3-article|https?://(?!www\.dt\.gob\.cl/\x22)|"
    r"\b(?:domicili[oa](?=\s+en|:)|avenida|calle|pasaje|firmad[oa]|saluda|distribución(?=\s*:)|sumario)\b|"
    r"\b[a-f0-9]{64}\b", re.I,
)


def check_tree(root: Path) -> None:
    paths = subprocess.check_output(
        ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"], cwd=root,
    ).decode().split("\0")
    allowed = {DT / name for name in (*APPROVED, "manifest.json")}
    for name in filter(None, paths):
        path = root / name
        if Path(name).is_relative_to("data/real") and Path(name) not in allowed:
            raise ValueError("Unapproved file in real data")
        if not path.is_file():
            continue
        data = path.read_bytes()
        if path.suffix == ".gz":
            data = gzip.decompress(data)
        text = data.decode("utf-8", "ignore").replace(r"\/", "/")
        if re.search(r"(?:w3-article-|articles-)[1-9]\d{4,}(?:\.html|_recurso_)", text, re.I):
            raise ValueError("Individual DT source link in release")
        if LOCAL_PATH_RE.search(text) or LOCAL_PATH_RE.search(name):
            raise ValueError("Local path found in release")
        if Path(name) in (TRACK, DT / "documents.jsonl", DT / "annotations_pass2.jsonl"):
            if FORBIDDEN.search(text):
                raise ValueError("Sensitive DT pattern in release")


def check_release(root: Path) -> None:
    check_tree(root)
    rows = load_release(root / DT)
    if (root / TRACK).read_text(encoding="utf-8") != "".join(
        json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in rows
    ):
        raise ValueError("Unapproved Track B content")
    for name in ("all", "legacy", "v3"):
        report = json.loads((root / f"results/audit/{name}.json").read_bytes())
        for ds in report["datasets"]:
            path = Path(ds["path"])
            if path.is_absolute() or ".." in path.parts or not (root / path).is_file():
                raise ValueError("Nonportable audit path")
            if ds["name"] == "v3_track_b" and (
                path != TRACK or ds["n"] != len(rows)
                or ds["sha256"] != hashlib.sha256((root / TRACK).read_bytes()).hexdigest()
                or any(f["detail"] != "Detalle reservado" or f["item_id"] is not None for f in ds["findings"])
            ):
                raise ValueError("Unapproved DT report content")


if __name__ == "__main__":
    try:
        check_release(ROOT)
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError):
        raise SystemExit("Release check failed. Inspect DT schema, references and portable paths privately.") from None
    print("DT release, annotations, reports and portable paths verified")
