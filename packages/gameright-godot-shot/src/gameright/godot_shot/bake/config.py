"""Config for `shot bake`: the declared bake steps.

A JSON object with `steps`, a list. Each step: `name`; `command` (a list
of arguments) or `script` (run with this Python); optional `args` appended
to it; optional `group`; `inputs` (files that must exist before it runs);
`outputs` (files it must produce or refresh). Paths are relative to the
root.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path


class BakeError(Exception):
    pass


def load(path: str | None, root: Path) -> list[dict]:
    if not path:
        raise BakeError("no bake config named: pass --config FILE. Nothing was run.")
    p = Path(path)
    if not p.is_absolute() and not p.is_file():
        p = root / p
    if not p.is_file():
        raise BakeError(f"bake config not found: {path}. Nothing was run.")
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except ValueError as exc:
        raise BakeError(f"bake config {path} is not valid JSON: {exc}. Nothing was run.") from None
    steps = data.get("steps") if isinstance(data, dict) else None
    if not isinstance(steps, list) or not steps:
        raise BakeError(f"bake config {path} needs a non-empty \"steps\" list. Nothing was run.")
    out, seen = [], set()
    for i, s in enumerate(steps):
        where = f"bake config {path}: step {i + 1}"
        if not isinstance(s, dict) or not isinstance(s.get("name"), str) or not s["name"]:
            raise BakeError(f"{where} needs a \"name\". Nothing was run.")
        if s["name"] in seen:
            raise BakeError(f"{where}: name {s['name']!r} is declared twice. Nothing was run.")
        seen.add(s["name"])
        cmd = s.get("command")
        if isinstance(cmd, str):
            cmd = [cmd]
        if cmd is None and s.get("script"):
            cmd = [sys.executable, str(s["script"])]
        if not isinstance(cmd, list) or not cmd or not all(isinstance(c, str) for c in cmd):
            raise BakeError(f"{where} ({s['name']}) needs \"command\" (a list) or \"script\". Nothing was run.")
        args = s.get("args", [])
        if not isinstance(args, list):
            raise BakeError(f"{where} ({s['name']}): \"args\" must be a list. Nothing was run.")
        lists = {}
        for key in ("inputs", "outputs"):
            val = s.get(key, [])
            if not isinstance(val, list) or not all(isinstance(v, str) for v in val):
                raise BakeError(f"{where} ({s['name']}): \"{key}\" must be a list of paths. Nothing was run.")
            lists[key] = val
        if not lists["outputs"]:
            raise BakeError(f"{where} ({s['name']}) declares no \"outputs\". Nothing was run.")
        out.append({"name": s["name"], "argv": cmd + [str(a) for a in args], "group": s.get("group"), **lists})
    return out
