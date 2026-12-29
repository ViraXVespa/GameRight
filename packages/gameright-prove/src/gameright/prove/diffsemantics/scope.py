from __future__ import annotations
from dataclasses import dataclass, field


_TEXT_EXTS = (
    ".md", ".py", ".gd", ".json", ".yaml", ".yml", ".toml",
    ".txt", ".sh", ".cfg", ".html", ".tscn", ".tres", ".gdshader",
)


_SKIP_PARTS = ("changelog", "archives")

_RECORD_PARTS = ("baseline-records", "baseline-growth.d")


# The growth ledger's declared home (issue #2098): the
# ledger path the baselines judge itself reads
# (``GROWTH_LEDGER`` in baselines/cap.py) and its records
# directory, the ledger's ``.d`` sibling — the paths the
# ledger's own assembly and the regate marker name. The
# machinery record stands there too, in the ledger form,
# so the scan exempts it beside the records form: the
# exemption reads the baselines machinery's own declared
# paths, not a second name-shape of its own.
_LEDGER_PARTS = ("design", "baseline-growth.json")


def _is_machinery_record(path: str) -> bool:
    """Whether a path is the baselines' own record: a file
    under a ``baseline-records`` or ``baseline-growth.d``
    directory, or the growth ledger itself standing at
    its declared home."""
    parts = path.split("/")
    if any(part in _RECORD_PARTS for part in parts):
        return True
    return tuple(parts[-2:]) == _LEDGER_PARTS


def _in_scope(path: str) -> bool:
    """Whether a file is read for drift: a text file outside the
    history folders (changelog, archives) and the baselines'
    machinery record, in either of its declared homes. The
    root CHANGELOG.md is history too, like the
    changelog/ folder, so it is out of scope."""
    if path == "CHANGELOG.md":
        return False
    if _is_machinery_record(path):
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
