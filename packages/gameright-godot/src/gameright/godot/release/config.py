"""Config for `prove release`: the release-mode proof's declared inputs.

A JSON object: `preset` (the export preset name, optional: when given the
scratch copy is exported with it first), `drive` (a drive script added to
the copy as an autoload, optional), `args` (extra launch arguments),
`marker` (text the run's output must contain) and `timeout` (seconds).
"""
from __future__ import annotations

import json
from pathlib import Path


class ReleaseError(Exception):
    pass


def load(path: str | None, root: Path) -> dict:
    if not path:
        raise ReleaseError("no release config named: pass --config FILE. Nothing was run.")
    p = Path(path)
    if not p.is_absolute() and not p.is_file():
        p = root / p
    if not p.is_file():
        raise ReleaseError(f"release config not found: {path}. Nothing was run.")
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except ValueError as exc:
        raise ReleaseError(f"release config {path} is not valid JSON: {exc}. Nothing was run.") from None
    if not isinstance(data, dict):
        raise ReleaseError(f"release config {path} must be a JSON object. Nothing was run.")
    if not isinstance(data.get("marker"), str) or not data["marker"]:
        raise ReleaseError(f"release config {path} needs \"marker\", the output text that proves the run. Nothing was run.")
    args = data.get("args", [])
    if not isinstance(args, list) or not all(isinstance(a, str) for a in args):
        raise ReleaseError(f"release config {path}: \"args\" must be a list of strings. Nothing was run.")
    try:
        timeout = float(data.get("timeout", 240))
    except (TypeError, ValueError):
        raise ReleaseError(f"release config {path}: \"timeout\" must be seconds. Nothing was run.") from None
    if timeout <= 0:
        raise ReleaseError(f"release config {path}: \"timeout\" must be above 0. Nothing was run.")
    drive = data.get("drive")
    if drive and not (root / str(drive)).is_file():
        raise ReleaseError(f"drive script not found: {drive}. Nothing was run.")
    return {"preset": data.get("preset") or None, "drive": drive or None, "args": args,
            "marker": data["marker"], "timeout": timeout}
