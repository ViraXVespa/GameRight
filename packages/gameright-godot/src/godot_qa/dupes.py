"""Duplicate-code finder: function clones, line-block clones, and literal-blind repeats.

Extracted from the demo's tools/lib/lint/list_dupes.py (+ dupes_clone.py
and dupes_gate.py); the detection semantics are the demo's, unchanged.
Kinds, ranked by score (copies-1)*lines:

  exact   function bodies identical after comments/blank lines are dropped (name ignored)
  shape   same control flow once params and locals are renamed
  near    same shape once string and number literals are masked too
  block   >= min_block consecutive code lines repeated verbatim in 2+ places
          (not inside an already reported function)
  nblock  the same, with string/number literals masked
  run     >= min_run adjacent calls in one file that differ only in literals or signs
  clone   >= min_clone lines repeated in one file or across files once literals,
          signs and local names are masked

Scan scope: gd = every .gd under the configured live dirs (the demo's
gd_lib.LIVE_GD_DIRS: scripts/ and tools/data/), py = every .py under
tools/. Both are DupesConfig fields; a project with a different layout
passes its own.
"""
from __future__ import annotations

import ast
import hashlib
import re
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

from . import dupes_clone, dupes_gate


@dataclass(frozen=True)
class DupesConfig:
    """Scan scope for the dupes checker; the defaults are the demo's."""

    gd_dirs: tuple[str, ...] = ("scripts", "tools/data")
    py_dirs: tuple[str, ...] = ("tools",)
    skip_parts: frozenset = frozenset(
        {"archives", ".archive_worktrees", "_logs", "docs", ".git", "assets", "__pycache__", "retired"}
    )
    allow_rel: str = dupes_gate.DEFAULT_ALLOW


DEFAULT_CONFIG = DupesConfig()

# The sweep thresholds' defaults — the demo's, like the config
# above. extract.run and the find/run signatures below take
# these as their defaults, so the numbers have one home;
# gameright.godot.prove's check signatures mirror them as
# literals (the kit is imported lazily there, so they cannot
# be referenced — the mirror is deliberate and named at that
# site).
DEFAULT_MIN_LINES = 4
DEFAULT_MIN_BLOCK = 8
DEFAULT_MIN_RUN = 4
DEFAULT_MIN_CLONE = 6
DEFAULT_GATE_SCORE = 12

# gd_lib.SKIP_PARTS in the demo; DupesConfig.skip_parts carries it now.
SKIP = DEFAULT_CONFIG.skip_parts

_FUNC_START = re.compile(r"^(static\s+)?func\s+(\w+)\s*\(")


def func_starts(text: str) -> list[tuple[str, int]]:
    """[(name, 1-based line)] for column-0 func / static func (the demo's gd_lib.func_starts)."""
    out: list[tuple[str, int]] = []
    for i, line in enumerate(text.splitlines(True), 1):
        m = _FUNC_START.match(line)
        if m:
            out.append((m.group(2), i))
    return out


KINDS = ("exact", "shape", "near", "block", "nblock", "run", "clone")
IDENT = re.compile(r"\b[A-Za-z_]\w*\b")
LOCAL = re.compile(r"^\s*(?:var|for)\s+(\w+)")
TRIVIAL = re.compile(r"^(pass|return|return null|return false|return true|else:|\)|\]|\})$")
# Module header: imports / preloads and the tools/lib bootstrap every runner module repeats by contract (it is what
# makes the shared libs importable, so it cannot itself be shared).
HEADER = re.compile(r"^(const |@|extends |class_name |import |from |static var |var \w+(:\s*\w+)?\s*(:=|=)\s*preload"
                    r"|sys\.path\.insert\(|_[A-Z]+ = Path\(__file__\)|\"\"\"$)")

def strip_comment(line: str) -> str:
    q = ""
    for i, ch in enumerate(line):
        if q:
            if ch == q and line[i - 1] != "\\":
                q = ""
        elif ch in "\"'":
            q = ch
        elif ch == "#":
            return line[:i].rstrip()
    return line.rstrip()

STR = re.compile(r'"(?:[^"\\]|\\.)*"|\'(?:[^\'\\]|\\.)*\'')
NUM = re.compile(r"(?<![\w.])\d+(?:\.\d+)?\b")

def mask(s: str) -> str:
    return NUM.sub("N", STR.sub('"S"', s))

def code_lines(text: str) -> list[tuple[int, str]]:
    """[(1-based line, line with trailing comment/space removed)] for non-blank, non-comment lines."""
    out = []
    for n, raw in enumerate(text.splitlines(), 1):
        s = strip_comment(raw.replace("\r", ""))
        if s.strip():
            out.append((n, s))
    return out

def gd_funcs(text: str) -> list[dict]:
    lines = text.splitlines()
    res = []
    for name, start in func_starts(text):
        end = start
        for j in range(start, len(lines)):
            raw = lines[j]
            if raw.strip() and not raw.startswith(("\t", " ", "#", ")")):
                break
            if raw.strip():
                end = j + 1
        body = [(start + n - 1, s) for n, s in code_lines("\n".join(lines[start - 1:end]))]
        res.append({"name": name, "start": start, "end": end, "lines": body})
    return res

def gd_shape(fn: dict) -> str:
    sig = fn["lines"][0][1]
    params = re.findall(r"\b(\w+)\s*(?::[^,)=]*)?(?:=[^,)]*)?[,)]", sig[sig.index("(") + 1:]) if "(" in sig else []
    names = {p: "p%d" % i for i, p in enumerate(dict.fromkeys(params))}
    for _, s in fn["lines"][1:]:
        m = LOCAL.match(s)
        if m and m.group(1) not in names:
            names[m.group(1)] = "l%d" % len(names)
    out = []
    for i, (_, s) in enumerate(fn["lines"]):
        if i == 0:
            s = re.sub(r"func\s+\w+", "func F", s)
        out.append(IDENT.sub(lambda m: names.get(m.group(0), m.group(0)), s))
    return "\n".join(out)

def gd_exact(fn: dict) -> str:
    return "\n".join(s for _, s in fn["lines"][1:])

class Norm(ast.NodeTransformer):
    def __init__(self) -> None:
        self.m: dict[str, str] = {}

    def _n(self, name: str) -> str:
        return self.m.setdefault(name, "v%d" % len(self.m))

    def visit_arg(self, node):
        node.arg = self._n(node.arg)
        node.annotation = None
        return node

    def visit_Name(self, node):
        if isinstance(node.ctx, ast.Store) or node.id in self.m:
            node.id = self._n(node.id)
        return node

def py_funcs(text: str) -> list[dict]:
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return []
    out = []
    for node in ast.walk(tree):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        seg = ast.get_source_segment(text, node) or ""
        lines = [(node.lineno + n - 1, s) for n, s in code_lines(seg)]
        n2 = Norm()
        body = ast.parse(ast.unparse(node)).body[0]
        body.name = "F"
        dump = ast.dump(n2.visit(body))
        out.append({"name": node.name, "start": node.lineno, "end": node.end_lineno, "lines": lines,
                    "exact": "\n".join(s for _, s in lines[1:]), "shape": dump})
    return out

def collect(root: Path, lang: str, config: DupesConfig = DEFAULT_CONFIG) -> dict[str, list[Path]]:
    files: dict[str, list[Path]] = {"gd": [], "py": []}
    for kind, subs, pat in (("gd", config.gd_dirs, "*.gd"), ("py", config.py_dirs, "*.py")):
        if lang in (kind, "all"):
            files[kind] = sorted(p for sub in subs for p in (root / sub).rglob(pat) if not config.skip_parts & set(p.relative_to(root).parts))
    return files

def build(root: Path, lang: str, min_lines: int, min_block: int, config: DupesConfig = DEFAULT_CONFIG):
    funcs: list[dict] = []
    wins: dict[str, list[tuple[str, int]]] = defaultdict(list)
    seqs: dict[str, list[tuple[int, str]]] = {}
    for kind, paths in collect(root, lang, config).items():
        for p in paths:
            text = p.read_text(encoding="utf-8-sig", errors="replace")
            rel = p.relative_to(root).as_posix()
            for fn in (gd_funcs(text) if kind == "gd" else py_funcs(text)):
                fn["file"] = rel
                if kind == "gd":
                    fn["exact"], fn["shape"] = gd_exact(fn), gd_shape(fn)
                fn["near"] = mask(fn["shape"]) if kind == "gd" else re.sub(r"Constant\(value=[^)]*\)", "C", fn["shape"])
                if len(fn["lines"]) - 1 >= min_lines:
                    funcs.append(fn)
            seq = [(n, s.strip()) for n, s in code_lines(text)]
            seqs[rel] = seq
            for i in range(len(seq) - min_block + 1):
                w = [mask(s) for _, s in seq[i:i + min_block]]
                if len(set(w)) < 4 or sum(1 for s in w if HEADER.match(s) or TRIVIAL.match(s)) * 4 >= len(w) * 3:
                    continue
                wins[hashlib.md5("\n".join(w).encode()).hexdigest()].append((rel, i))
    return funcs, wins, seqs

def func_groups(funcs: list[dict]) -> list[dict]:
    out, seen = [], set()
    for kind in ("exact", "shape", "near"):
        g: dict[str, list[dict]] = defaultdict(list)
        for f in funcs:
            g[f[kind]].append(f)
        for fs in g.values():
            keys = frozenset((f["file"], f["start"]) for f in fs)
            if len(fs) < 2 or keys in seen:
                continue
            seen.add(keys)
            n = len(fs[0]["lines"])
            out.append({"kind": kind, "lines": n, "copies": len(fs), "score": (len(fs) - 1) * n,
                        "where": ["%s:%d-%d %s" % (f["file"], f["start"], f["end"], f["name"]) for f in fs]})
    return out

def _hash(seq, i, k):
    return hashlib.md5("\n".join(mask(s) for _, s in seq[i:i + k]).encode()).hexdigest()

def block_groups(wins, seqs, min_block: int) -> list[dict]:
    out, done = [], set()
    for occ in wins.values():
        if len(occ) < 2:
            continue
        back = [(r, i - 1) for r, i in occ]
        if all(i > 0 for _, i in occ) and wins.get(_hash(seqs[back[0][0]], back[0][1], min_block)) == back:
            continue
        cur, ext = occ, 0
        while all(i + 1 + min_block <= len(seqs[r]) for r, i in cur):
            nxt = [(r, i + 1) for r, i in cur]
            if wins.get(_hash(seqs[nxt[0][0]], nxt[0][1], min_block)) != nxt:
                break
            cur, ext = nxt, ext + 1
        n = min_block + ext
        spans = [(r, seqs[r][i][0], seqs[r][i + n - 1][0]) for r, i in occ]
        if _overlap(spans) or frozenset(spans) in done:
            continue
        done.add(frozenset(spans))
        raw = {tuple(s for _, s in seqs[r][i:i + n]) for r, i in occ}
        out.append({"kind": "block" if len(raw) == 1 else "nblock", "lines": n, "copies": len(occ),
                    "score": (len(occ) - 1) * n, "where": ["%s:%d-%d" % s for s in spans]})
    return out

def _overlap(spans) -> bool:
    by: dict[str, list[tuple[int, int]]] = defaultdict(list)
    for r, a, b in spans:
        by[r].append((a, b))
    return any(x[1] >= y[0] for v in by.values() for x, y in zip(sorted(v), sorted(v)[1:]))

def drop_inside_funcs(blocks: list[dict], fgroups: list[dict]) -> list[dict]:
    """Drop a block clone whose every copy sits inside a function already reported as an exact/shape/near group."""
    ranges: dict[str, list[tuple[int, int]]] = defaultdict(list)
    for g in fgroups:
        for w in g["where"]:
            f, rest = w.rsplit(":", 1)
            a, b = rest.split(" ")[0].split("-")
            ranges[f].append((int(a), int(b)))
    keep = []
    for b in blocks:
        inside = 0
        for w in b["where"]:
            f, rest = w.rsplit(":", 1)
            a, z = map(int, rest.split("-"))
            inside += any(x <= a and z <= y for x, y in ranges.get(f, []))
        if inside < len(b["where"]):
            keep.append(b)
    return keep

def find(root: Path, lang: str = "all", min_lines: int = DEFAULT_MIN_LINES, min_block: int = DEFAULT_MIN_BLOCK, min_run: int = DEFAULT_MIN_RUN,
         min_clone: int = DEFAULT_MIN_CLONE, config: DupesConfig = DEFAULT_CONFIG) -> list[dict]:
    """Every finding row, ranked, each with a stable key."""
    funcs, wins, seqs = build(root, lang, min_lines, min_block, config)
    fg = func_groups(funcs)
    bg = drop_inside_funcs(block_groups(wins, seqs, min_block), fg)
    loose = dupes_clone.runs(seqs, min_run) + dupes_gate.drop_covered(dupes_clone.clones(seqs, min_clone, HEADER), fg + bg)
    rows = sorted(fg + bg + loose, key=lambda r: (-r["score"], r["where"]))
    dupes_gate.add_keys(rows, seqs)
    return rows


def run(root: Path, *, lang: str = "all", min_lines: int = DEFAULT_MIN_LINES, min_block: int = DEFAULT_MIN_BLOCK, min_run: int = DEFAULT_MIN_RUN,
        min_clone: int = DEFAULT_MIN_CLONE, gate: bool = False, gate_score: int = DEFAULT_GATE_SCORE, top: int = 40,
        config: DupesConfig = DEFAULT_CONFIG):
    """The dupes checker as a Report (see godot_qa.model).

    Without gate this is the demo's finder mode: status INFO, every row
    reported. With gate, rows are checked against the allow file
    (dupes_gate.check): PASS when every gated row is listed with a
    reason and no entry is stale, FAIL otherwise — including when the
    allow file itself cannot be used, which FAILs naming the file
    instead of raising.
    """
    from .model import DataFileError, Report

    rows = find(root, lang, min_lines, min_block, min_run, min_clone, config)
    counts = {k: sum(1 for r in rows if r["kind"] == k) for k in KINDS}
    lines = ["dupes lang=%s min_lines=%d min_block=%d min_run=%d min_clone=%d gate_score=%d" % (
        lang, min_lines, min_block, min_run, min_clone, gate_score)]
    lines += dupes_gate.summary(rows, KINDS)
    fields: dict = {"findings": len(rows), **counts}
    status = "INFO"
    if gate:
        try:
            g = dupes_gate.check(root, rows, gate_score, config.allow_rel)
        except DataFileError as e:
            lines.append(str(e))
            return Report(checker="dupes", status="FAIL", counts=counts, rows=rows,
                          lines=lines, fields=fields)
        bad = len(g["new"]) + len(g["stale"]) + len(g["nowhy"])
        status = "FAIL" if bad else "PASS"
        fields.update({"gated": len(g["gated"]), "kept": len(g["kept"]), "new": len(g["new"]),
                       "stale": len(g["stale"]), "nowhy": len(g["nowhy"])})
        lines.append("gate gated=%d kept=%d new=%d stale=%d nowhy=%d (allow: %s)" % (
            len(g["gated"]), len(g["kept"]), len(g["new"]), len(g["stale"]), len(g["nowhy"]), config.allow_rel))
        lines += ["NEW " + dupes_gate.row_line(r) for r in g["new"]]
        lines += ["STALE key=%s %s %s" % (a["key"], a.get("kind", ""), " | ".join(a.get("where", []))) for a in g["stale"]]
        if bad:
            lines.append("next: refactor each NEW row into a shared helper/data, or add it to %s with a why; drop STALE keys" % config.allow_rel)
    lines += [dupes_gate.row_line(r) for r in rows[:top]]
    if len(rows) > top:
        lines.append("... %d more rows (raise top to see them)" % (len(rows) - top))
    return Report(checker="dupes", status=status, counts=counts, rows=rows, lines=lines, fields=fields)
