from __future__ import annotations
import math
import re
from datetime import date, datetime, timezone
from pathlib import Path
from ..found import (
    Found,
    _content_line,
    _folded_block,
    _gh,
    _gh_json,
    _gh_on_path,
    _git,
    _root,
    _yaml_scalar,
    parse_routes,
)
from .citations import _citations, _derived_status, _stands_ahead


def _pace(
    start_s: str, deadline_s: str, done: int, total: int, today: date
) -> dict | None:
    """The structured pace read, mirroring gameright.doc.roadmap's
    pace_lines rules with every piece weighing 1: counted items
    only, verdict by the rounded delta against the schedule's
    expectation, the ETA from the burn rate with the same epsilon
    guard against float dust rounding an exact projection up."""
    if not start_s and not deadline_s:
        return None
    open_count = total - done
    start = date.fromisoformat(start_s) if start_s else None
    deadline = date.fromisoformat(deadline_s) if deadline_s else None
    if deadline is not None and start is None:
        days = (deadline - today).days
        pace: dict = {"deadline": deadline_s, "days_remaining": days}
        if open_count <= 0:
            pace["state"] = "done"
        elif days > 0:
            pace.update(
                state="open",
                open_pieces=open_count,
                needed_per_day=round(open_count / days, 2),
            )
        elif days == 0:
            pace.update(state="due-today", open_pieces=open_count)
        else:
            pace.update(
                state="passed", open_pieces=open_count, days_overdue=-days
            )
        return pace
    assert start is not None
    pace = {"start": start_s}
    if deadline is not None:
        pace["deadline"] = deadline_s
    elapsed = (today - start).days
    if elapsed < 0:
        pace["state"] = "not-started"
        return pace
    if deadline is not None and deadline <= start:
        pace["state"] = "no-pace"
        return pace
    if open_count <= 0:
        pace["state"] = "complete"
        return pace
    if elapsed == 0 or done <= 0:
        pace["state"] = "no-pace-yet"
        return pace
    rate = done / elapsed
    eta = date.fromordinal(
        today.toordinal() + math.ceil(open_count / rate - 1e-9)
    ).isoformat()
    pace["eta"] = eta
    pace["rate_per_day"] = round(rate, 2)
    if deadline is not None:
        period = (deadline - start).days
        expected = total * min(elapsed, period) / period
        delta = done - expected
        if round(delta) == 0:
            pace["state"] = "on-pace"
        elif delta > 0:
            pace.update(state="ahead", by_pieces=int(round(delta)))
        else:
            pace.update(state="behind", by_pieces=int(round(-delta)))
        if today > deadline:
            pace["deadline_passed"] = True
    else:
        pace["state"] = "no-deadline"
    return pace
