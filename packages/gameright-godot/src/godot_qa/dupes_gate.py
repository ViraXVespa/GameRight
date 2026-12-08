"""Gate, exceptions file and summary-first report for the godot-qa dupes checker.

Extracted from the demo's tools/lib/lint/dupes_gate.py; the semantics are
the demo's. Gated rows: every `run`, plus any other kind with score >=
the gate score. A gated row passes only when the allow file lists its
key with a reason ("why"); an allow entry whose key no longer matches
is stale and fails too, so the file is always the exact list of kept
exceptions. Keys hash kind + files + the loosened text of the first
copy, so they survive line shifts.
"""
from __future__ import annotations

import hashlib
import json
from collections import Counter
from pathlib import Path

from . import dupes_clone as C
from .model import DataFileError

# The demo's exceptions file, relative to the target root. A project
# with a different layout passes its own path to load_allow/check.
DEFAULT_ALLOW = "tools/data/dupes_allow.json"

def _span(w: str) -> tuple[str, int, int]:
    f, rest = w.rsplit(":", 1)
    a, b = rest.split(" ")[0].split("-")
    return f, int(a), int(b)

def add_keys(rows: list[dict], seqs: dict) -> None:
    seen: Counter = Counter()
    for r in rows:
        f, a, b = _span(r["where"][0])
        text = [C.loose(s) for n, s in seqs.get(f, []) if a <= n <= b]
        files = sorted({_span(w)[0] for w in r["where"]})
        k = hashlib.md5("\n".join([r["kind"], *files, *text]).encode()).hexdigest()[:12]
        seen[k] += 1
        r["key"] = k if seen[k] == 1 else "%s-%d" % (k, seen[k])

def drop_covered(clones: list[dict], others: list[dict]) -> list[dict]:
    """A clone whose every copy sits inside an exact/shape/near/block/nblock copy is already reported."""
    have = [_span(w) for r in others for w in r["where"]]
    def inside(w):
        f, a, b = _span(w)
        return any(f == g and x <= a and b <= y for g, x, y in have)
    return [c for c in clones if not all(inside(w) for w in c["where"])]

def gated(rows: list[dict], score: int) -> list[dict]:
    return [r for r in rows if r["kind"] == "run" or r["score"] >= score]

def load_allow(root: Path, allow_rel: str = DEFAULT_ALLOW) -> list[dict]:
    """The allow file's entries, validated at the load: the file is
    user-maintained, so unreadable JSON, a non-list top level, an
    entry with no "key", or a "key" that is not a string raises
    DataFileError naming the problem instead of crashing the gate
    further down."""
    p = root / allow_rel
    if not p.is_file():
        return []
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as e:
        raise DataFileError(f"allow file {allow_rel} cannot be read as JSON: {e}") from None
    if not isinstance(data, list):
        raise DataFileError(f"allow file {allow_rel} must hold a JSON list of allow entries")
    for n, a in enumerate(data, 1):
        if not isinstance(a, dict) or "key" not in a:
            raise DataFileError(f"allow file {allow_rel} entry {n} has no \"key\"")
        if not isinstance(a["key"], str):
            raise DataFileError(f"allow file {allow_rel} entry {n} \"key\" is not a string")
    return data

def check(root: Path, rows: list[dict], score: int, allow_rel: str = DEFAULT_ALLOW) -> dict:
    allow = {a["key"]: a for a in load_allow(root, allow_rel)}
    g = gated(rows, score)
    keys = {r["key"] for r in g}
    return {"gated": g, "new": [r for r in g if r["key"] not in allow],
            "kept": [r for r in g if r["key"] in allow],
            "stale": [a for k, a in allow.items() if k not in keys],
            "nowhy": [a for a in allow.values() if not str(a.get("why", "")).strip()]}

def summary(rows: list[dict], kinds, top_files: int = 8) -> list[str]:
    """Counts first: per kind, finding files, then the files with the most findings."""
    per = Counter(_span(w)[0] for r in rows for w in {*(r["where"])})
    out = ["summary findings=%d files=%d %s" % (len(rows), len(per), " ".join(
        "%s=%d" % (k, sum(1 for r in rows if r["kind"] == k)) for k in kinds))]
    out += ["  %3d  %s" % (n, f) for f, n in per.most_common(top_files)]
    return out

def row_line(r: dict) -> str:
    return "%-6s score=%-4d lines=%-3d copies=%-2d key=%s  %s" % (
        r["kind"], r["score"], r["lines"], r["copies"], r.get("key", ""), " | ".join(r["where"]))
