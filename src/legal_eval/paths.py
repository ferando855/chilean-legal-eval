"""Portable paths for reports that may be checked into the repository."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LOCAL_PATH_RE = re.compile(
    r"(?:/(?:Users|home|Volumes|Applications|tmp|private/(?:var|tmp)|var/folders|opt/homebrew)/"
    r"|[a-z]:[\\/]+Users[\\/]|\.t3[/\\]+worktrees[/\\]|\bt3-[a-f\d]{8}-[a-f\d-]{27}\b)",
    re.I,
)


def report_path(path: Path) -> str:
    """Use a repository-relative path, omitting external parent directories."""
    resolved = path.resolve()
    if resolved.is_relative_to(ROOT):
        return resolved.relative_to(ROOT).as_posix()
    return path.name
