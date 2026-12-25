from __future__ import annotations
import hashlib
import re
from collections import defaultdict
from pathlib import Path
from .. import dupes_clone, dupes_gate
from .config import DEFAULT_CONFIG, DEFAULT_GATE_SCORE, DEFAULT_MIN_BLOCK, DEFAULT_MIN_CLONE, DEFAULT_MIN_LINES, DEFAULT_MIN_RUN, DupesConfig
from .normalize import HEADER, KINDS, TRIVIAL, code_lines, gd_exact, gd_funcs, gd_shape, mask, py_funcs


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
    from ..model import DataFileError, Report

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
