from __future__ import annotations
import importlib
import json
from datetime import datetime, timezone
from pathlib import Path
from gameright.core.found import (
    Found,
    _git,
    _missing_root,
    _root,
    _walk,
    parse_routes,
    task_owners,
)
from ..prove import DOCS_SIZE_BYTES, docs_size, file_cap, prove_ruleset
from gameright.core.doclayout import tree_path
from .read import STATE_REL


def _wake_line(root: Path, head: str, state: dict | None, *, dry_run: bool) -> str:
    """The wake report: how this run's ground compares to the
    last recorded measurement."""
    if not head:
        return (
            "wake: this tree has no git HEAD to stand on (not a "
            "checkout, or no commits yet), so main-move cannot be "
            "tracked and no state was recorded."
        )
    short = head[:12]
    if state is None:
        verb = "would be recorded" if dry_run else "recorded"
        if (tree_path(root, STATE_REL)).is_file():
            return (
                f"wake: the recorded state at {STATE_REL} could not "
                "be read as a measurement record, so this run is "
                f"treated as a fresh baseline, {verb} at {short}."
            )
        return (
            f"wake: no earlier measurement is on record — this run "
            f"is the baseline, {verb} at {short} in {STATE_REL}."
        )
    old = str(state.get("head", ""))
    if old == head:
        when = str(state.get("measured_at", "") or "an unrecorded time")
        return (
            f"wake: main has not moved since the last measurement "
            f"({short}, {when}); the list below is re-measured "
            "against the same ground."
        )
    code, out, _err = _git(root, "rev-list", "--count", f"{old}..{head}")
    if code == 0 and out.strip().isdigit():
        moved = f"{int(out.strip())} commit(s) on"
        return (
            f"wake: main moved since the last measurement — "
            f"{old[:12]} -> {short}, {moved} since it was taken. "
            "The list below is measured fresh on the new ground."
        )
    return (
        f"wake: main moved since the last measurement — "
        f"{old[:12]} -> {short}, and the recorded commit is not "
        "an ancestor of this HEAD (history rewritten or diverged). "
        "The list below is measured fresh on the new ground."
    )


def _write_state(root: Path, head: str, branch: str) -> str:
    """Record this measurement's HEAD; returns "" or the problem."""
    path = tree_path(root, STATE_REL)
    payload = {
        "head": head,
        "branch": branch,
        "measured_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload, indent=1) + "\n", encoding="utf-8")
    except OSError as exc:
        return f"the wake state could not be recorded at {STATE_REL}: {exc.strerror or exc}"
    return ""


def _optional_builder(module_name: str, func_name: str):
    """Resolve one sibling toolset's builder, or None when that
    toolset is not installed — prove.py's lazy-import discipline,
    generalised past the Godot side: an absent toolset degrades
    the job that needs it to a plain-words not-measured, never
    a hard dependency and never a crash."""
    try:
        module = importlib.import_module(module_name)
    except ImportError:
        return None
    return getattr(module, func_name, None)


def _optional_module(module_name: str):
    """Resolve one sibling toolset's module, or None when that
    toolset is not installed — _optional_builder for a surface
    more than one of whose functions the caller reads."""
    try:
        return importlib.import_module(module_name)
    except ImportError:
        return None


class _Tree:
    """The shared check results: file-cap and script-cap are each
    measured once, however many jobs read them (size-sweep reads
    both; relocate reads script-cap's strays)."""

    def __init__(self, root: Path) -> None:
        self.root = root
        self._file_cap: Found | None = None
        self._script_cap: Found | None = None
        self._script_cap_seen = False

    def file_cap(self) -> Found:
        if self._file_cap is None:
            self._file_cap = file_cap(self.root)
        return self._file_cap

    def script_cap(self) -> Found | None:
        """script-cap's result, or None when the Godot toolset is
        not installed."""
        if not self._script_cap_seen:
            self._script_cap_seen = True
            builder = _optional_builder("gameright.godot.prove", "script_cap")
            if builder is not None:
                self._script_cap = builder(self.root)
        return self._script_cap

    def has_gd_files(self) -> bool:
        for dirpath, filenames in _walk(self.root):
            if any(name.lower().endswith(".gd") for name in filenames):
                return True
        return False


def _cap_items(found: Found) -> tuple[list[str], list[str], list[str], list[str]]:
    """(over, dupe, stray, band) punch items from a cap check's lines.

    The cap checks print machine rows — ``OVER\\t<size>\\t<rel>
    ...``, ``BAND\\t<size>\\t<rel> ...``, ``DUPE\\t<base>\\t<paths>``,
    ``STRAY\\t<rel>`` — and this is a consumer of those rows, the
    way session module consumes run-log rows: the checks' own output,
    reformatted for the worklist, never re-measured."""
    over: list[str] = []
    dupe: list[str] = []
    stray: list[str] = []
    band: list[str] = []
    for line in found.lines:
        if line.startswith("OVER\t") or line.startswith("BAND\t"):
            _tag, size, tail = line.split("\t", 2)
            rel, _sep, detail = tail.partition(" (")
            item = f"{rel} bytes={size}" + (f" ({detail}" if detail else "")
            (over if line.startswith("OVER\t") else band).append(item)
        elif line.startswith("DUPE\t"):
            _tag, base, paths = line.split("\t", 2)
            dupe.append(f"duplicate basename {base}: {paths}")
        elif line.startswith("STRAY\t"):
            stray.append(line.split("\t", 1)[1])
    return over, dupe, stray, band
