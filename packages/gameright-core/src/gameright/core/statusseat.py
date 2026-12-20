"""Seat span records: the seat leg, measured (issue #1480).

The filing's measurement stands on this repo's own board
(2026-12-19): forty PRs merged in a day ran a median
18 minutes open to merged, while the seats that produced
them ran 1.6 to 3.3 hours apiece. The hours live before
the PR opens — in the seat leg — and before this command
the leg stood nowhere as data: each seat's cycle was an
excavation through its chat record, retold from memory.
This is the instrumentation the filing commissions:
every seat's record gains its phase spans as fields, so
the next reading of the Author's question ("Builds really
shouldn't take hours") is a table, not an excavation.

One record per seat, in a store of the watching tree's,
carrying:

- ``seat`` — the seat's own id, as it claimed and emitted
  under;
- ``repo`` / ``issue`` — the work the cycle carried;
- ``date`` — the landing's date;
- ``build`` — ``small`` (a form change, a toggle, a label
  cure — the class the acceptance's 30-minute median is
  stated over) or ``large`` (an honestly big build);
- ``contention`` — the pool state the cycle ran under,
  in the seat's own short words (the seats it shared the
  machine with, or that it ran alone);
- the spans, in whole seconds: ``setup_s`` (the tree,
  the worktree and the environment, ready to build),
  ``survey_s`` (Gather and Understand: the reads the
  build stood on), ``build_s`` (Implement: the writing),
  ``prove_cheap_s`` and ``prove_heavy_local_s`` — the
  Prove leg's two halves as **separate figures**, on the
  Author's term (2026-12-19): the cheap gates are the
  local half by design; a heavy suite run locally is the
  board's half pulled back onto the small CPU, and the
  record names it apart so the indictment is a number —
  ``ci_wait_s`` (the heavy half on the board, open to
  settled), ``regates`` (how many times the seat re-gated
  against a moved main), and ``landing_s`` (the landing
  act itself: merge, release, receipt, pickup).

Two ops stand over the store: ``status seat-span``
appends one seat's record (a seat id that already
stands refuses — first writing stands, a cycle is
recorded once, by the seat that ran it, in its
landing act), and ``status seat-table`` renders the
store as the acceptance's phase table — that read
lives in ``statusseattable``, split at the file
cap's seam. A record the table cannot parse fails
the read and names its file: a table built over a
silent skip would be a fabricated figure.

The store path resolves in order: ``--store PATH`` →
the ``seat_spans:`` path setting in design/status.yaml
(layered top-level / profile exactly like ``dispatch:``)
→ ``seat-spans.d`` at the watching tree's root. With
``--store`` given, the config is not loaded at all — the
gates-check rule, that an unrelated config problem must
not block the read.

MCP classification (see ``gameright.core.mcp.ACCESS``):
``seat-span`` is **write** (it appends the record);
``seat-table`` is **read** (it writes nothing).
"""
from __future__ import annotations

import re
from datetime import datetime, timezone
from pathlib import Path

from . import statuspacket
from .found import _root
from .statusseatrecord import (  # noqa: F401 — re-exported as the store's surface
    BUILD_CLASSES,
    SPAN_FIELDS,
    Refusal,
    SeatRecord,
    parse_record,
    render_record,
)

STORE_REL = "seat-spans.d"
STORE_README = "README.md"

_SEAT_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")
_REPO_RE = re.compile(r"^[^/\s]+/[^/\s]+$")
_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def _store_path(ctx) -> Path:
    """The store, resolved in the order the module head
    states. With --store the config is never loaded."""
    store = str(getattr(ctx.args, "store", "") or "")
    if store:
        return Path(store).expanduser().resolve()
    root = _root(ctx)
    config, problems = statuspacket.load_config(root)
    if problems:
        raise Refusal(
            "config",
            "the status config could not be read: " + "; ".join(problems),
        )
    requester = str(getattr(ctx.args, "requester", "") or "default")
    watch = statuspacket.resolve_watch(config, requester, None, "")
    if watch.seat_spans:
        return Path(watch.seat_spans).expanduser().resolve()
    return root / STORE_REL


def _whole(value: object, key: str) -> int:
    try:
        number = int(str(value))
    except (TypeError, ValueError):
        raise Refusal(
            "bad-span", f"--{key} reads {value!r}, not a whole second count"
        ) from None
    if number < 0:
        raise Refusal("bad-span", f"--{key} is negative ({number})")
    return number


def seat_span(ctx) -> tuple[str, dict]:
    """Handler for ``gameright status seat-span``."""
    try:
        return _seat_span(ctx)
    except Refusal as refusal:
        ctx.out.line(f"Seat span refused: {refusal.message}")
        return "FAIL", {"state": "refused", "error": refusal.slug}


def _seat_span(ctx) -> tuple[str, dict]:
    args = ctx.args
    seat = str(getattr(args, "seat", "") or "").strip()
    if not _SEAT_RE.match(seat):
        raise Refusal(
            "bad-seat",
            f"the seat id {seat!r} is not a plain id (letters, digits, "
            "'.', '_' or '-', opening on a letter or digit) — it names "
            "the record's file, so it carries no path or space",
        )
    repo = str(getattr(args, "repo", "") or "").strip()
    if not _REPO_RE.match(repo):
        raise Refusal(
            "bad-repo", f"the repo {repo!r} is not an owner/name slug"
        )
    issue = str(getattr(args, "issue", "") or "").strip()
    if not issue.isdigit():
        raise Refusal("bad-issue", f"the issue {issue!r} is not an issue number")
    build = str(getattr(args, "size", "") or "").strip()
    if build not in BUILD_CLASSES:
        raise Refusal(
            "bad-build",
            f"--size reads {build!r} — one of {', '.join(BUILD_CLASSES)}: "
            "small is a form change, a toggle, a label cure; large is an "
            "honestly big build",
        )
    date = str(getattr(args, "date", "") or "").strip() or datetime.now(
        timezone.utc
    ).strftime("%Y-%m-%d")
    if not _DATE_RE.match(date):
        raise Refusal(
            "bad-date", f"the date {date!r} is not a YYYY-MM-DD calendar date"
        )
    contention = str(getattr(args, "contention", "") or "").strip()
    if "\n" in contention:
        raise Refusal(
            "bad-contention", "the contention note carries a line break"
        )
    spans = {
        name: _whole(getattr(args, name, None), name.replace("_", "-"))
        for name in SPAN_FIELDS
    }
    regates = _whole(getattr(args, "regates", None), "regates")
    record = SeatRecord(
        seat=seat,
        repo=repo,
        issue=issue,
        date=date,
        build=build,
        contention=contention,
        spans=spans,
        regates=regates,
    )
    store = _store_path(ctx)
    target = store / f"{seat}.md"
    if target.exists():
        raise Refusal(
            "already-recorded",
            f"a span record for seat {seat} already stands at {target} — "
            "first writing stands; a cycle is recorded once",
        )
    store.mkdir(parents=True, exist_ok=True)
    target.write_text(render_record(record), encoding="utf-8")
    ctx.out.line(
        f"seat span recorded: {seat} ({repo}#{issue}, {build}) — "
        f"total {record.total}s over {len(SPAN_FIELDS)} phases, "
        f"{regates} re-gate(s)"
    )
    ctx.out.line(f"store: {store}")
    return "PASS", {
        "state": "recorded",
        "seat": seat,
        "repo": repo,
        "issue": issue,
        "build": build,
        "total_s": record.total,
        "store": str(store),
    }


# The table read lives in statusseattable (split at the
# file cap's seam); it is re-exported here so the record
# module stays the store's one import surface.
from .statusseattable import seat_table  # noqa: E402,F401
