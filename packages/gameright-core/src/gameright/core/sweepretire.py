"""``gameright sweep retire-verify``: the handler (issue #1047).

The door into the retirement verifier. For each named
directory it gathers the full evidence set through
``retirecollect`` (git state, merged and unpushed commits,
open PRs) judged against the run's shared surfaces from
``retirewatch`` (the process table, consumer references
over the surfaces the caller names), and renders each
disposition from the fixed table in ``retireverify``.

The verifier only verifies — it removes nothing, writes
nothing to a candidate's working tree, and its one write
to a repo is the origin ref fetch (metadata), which
--no-fetch stands down. A directory whose state cannot be
read is a hold, never a guess, so a run that completes is
a PASS however the verdicts fall; the run refuses, in
plain words and before verifying anything, only on its
own inputs (no directory named, a consumer surface or
process table that does not stand).

MCP classification (see ``gameright.core.mcp.ACCESS``):
``sweep retire-verify`` is a **write** — the fetch updates
the candidate repo's origin refs; the safe direction for
a read-only default, as with ``sweep surface``.
"""
from __future__ import annotations

from pathlib import Path

from . import retirecollect, retireverify, retirewatch


def _split(raw: str) -> list[str]:
    return [part.strip() for part in raw.split(",") if part.strip()]


def retire_verify(ctx) -> tuple[str, dict]:
    """Handler for ``gameright sweep retire-verify``."""
    paths = _split(str(getattr(ctx.args, "paths", "") or ""))
    main = str(getattr(ctx.args, "main", "") or "main").strip()
    fetch = not bool(getattr(ctx.args, "no_fetch", False))
    roots = [Path(r) for r in
             _split(str(getattr(ctx.args, "consumer_root", "") or ""))]
    table_arg = str(getattr(ctx.args, "process_table", "") or "")

    def refuse(message: str, error: str) -> tuple[str, dict]:
        ctx.out.line(f"sweep retire-verify: {message}")
        return "FAIL", {"error": error}

    if not paths:
        return refuse("no directory named — nothing was verified.",
                      "no-paths")
    for root in roots:
        if not root.is_dir():
            return refuse(
                f"consumer surface {root} does not stand — "
                "nothing was verified.", "consumer-root-missing")
    table_path = Path(table_arg) if table_arg else None
    if table_path is not None and not table_path.is_file():
        return refuse(
            f"process table {table_path} does not stand — "
            "nothing was verified.", "process-table-missing")

    candidates = [Path(p) for p in paths]
    rows = retirewatch.read_process_table(table_path)
    consumers: dict[str, tuple[list[str], list[str]]] = {}
    if roots:
        names = [c.name for c in candidates]
        consumers = retirewatch.consumer_refs(names, roots, candidates)

    ctx.out.line(
        f"retire-verify: {len(candidates)} director"
        f"{'y' if len(candidates) == 1 else 'ies'}; main branch "
        f"'{main}'; refs {'fetched' if fetch else 'as found'}; "
        f"process table: "
        f"{'supplied' if table_path else (retirewatch.table_source() if rows is not None else 'unreadable')}; "
        f"consumer surfaces: "
        f"{len(roots) if roots else 'none named'}")
    fetched: set[str] = set()
    counts = {retireverify.SAFE: 0, retireverify.UNMERGED: 0,
              retireverify.DISQUALIFIED: 0}
    for candidate in candidates:
        ev = retirecollect.collect(
            candidate, main=main, fetch=fetch, fetched=fetched,
            process_rows=rows,
            consumers=consumers.get(candidate.name),
            consumer_surfaces=len(roots),
        )
        cls, reason = retireverify.disposition(ev)
        counts[cls] += 1
        ctx.out.line(f"{ev.path}")
        for line in retireverify.evidence_lines(ev):
            ctx.out.line(line)
        ctx.out.line(f"  disposition: {cls} — {reason}")
    return "PASS", {
        "verified": len(candidates),
        "safe_to_remove": counts[retireverify.SAFE],
        "holds_unmerged_work": counts[retireverify.UNMERGED],
        "disqualified": counts[retireverify.DISQUALIFIED],
    }
