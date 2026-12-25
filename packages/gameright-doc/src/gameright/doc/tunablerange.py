"""``gameright doc tunable range``: a tunable row's range in the doc layer.

The demo's ``docs.py tunable range KEY MIN MAX [STEP]`` changed a
slider row in the game's balance code, and every default the row
covered had to stay inside the new range. The code side is the game
repo's own balance format; the doc layer every tree shares is the
tunables table in ``design/tunables*.md``. Here the range stands in
that table: a ``Range`` column (or a ``Min`` and ``Max`` pair, with
an optional ``Step``). ``range`` writes the row's range as
``MIN..MAX`` (plus `, step STEP` when a step is given) and refuses
when the row's Live value is a number outside MIN..MAX, or when the
table has no range column.
"""
from __future__ import annotations

import re
from pathlib import Path

from . import docio, tunables
from gameright.core.found import Found, _fail, _pass

NUM = re.compile(r"^\s*[-+]?\d+(?:\.\d+)?\s*$")


def _number(text: str) -> float | None:
    text = (text or "").strip().strip(chr(96))
    return float(text) if NUM.match(text) else None


def _fmt(value: float) -> str:
    return str(int(value)) if float(value).is_integer() else repr(float(value))


def _header_cols(lines: list[str], row: int) -> tuple[int, list[str]]:
    """The header line index and its lowercased cells for the table holding row."""
    for i in range(row - 1, -1, -1):
        line = lines[i]
        if not line.startswith("|"):
            break
        cells = docio.table_cells(line)
        low = [c.strip().lower() for c in cells]
        if "key" in low or "parameter" in low:
            return i, low
    return -1, []


def _set_cell(line: str, col: int, value: str) -> str:
    cells = docio.table_cells(line)
    while len(cells) <= col:
        cells.append("")
    cells[col] = value
    return "| " + " | ".join(cells) + " |"


def tunable_range(root: Path, opts: dict) -> Found:
    system = str(opts.get("system") or "")
    names, anchor = tunables._files_for(root, system)
    key = str(opts.get("key") or "")
    dry = bool(opts.get("dry_run"))
    if not key:
        raise tunables._Refused("tunable range: pass --key (example: `gameright doc tunable range --key move_speed --min 0 --max 10`).")
    lo_raw, hi_raw = opts.get("min"), opts.get("max")
    lo = _number(str(lo_raw)) if lo_raw is not None else None
    hi = _number(str(hi_raw)) if hi_raw is not None else None
    if lo is None or hi is None:
        raise tunables._Refused("tunable range: pass --min MIN and --max MAX as numbers.")
    if lo > hi:
        raise tunables._Refused(f"tunable range: --min {_fmt(lo)} is above --max {_fmt(hi)}.")
    step_raw = opts.get("step")
    step = _number(str(step_raw)) if step_raw not in (None, "") else None
    if step_raw not in (None, "") and step is None:
        raise tunables._Refused("tunable range: --step must be a number.")

    found, exists, unreadable = tunables._find(root, key, names)
    if unreadable:
        return tunables._unreadable_found(root, unreadable, matches=len(found))
    if not exists:
        return tunables._no_tunables(anchor, root, matches=0)
    if not found:
        return _fail([f"no tunable row matches {key!r}; --key matches a name or alias in design/tunables*.md"], matches=0)
    if len(found) > 1:
        where = ", ".join(f"{tunables._rel(root, p)}:{h.index + 1}" for p, h in found)
        return _fail([f"{key!r} matches {len(found)} rows ({where}); name one key exactly"], matches=len(found))
    path, hit = found[0]
    live = _number(hit.live_cell)
    if live is not None and not (lo <= live <= hi):
        return _fail(
            [f"{key}: the Live value {hit.live_cell.strip()} is outside {_fmt(lo)}..{_fmt(hi)}; "
             "every default the range covers must stay inside it"],
            matches=1, changed=0,
        )
    tf = docio.read_text(path)
    lines = tf.text.split("\n")
    _hi_idx, header = _header_cols(lines, hit.index)
    rel = tunables._rel(root, path)
    span = f"{_fmt(lo)}..{_fmt(hi)}"
    if "range" in header:
        lines[hit.index] = _set_cell(lines[hit.index], header.index("range"), span + (f", step {_fmt(step)}" if step is not None else ""))
    elif "min" in header and "max" in header:
        lines[hit.index] = _set_cell(lines[hit.index], header.index("min"), _fmt(lo))
        lines[hit.index] = _set_cell(lines[hit.index], header.index("max"), _fmt(hi))
        if step is not None:
            if "step" not in header:
                return _fail([f"{rel}: the table has Min and Max columns but no Step column"], matches=1, changed=0)
            lines[hit.index] = _set_cell(lines[hit.index], header.index("step"), _fmt(step))
    else:
        return _fail(
            [f"{rel}: the table holding {key!r} has no Range column (or Min and Max columns); "
             "add one to the table before setting a range"],
            matches=1, changed=0,
        )
    new = "\n".join(lines)
    changed = new != tf.text
    if changed and not dry:
        docio.write_text(path, new, eol=tf.eol, bom=tf.bom)
    verb = "would set" if dry and changed else "set" if changed else "already"
    return _pass([f"{rel}:{hit.index + 1} {key}: range {verb} {span}" + (f", step {_fmt(step)}" if step is not None else "")],
                 matches=1, changed=1 if changed and not dry else 0, dry_run=dry)
