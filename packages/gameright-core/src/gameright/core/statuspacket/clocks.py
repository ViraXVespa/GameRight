from __future__ import annotations
from datetime import date, datetime, timezone
from pathlib import Path
from .configkeys import ARCHIVE_DIR_REL, ROLLING_REL, STATE_REL, _hhmmss, _iso, _parse_deadline, _parse_ts
from .watch import Watch


# ---------------------------------------------------------------------------
# the clocks — the report format's opening pair, computed by the
# packet itself (issue #475) so no coordinator re-derives them.
# ---------------------------------------------------------------------------


def _clocks(
    watch: Watch,
    per_requester: dict[str, str],
    moment: datetime,
) -> dict:
    """The packet's ``clocks`` section, from the watch's declared
    deadlines and the requester's pre-advance watermarks.

    The deadline clock names the nearest future deadline among
    the declared ones; with none declared, or every one past, the
    clock is the named absence — the report renderer refuses on
    it rather than printing a countdown to nothing. The
    since-last-report clock measures from the newest pre-advance
    watermark across the pool (the previous read's finish: every
    repo that read advanced carries the instant its own read
    finished), and names the state file it read as its
    provenance; a requester with no
    watermark standing is on its baseline run and carries the
    absence instead."""
    declared: list[tuple[datetime, str]] = []
    for name, text in watch.deadlines.items():
        instant = _parse_deadline(text)
        if instant is not None:
            declared.append((instant, name))
    deadline_clock: dict
    if not declared:
        deadline_clock = {"state": "none-declared"}
    else:
        future = [(i, n) for i, n in declared if i > moment]
        if future:
            instant, name = min(future)
            remaining = int((instant - moment).total_seconds())
            deadline_clock = {
                "state": "live",
                "name": name,
                "at": _iso(instant),
                "remaining_seconds": remaining,
                "remaining": _hhmmss(remaining),
            }
        else:
            instant, name = max(declared)
            deadline_clock = {
                "state": "all-passed",
                "nearest_past": {"name": name, "at": _iso(instant)},
            }
    previous: datetime | None = None
    for repo in watch.repos:
        instant = _parse_ts(per_requester.get(repo, ""))
        if instant is not None and (previous is None or instant > previous):
            previous = instant
    since_clock: dict
    if previous is None:
        since_clock = {
            "state": "first-run",
            "source": (
                f"no watermark stands in {STATE_REL} for requester "
                f"{watch.requester!r} — this run is its baseline"
            ),
        }
    else:
        elapsed = int((moment - previous).total_seconds())
        since_clock = {
            "state": "measured",
            "seconds": elapsed,
            "elapsed": _hhmmss(elapsed),
            "previous_run_at": _iso(previous),
            "source": (
                f"the {STATE_REL} watermark for requester "
                f"{watch.requester!r}, read before this run "
                f"advanced it (the previous read finished "
                f"{_iso(previous)})"
            ),
        }
    return {"deadline": deadline_clock, "since_last_report": since_clock}


def _clock_line(clocks: dict) -> str:
    """The two clocks in one summary line for the packet's own
    output — the same facts the packet's ``clocks`` section
    carries, in words."""
    deadline = clocks["deadline"]
    if deadline["state"] == "live":
        words = (
            f"{deadline['remaining']} to the {deadline['name']} "
            f"deadline ({deadline['at']})"
        )
    elif deadline["state"] == "all-passed":
        past = deadline["nearest_past"]
        words = (
            f"every declared deadline has passed (the nearest, "
            f"{past['name']}, fell at {past['at']}), so no "
            "countdown is carried"
        )
    else:
        words = (
            "no deadline is declared for this watch, so no "
            "countdown is carried"
        )
    since = clocks["since_last_report"]
    if since["state"] == "measured":
        words += (
            f"; {since['elapsed']} since the last report "
            f"({since['previous_run_at']})"
        )
    else:
        words += (
            "; this run is the requester's baseline, so no "
            "since-last-report span is carried"
        )
    return f"clocks: {words}."


# ---------------------------------------------------------------------------
# the packet run.
# ---------------------------------------------------------------------------


def _packet_path(root: Path, watch: Watch, moment: datetime) -> Path:
    if watch.mode == "rolling":
        return root / ROLLING_REL
    stamp = moment.astimezone(timezone.utc).strftime("%Y%m%d-%H%M%S")
    folder = root / ARCHIVE_DIR_REL
    candidate = folder / f"{watch.requester}-{stamp}.json"
    counter = 2
    while candidate.exists():
        candidate = folder / f"{watch.requester}-{stamp}-{counter}.json"
        counter += 1
    return candidate


def _digest_path(packet_path: Path) -> Path:
    """The digest's path, beside the packet's (issue #2723):
    the packet's own file name with ``-digest`` standing
    before its suffix — ``status-packet-digest.json`` beside
    the rolling packet, ``<requester>-<stamp>-digest.json``
    beside a stamped archive packet. The digest carries its
    own kind, so a reader globbing the packet's shape (the
    bullets gather's archive read) refuses it as a packet,
    exactly as it refuses any non-packet."""
    return packet_path.with_name(f"{packet_path.stem}-digest{packet_path.suffix}")


def _read_finish(now: datetime | None) -> datetime:
    """The stamp for a read that has just finished (issue
    #961's stamp rule): the run's own instant when the caller
    pinned one — tests pin windows by passing an explicit run
    instant, and a pinned run's reads finish at the pinned
    instant — else the wall clock at the moment the read
    completed. Each repo's watermark advances to its own
    read's finish, so the next window opens exactly where
    this read's coverage ended."""
    return now if now is not None else datetime.now(timezone.utc)
