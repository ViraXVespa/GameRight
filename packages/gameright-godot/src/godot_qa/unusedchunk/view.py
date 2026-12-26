"""The chunk view of `prove unused --paths`: in-chunk rows, baseline diff, plan block.

Restored from the demo's lint unused chunk view. GDScript rows come from
the godot-qa unused sweep; Python rows from pysweep. Nothing here edits
the tree; --plan-out writes only the named plan file.
"""
from __future__ import annotations

import json
import re
import subprocess
from collections import Counter
from datetime import datetime
from pathlib import Path

from .globs import glob_re, in_chunk
from .pysweep import python_rows

LOG_DIR = "_logs/unused-funcs"


def _tip(root: Path) -> tuple[str, bool]:
    def run(*a: str) -> str:
        try:
            return subprocess.run(["git", *a], cwd=root, capture_output=True, text=True, timeout=30).stdout.strip()
        except (OSError, subprocess.SubprocessError):
            return ""
    return run("rev-parse", "--short=8", "HEAD"), bool(run("status", "--porcelain"))


def _row(kind: str, r) -> dict:
    if isinstance(r, dict):
        return dict(r, kind=kind)
    rel, line, name, *_rest = tuple(r) + (0, "")
    return {"kind": kind, "rel": rel, "line": line, "name": name}


def build(root: Path, paths: list[str]) -> dict:
    from ..unused import report

    rx = glob_re(paths)
    inside = lambda rel: in_chunk(rx, rel)
    res = report.sweep(root)
    rows: dict[str, list[dict]] = {}
    for group in ("rows", "legacy"):
        for kind, items in res[group].items():
            kept = [_row(kind, r) for r in items if inside(_row(kind, r)["rel"])]
            if kept:
                rows.setdefault(kind, []).extend(kept)
    for kind, key in (("apply_ready", "verified"), ("apply_refused", "refused")):
        kept = [_row(kind, r) for r in res[key] if inside(_row(kind, r)["rel"])]
        if kept:
            rows[kind] = kept
    gd = sorted(s for s in res["graph"].scripts if inside(s))
    py, pyrows = python_rows(root, inside)
    rows.update(pyrows)
    refused = {(r["rel"], r["name"]): r.get("refuse", "") for r in rows.get("apply_refused", [])}
    for items in rows.values():
        for r in items:
            r.setdefault("keep", refused.get((r["rel"], r["name"])) or r.get("why", ""))
    tip, dirty = _tip(root)
    return {
        "globs": list(paths),
        "files": gd + py,
        "tip": tip,
        "dirty": dirty,
        "counts": {k: len(v) for k, v in sorted(rows.items())},
        "rows": rows,
    }


def _keys(ch: dict) -> set[tuple[str, str, str]]:
    return {(k, r["rel"], str(r["name"])) for k, v in ch["rows"].items() for r in v}


def diff(before: dict, after: dict) -> dict:
    kinds = sorted(set(before.get("counts", {})) | set(after["counts"]))
    b, a = _keys(before), _keys(after)
    return {
        "tip_before": before.get("tip", ""),
        "counts": {k: [before.get("counts", {}).get(k, 0), after["counts"].get(k, 0)] for k in kinds},
        "gone": sorted("\t".join(x) for x in b - a),
        "new": sorted("\t".join(x) for x in a - b),
    }


def console(ch: dict, limit: int) -> list[str]:
    out = [f"chunk: {len(ch['files'])} files, {sum(ch['counts'].values())} rows ({' '.join(ch['globs'])})",
           "counts: " + (" ".join(f"{k}={v}" for k, v in ch["counts"].items()) or "none")]
    d = ch.get("diff")
    if d:
        moved = " ".join(f"{k} {b}->{a}" for k, (b, a) in d["counts"].items() if b != a)
        tail = f" (gone {len(d['gone'])}, new {len(d['new'])})"
        out.append(f"vs baseline {d['tip_before'] or '?'}: " + (moved + tail if moved or d["gone"] or d["new"] else "no change"))
    shown = []
    for kind, items in ch["rows"].items():
        if kind == "apply_refused":
            continue
        for r in items:
            shown.append(f"{kind}\t{r['rel']}:{r.get('line', 0)}\t{r['name']}\t{str(r.get('keep', ''))[:100]}")
    room = max(4, limit)
    out += shown[:room]
    if len(shown) > room:
        out.append(f"... {len(shown) - room} more rows (--limit N; unused-chunk.json has all)")
    return out


def _short(why: str) -> str:
    return re.sub(r":\d+(\(\w+\))?", "", why)[:110] or "-"


def plan_md(ch: dict, chunk_no: str) -> str:
    when = datetime.now().astimezone().strftime("%Y-%m-%d %H:%M %Z")
    d = ch.get("diff")
    lines = [f"<!-- unused-chunk {chunk_no} -->",
             f"#### Chunk {chunk_no} sweep (`{ch['tip']}`{', dirty tree' if ch['dirty'] else ''}; {when})", "",
             "Scope: " + ", ".join(f"`{x}`" for x in ch["globs"]) + f" ({len(ch['files'])} files).", ""]
    lines += ["| kind | before | after |", "|---|---|---|"] if d else ["| kind | rows |", "|---|---|"]
    if d:
        lines += [f"| {k} | {b} | {a} |" for k, (b, a) in d["counts"].items()]
    else:
        lines += [f"| {k} | {v} |" for k, v in ch["counts"].items()]
    lines += ["", "Leftovers and why:"]
    for kind, items in ch["rows"].items():
        if kind == "apply_refused":
            continue
        why = Counter(_short(str(r.get("keep", ""))) for r in items)
        lines.append(f"- {kind} ({len(items)}): " + "; ".join(f"{w} x{n}" if n > 1 else w for w, n in why.most_common(4))
                     + (f"; +{len(why) - 4} other reasons" if len(why) > 4 else ""))
    lines.append(f"<!-- /unused-chunk {chunk_no} -->")
    return "\n".join(lines) + "\n"


def write_plan(path: Path, block: str, chunk_no: str) -> str:
    text = path.read_text(encoding="utf-8") if path.is_file() else ""
    rx = re.compile(rf"<!-- unused-chunk {re.escape(chunk_no)} -->.*?<!-- /unused-chunk {re.escape(chunk_no)} -->\n?", re.S)
    if rx.search(text):
        text, how = rx.sub(lambda _m: block, text, count=1), "replaced"
    else:
        text, how = text.rstrip("\n") + ("\n\n" if text else "") + block, "appended"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return how


def save(path: Path, ch: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(ch, indent=1, sort_keys=True, default=str) + "\n", encoding="utf-8")
