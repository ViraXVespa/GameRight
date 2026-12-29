"""`prove unused --paths/--baseline/--plan-out`: the chunk view as a report."""
from __future__ import annotations

import json
from pathlib import Path

from gameright.core.found import Found

from . import view


def _fail(msg: str, error: str) -> Found:
    return Found(lines=[msg], status="FAIL", fields={"error": error})


def chunk_found(root: Path, paths: list[str], baseline: str | None, plan_out: str | None,
               chunk: str | None, limit: int) -> Found:
    if (baseline or plan_out) and not paths:
        return _fail("--baseline and --plan-out need --paths: they describe one chunk. Nothing was swept.", "needs-paths")
    if plan_out and not chunk:
        return _fail("--plan-out needs --chunk N, the label of the plan block. Nothing was written.", "needs-chunk")
    # The baseline stands read before the sweep: a missing or unreadable
    # baseline fails the call on its own, and the whole-tree sweep's price
    # is paid only by a call that will compare against it (issue #2615).
    saved = None
    if baseline:
        bp = Path(baseline)
        if not bp.is_absolute():
            bp = root / bp if not bp.is_file() else bp
        if not bp.is_file():
            return _fail(f"baseline not found: {baseline}. Nothing was compared.", "baseline-missing")
        try:
            saved = json.loads(bp.read_text(encoding="utf-8"))
        except (ValueError, KeyError, TypeError) as exc:
            return _fail(f"baseline {baseline} is not a saved chunk view: {exc}", "baseline-bad")
    try:
        ch = view.build(root, list(paths))
    except Exception as exc:  # a hold file or unreadable tree: name it
        return _fail(f"the unused sweep could not run: {exc}", "sweep")
    if baseline:
        try:
            ch["diff"] = view.diff(saved, ch)
        except (ValueError, KeyError, TypeError) as exc:
            return _fail(f"baseline {baseline} is not a saved chunk view: {exc}", "baseline-bad")
    out = root / view.LOG_DIR / "unused-chunk.json"
    view.save(out, ch)
    lines = view.console(ch, limit)
    fields = {"files": len(ch["files"]), "rows": sum(ch["counts"].values())}
    if plan_out:
        how = view.write_plan(Path(plan_out) if Path(plan_out).is_absolute() else root / plan_out,
                              view.plan_md(ch, str(chunk)), str(chunk))
        lines.append(f"plan block {chunk} {how} in {plan_out}")
        fields["plan"] = how
    lines.append(f"json: {view.LOG_DIR}/unused-chunk.json")
    return Found(lines=lines, status="PASS", fields=fields)
