from __future__ import annotations
import json
from pathlib import Path
from .. import cisetup, commitrender, mergeregen


STATE_REL = "gameright-generate-gate.json"


STATE_VERSION = 1


_ABSENT = "<absent>"


def state_path(root: Path) -> Path | None:
    """The gate record's home: the clone's common git dir,
    resolved from the tree's own files (commitrender's
    `_git_dir`, the same resolution the claims file's home
    stands on). None when the tree names no git dir — the
    gate simply does not stand there."""
    git_dir, problem = commitrender._git_dir(root)
    if problem:
        return None
    return git_dir / STATE_REL


def load_state(root: Path) -> dict:
    """The recorded gate state, or an empty state when no
    usable record stands: an absent file, an unreadable
    one, or a record of another version all read as no
    record, and the run that reads them renders in full."""
    path = state_path(root)
    if path is None:
        return {"version": STATE_VERSION, "surfaces": {}}
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"version": STATE_VERSION, "surfaces": {}}
    if (
        not isinstance(raw, dict)
        or raw.get("version") != STATE_VERSION
        or not isinstance(raw.get("surfaces"), dict)
    ):
        return {"version": STATE_VERSION, "surfaces": {}}
    return raw


def save_state(root: Path, state: dict) -> bool:
    """Write the record beside itself and move it into
    place, so a reader never meets a half-written record.
    Best-effort by design: a failed write returns False and
    the act that rendered stands regardless."""
    path = state_path(root)
    if path is None:
        return False
    try:
        tmp = path.with_name(path.name + ".tmp")
        tmp.write_text(
            json.dumps(state, indent=1, sort_keys=True) + "\n",
            encoding="utf-8",
        )
        tmp.replace(path)
    except OSError:
        return False
    return True
