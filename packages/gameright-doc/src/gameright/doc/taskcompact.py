"""``gameright doc task compact``: the demo's task compaction pass.

Compact one task file when a unit is done (the demo's
``docs.py task compact ID``; ``slice start --unit-done`` runs the
same pass). Deterministic and conservative. Rules, in order:

- The header (lines above the first ``## ``) is never touched.
- A section whose title names a done unit (``## Unit LABEL``,
  ``## LABEL: ...``, ``## LABEL``) becomes one line under
  ``## Done units``: ``- LABEL SHA: RESULT`` (SHA: the first
  7-40 hex word in it, else ``-``; RESULT: its ``Result:``
  line, else its first sentence).
- In other sections, a line is dropped only when it starts with
  a tried/failed/baseline marker (``Tried``, ``Failed``,
  ``Did not work``, ``Baseline``), names a done unit, and names
  no open unit.
- Never dropped or collapsed: sections whose title says Vira,
  decision, question, open, next, resume, handoff or intent; any
  line naming Vira, a decision (``decid``, ``agreed``,
  ``approved``) or ending in ``?``. A protected line inside a
  collapsed section moves under ``## Done units`` verbatim,
  after that unit's line.

The header's ``units:`` and ``done:`` fields name the units,
as a comma list or a bracketed list.
"""
from __future__ import annotations

import difflib
import re
from pathlib import Path

from . import docio, tasks
from gameright.core.doclayout import tree_rel
from gameright.core.found import Found, _pass

KEEP_TITLE = re.compile(r"vira|decision|question|open|next|resume|handoff|intent", re.I)
KEEP_LINE = re.compile(r"vira|decid|decision|agreed|approved", re.I)
DROP_LINE = re.compile(r"^\s*(?:[-*]\s*)?(?:tried|failed|did not work|baseline)\b", re.I)
SHA = re.compile(r"\b[0-9a-f]{7,40}\b")
DONE_TITLE = "Done units"


def split_units(raw: str) -> list[str]:
    raw = (raw or "").strip()
    if raw.startswith("[") and raw.endswith("]"):
        raw = raw[1:-1]
    out = []
    for p in raw.split(","):
        p = p.strip().strip("\"'")
        if p and p != "none":
            out.append(p)
    return out


def _protected(line: str) -> bool:
    return bool(KEEP_LINE.search(line)) or line.rstrip().endswith("?")


def _names(line: str, labels: list[str]) -> bool:
    return any(re.search(r"(?<![\w.-])" + re.escape(u) + r"(?![\w-])", line) for u in labels)


def _unit_of(title: str, done: list[str]) -> str:
    t = re.sub(r"^unit\s+", "", title.strip(), flags=re.I)
    return next((u for u in done if re.match(re.escape(u) + r"(?![\w-])", t)), "")


def _split(text: str) -> tuple[str, list[tuple[str, list[str]]]]:
    head: list[str] = []
    secs: list[tuple[str, list[str]]] = []
    for ln in text.splitlines():
        if ln.startswith("## "):
            secs.append((ln[3:].strip(), []))
        elif secs:
            secs[-1][1].append(ln)
        else:
            head.append(ln)
    return "\n".join(head), secs


def _summary(lines: list[str]) -> tuple[str, str]:
    body = " ".join(l.strip() for l in lines if l.strip())
    m = SHA.search(body)
    r = re.search(r"\bresult:\s*([^\n]+)", "\n".join(lines), re.I)
    sha = m.group(0) if m else "-"
    res = r.group(1).strip() if r else ""
    res = res or re.split(r"(?<=[.!])\s", body, 1)[0][:160]
    return sha, res or "done"


def compact(text: str, done: list[str], units: list[str]) -> str:
    """The compacted task text (same text when nothing applies)."""
    open_u = [u for u in units if u not in done]
    head, secs = _split(text)
    rolled: list[str] = []
    out: list[tuple[str, list[str]]] = []
    for title, lines in secs:
        u = _unit_of(title, done) if not KEEP_TITLE.search(title) else ""
        if u:
            sha, res = _summary(lines)
            rolled += [f"- {u} {sha}: {res}"] + [l for l in lines if l.strip() and _protected(l)]
        elif title == DONE_TITLE:
            rolled = [l for l in lines if l.strip()] + rolled
        elif KEEP_TITLE.search(title):
            out.append((title, lines))
        else:
            out.append((title, [
                l for l in lines
                if _protected(l) or not (DROP_LINE.match(l) and _names(l, done) and not _names(l, open_u))
            ]))
    if rolled:
        out.append((DONE_TITLE, rolled + [""]))
    parts = [head] + [f"## {t}\n" + "\n".join(ls) for t, ls in out]
    new = "\n".join(p.rstrip("\n") + "\n" for p in parts).rstrip("\n") + "\n"
    return text if new.strip() == text.strip() else new


def compact_file(path: Path, dry: bool) -> tuple[str, str, bool]:
    """Compact the task at path from its own units:/done: header.
    Returns (old, new, written)."""
    old = docio.read_text(path).text
    head = tasks.parse_head(old)
    done = split_units(head.get("done", ""))
    new = compact(old, done, split_units(head.get("units", ""))) if done else old
    written = not dry and new != old
    if written:
        docio.write_text(path, new)
    return old, new, written


def report(rel: str, old: str, new: str, dry: bool) -> list[str]:
    line = f"compact {rel}: {len(old.encode())} -> {len(new.encode())} bytes" + ("" if new != old else " (no change)")
    lines = [line]
    if dry and new != old:
        lines += [l.rstrip("\n") for l in difflib.unified_diff(
            old.splitlines(True), new.splitlines(True), rel, rel + " (compacted)")]
    return lines


def task_compact(root: Path, tid: str, dry: bool) -> Found:
    folder = tasks.tree_path(root, tasks.TASKS_REL)
    if not folder.is_dir():
        return tasks._no_folder(root, "there is no task to compact", id=tid, changed=0)
    tasks._require_task(root, tid)
    path = folder / f"{tid}.md"
    old, new, written = compact_file(path, dry)
    rel = f"{tree_rel(root, tasks.TASKS_REL)}/{tid}.md"
    return _pass(report(rel, old, new, dry), id=tid, changed=1 if written else 0, dry_run=dry)
