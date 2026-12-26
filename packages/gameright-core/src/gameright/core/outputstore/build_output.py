from __future__ import annotations
from pathlib import Path
from ..found import Found, RootRefusal, _root
from .store_dirname import OutputStore, store_dir


def build_output(
    store: OutputStore,
    handle: str = "",
    *,
    start: int = 1,
    count: int = 50,
    match: str = "",
) -> Found:
    """The ``look output`` read: list, page, or search stored bodies."""
    if not handle:
        rows = store.entries()
        if not rows:
            return Found(
                lines=[
                    f"No stored output under {store.root}.",
                    "The store is a cache: it fills when a command's body "
                    "exceeds the stdout budget, and it may be deleted at "
                    "any time — it is never the source of a fact.",
                ],
                status="INFO",
                fields={"store": str(store.root), "entries": 0},
            )
        lines = [f"Stored output under {store.root} (newest first):"]
        for row in rows:
            lines.append(
                f"  {row.get('handle', ''):<6} {row.get('stamp', '')}  "
                f"{row.get('label', '')}  {row.get('lines', 0)} lines, "
                f"{row.get('bytes', 0)} bytes"
            )
        lines.append("Page one with: gameright look output <handle>")
        return Found(
            lines=lines,
            status="INFO",
            fields={"store": str(store.root), "entries": len(rows)},
        )
    body = store.get(handle)
    if body is None:
        return Found(
            lines=[
                f"No stored output {handle}.",
                "The store is a cache and is never the source of a fact: "
                "the entry was pruned by the retention budgets or the "
                "store was deleted. Re-run the command to produce it again.",
            ],
            status="INFO",
            fields={"handle": handle, "found": 0},
        )
    row = store.describe(handle) or {}
    label = str(row.get("label", ""))
    head = f"{handle} — {label + ', ' if label else ''}{len(body)} lines stored"
    if match:
        hits = [
            (number, text)
            for number, text in enumerate(body, 1)
            if match in text
        ]
        lines = [head + f"; {len(hits)} line(s) match {match!r}:"]
        lines += [f"{number}: {text}" for number, text in hits]
        return Found(
            lines=lines,
            status="INFO",
            fields={"handle": handle, "lines": len(body), "matched": len(hits)},
        )
    start = max(1, start)
    count = max(1, count)
    page = body[start - 1 : start - 1 + count]
    if not page:
        return Found(
            lines=[
                head + f"; line {start} is past the body's {len(body)} lines.",
                "Nothing was served — page from an earlier line.",
            ],
            status="INFO",
            fields={"handle": handle, "lines": len(body), "found": 0},
        )
    last = start - 1 + len(page)
    lines = [head + f"; lines {start}-{last}:"]
    lines += page
    if last < len(body):
        lines.append(
            f"... {len(body) - last} more line(s); "
            f"continue with --start {last + 1}"
        )
    return Found(
        lines=lines,
        status="INFO",
        fields={"handle": handle, "lines": len(body), "from": start, "to": last},
    )


def output(ctx) -> tuple[str, dict]:
    """``gameright look output``: page or search a stored body."""
    try:
        root = _root(ctx)
    except RootRefusal:
        root = Path.cwd()
    found = build_output(
        OutputStore(store_dir(root)),
        str(getattr(ctx.args, "handle", "") or ""),
        start=int(getattr(ctx.args, "start", 1) or 1),
        count=int(getattr(ctx.args, "count", 50) or 50),
        match=str(getattr(ctx.args, "match", "") or ""),
    )
    ctx.out.extend(found.lines)
    return found.status, found.fields
