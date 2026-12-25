from __future__ import annotations
from dataclasses import dataclass, field


_TEXT_EXTS = (
    ".md", ".py", ".gd", ".json", ".yaml", ".yml", ".toml",
    ".txt", ".sh", ".cfg", ".html", ".tscn", ".tres", ".gdshader",
)


_SKIP_PARTS = ("changelog", "archives", "baseline-records")


def _in_scope(path: str) -> bool:
    """Whether a file is read for drift: a text file outside the
    history folders (changelog, archives) and the baseline
    records. The root CHANGELOG.md is history too, like the
    changelog/ folder, so it is out of scope."""
    if path == "CHANGELOG.md":
        return False
    return path.endswith(_TEXT_EXTS) and not any(
        part in _SKIP_PARTS for part in path.split("/")
    )


class _DiffProblem(Exception):
    """The change set could not be read; the message says why."""


@dataclass
class _Change:
    path: str
    status: str  # A M D R
    old: str = ""
    added: list = field(default_factory=list)    # [(new line no, text)]
    removed: list = field(default_factory=list)  # [(old line no, text)]
