"""lint hostify: advisory hostify / := scan over live .gd.

Restored from the demo's `lint.py hostify` (tools/lib/lint/
lint_hostify.py). It scans every live .gd under the tree's code
roots (the declared `code_roots`, else the demo's scripts/ and
tools/data/) for the common hostify pitfalls and lists the hits.
Advisory: it ends INFO whatever it finds, never a pass. A tree
with no live .gd, or a code-roots declaration that cannot be
read, says so plainly and scans nothing.
"""
from __future__ import annotations

import re
from pathlib import Path

from gameright.core.found import Found, _rel, code_roots

from .common import _tree_root, iter_gd

RE_SHADOW_HOST = re.compile(r"^\s*(?:var\s+host\b|for\s+host\s+in\b)")
RE_INFER_LOAD = re.compile(r"^\s*var\s+\w+\s*:=.*\bload\s*\(")
RE_INFER_FAC = re.compile(r"^\s*var\s+\w+\s*:=.*\b_fac\s*\.")
RE_INFER_HOST_GET = re.compile(r"^\s*var\s+\w+\s*:=.*\b(?:host|p|pt|ui)\.get\s*\(")
RE_INFER_ONEARG_GET = re.compile(r"""^\s*var\s+\w+\s*:=.*\.get\s*\(\s*['"][^'"]*['"]\s*\)""")
RE_MOTION = re.compile(r"(?<!\.)\bMOTION_MODE_[A-Z0-9_]+\b")
RE_STR_N_AME = re.compile(r"str\(n\)ame")
RE_HOST_TRAILING_COMMA = re.compile(r"\bhost\s*,\s*\)")
RE_EXTENDS_CB = re.compile(r"^extends\s+CharacterBody(?:2D|3D)\b", re.M)

MAX_HITS = 500


def lint_file(root: Path, path: Path) -> list[str]:
    hits: list[str] = []
    text = path.read_text(encoding="utf-8", errors="replace")
    is_character_body = bool(RE_EXTENDS_CB.search(text))
    where = _rel(root, path)
    for i, line in enumerate(text.splitlines(), 1):
        stripped = line.lstrip()
        if stripped.startswith("#"):
            continue
        if RE_SHADOW_HOST.search(line):
            hits.append(f"{where}:{i}: SHADOW_HOST {stripped}")
        if RE_INFER_LOAD.search(line):
            hits.append(f"{where}:{i}: INFER_LOAD {stripped}")
        if RE_INFER_FAC.search(line):
            hits.append(f"{where}:{i}: INFER_FAC {stripped}")
        if RE_INFER_HOST_GET.search(line) or RE_INFER_ONEARG_GET.search(line):
            hits.append(f"{where}:{i}: INFER_GET {stripped}")
        if (not is_character_body) and RE_MOTION.search(line):
            hits.append(f"{where}:{i}: MOTION_UNQUALIFIED {stripped}")
        if RE_STR_N_AME.search(line):
            hits.append(f"{where}:{i}: CORRUPT_NAME {stripped}")
        if RE_HOST_TRAILING_COMMA.search(line):
            hits.append(f"{where}:{i}: HOST_TRAILING_COMMA {stripped}")
    return hits


def hostify_scan(root: Path) -> Found:
    if not root.is_dir():
        return Found(lines=[f"lint hostify: {root} is not a directory. Nothing was scanned."], status="FAIL")
    roots, problem = code_roots(root)
    if problem:
        return Found(lines=[f"lint hostify: the code roots declaration cannot be read: {problem}. Nothing was scanned."], status="FAIL")
    files = sorted(p for d in roots for p in iter_gd(root, sub=d))
    if not files:
        return Found(
            lines=[f"lint hostify: no live .gd under the code roots {', '.join(roots)}. Nothing was scanned."],
            status="INFO",
            fields={"files": 0, "hits": 0},
        )
    hits: list[str] = []
    for p in files:
        hits.extend(lint_file(root, p))
    kinds: dict[str, int] = {}
    for h in hits:
        kind = h.split(":", 2)[2].strip().split()[0]
        kinds[kind] = kinds.get(kind, 0) + 1
    lines = [f"Scanned {len(files)} scripts; {len(hits)} hits (advisory)"]
    lines += [f"  {k}: {v}" for k, v in sorted(kinds.items())]
    lines += hits[:MAX_HITS]
    if len(hits) > MAX_HITS:
        lines.append(f"... +{len(hits) - MAX_HITS} more")
    return Found(lines=lines, status="INFO", fields={"files": len(files), "hits": len(hits)})


def hostify(ctx) -> tuple[str, dict]:
    found = hostify_scan(_tree_root(ctx))
    ctx.out.extend(found.lines)
    return found.status, found.fields
