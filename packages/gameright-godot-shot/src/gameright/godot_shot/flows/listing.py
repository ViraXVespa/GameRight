from __future__ import annotations
import json
from pathlib import Path
from gameright.core.found import Found, _clip, _missing_root, _rel, _root
from ..protocol import FLOW_DIR, FLOW_KEYS, ShotConfig


def flow_files(root: Path) -> list[Path]:
    folder = root / FLOW_DIR
    if not folder.is_dir():
        return []
    return sorted(p for p in folder.glob("*.json") if p.name != "states.json")


def _count_ops(steps: object, op: str) -> int:
    if not isinstance(steps, list):
        return 0
    total = 0
    for step in steps:
        if isinstance(step, dict):
            total += 1 if step.get("op") == op else 0
            total += _count_ops(step.get("steps"), op)
    return total


def _op_counts(steps: object) -> dict[str, int]:
    """Every op's count over a steps tree, in ONE walk. The
    surveys ask for shots and asserts together; counting them
    with one _count_ops walk per question re-walked the whole
    tree three times per flow (the GR-04 sweep's flows cluster)."""
    counts: dict[str, int] = {}
    if not isinstance(steps, list):
        return counts
    for step in steps:
        if isinstance(step, dict):
            op = step.get("op")
            if isinstance(op, str):
                counts[op] = counts.get(op, 0) + 1
            for name, n in _op_counts(step.get("steps")).items():
                counts[name] = counts.get(name, 0) + n
    return counts


def load_flow(path: Path) -> dict | None:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return None
    return data if isinstance(data, dict) else None


def _load_declared_json(root: Path, rel: str) -> tuple[dict | None, str, int]:
    """(data, problem, found) for one of the tree's declared JSON
    files — the states.json / bakes.json / scenes.json ladders this
    module reads, which used to be three copies of the same steps.

    found=0 and problem="" when the tree declares no such file.
    A present but unusable file is a problem, never a silent
    absence — it exists but is a folder, it is not readable JSON,
    or it is not a JSON object — because the check reading it
    would otherwise pass having examined nothing (the gaps
    states.json discipline, round-19 audit F3). Each caller
    renders the problem in its own shape."""
    path = root / rel
    if not path.is_file():
        if path.exists():
            return None, (
                f"{_rel(root, path)} is not a readable file: "
                "it exists but is a folder, not a JSON file."
            ), 1
        return None, "", 0
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return None, f"{_rel(root, path)} is not readable JSON.", 1
    if not isinstance(data, dict):
        return None, f"{_rel(root, path)} is not a JSON object.", 1
    return data, "", 1


def _covers_of(data: dict) -> list | None:
    """The flow's declared "covers" list, or None when "covers" is
    present but not a list — a count would crash the survey's len()
    and a string would be silently miscounted as its length."""
    covers = data.get("covers", [])
    return covers if isinstance(covers, list) else None


def build_flows(root: Path) -> Found:
    """The flow survey: one line per flow, no pictures taken."""
    if not root.is_dir():
        return _missing_root(root, "the shot flow survey")
    files = flow_files(root)
    if not files:
        return Found(
            lines=[
                f"No shot flows under {_rel(root, root / FLOW_DIR)}/.",
                "Flows are JSON files of scripted steps (scene, input, shots, asserts); "
                "a game repo carries them in tools/data/shot-flows/.",
            ],
            fields={"root": str(root), "found": 0, "flows": 0},
        )
    lines = [f"# shot flows under {_rel(root, root / FLOW_DIR)}/ ({len(files)})"]
    bad = 0
    for path in files:
        data = load_flow(path)
        if data is None:
            bad += 1
            lines.append(f"  {path.stem}: (unreadable JSON)")
            continue
        covers = _covers_of(data)
        if covers is None:
            bad += 1
            lines.append(f"  {path.stem}: (\"covers\" is not a list)")
            continue
        steps = data.get("steps", [])
        about = _clip(str(data.get("about", "")), 90)
        counts = _op_counts(steps)
        lines.append(
            f"  {path.stem}: shots={counts.get('shot', 0)} "
            f"asserts={counts.get('assert', 0) + counts.get('assert_texts', 0)} "
            f"covers={len(covers)} smoke={bool(data.get('smoke'))}"
            + (f" — {about}" if about else "")
        )
    return Found(
        lines=lines,
        status="PASS" if not bad else "INFO",
        fields={"flows": len(files), "unreadable": bad, "found": 1},
    )


def flows(ctx) -> tuple[str, dict]:
    found = build_flows(_root(ctx))
    ctx.out.extend(found.lines)
    return found.status, found.fields
