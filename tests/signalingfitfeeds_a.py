from __future__ import annotations

import json
import time
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent


try:
    from playwright.sync_api import sync_playwright
except ImportError:  # pragma: no cover - environment without the browser
    sync_playwright = None


JOURNAL_URL = "https://vincentv-laptop.tail34b98c.ts.net/feed"


CORS = {"access-control-allow-origin": "*"}


def _worker(desk: str, wid: str, ref: str, at: int,
            line: str | None = None, phase: str | None = None,
            door: str | None = None,
            readonly: bool = False) -> dict:
    e = {"type": "worker started", "occurred_at": at,
         "sub_contact": desk, "worker": wid, "refs": {"issue_ref": ref}}
    if line:
        e["line"] = line
        e["line_source"] = "authored"
    if phase:
        e["phase"] = phase
    if door:
        e["door"] = door
    if readonly:
        # The read-only marking (GR #1453) rides the
        # started movement's refs, as the dispatch writes
        # it and the runtime's record carries it.
        e["refs"]["readonly"] = True
    return e


def door_shaped_feed() -> dict:
    """The grouping specimen (#1162): one desk whose workers
    stand in two doors and out of any door. "the rename
    chain" holds a gather worker who started first and a
    prove worker who started last; "the signal family"
    holds one prove worker between them; and a gather
    worker carries no door at all. Door first, the column
    stands: the chain's gather, the chain's prove, the
    family's prove, then the door-less gather — start order
    alone would stand them in arrival order, and phase
    alone would stand both gathers above both proves. One
    desk, so the fit stands shallow and the labels stand."""
    now = int(time.time())
    events = [
        _worker("GameRight", "w-chain-b", "GameRight#1051",
                now - 3000, phase="gather", door="the rename chain"),
        _worker("GameRight", "w-signal-a", "GameRight#951",
                now - 2400, phase="prove", door="the signal family"),
        _worker("GameRight", "w-chain-a", "GameRight#1055",
                now - 1800, phase="prove", door="the rename chain"),
        _worker("GameRight", "w-loose", "GameRight#1162",
                now - 1200, phase="gather"),
    ]
    events.sort(key=lambda e: e["occurred_at"])
    return {"events": events, "served_at": now, "viewers": 1}


def resolved_door_feed() -> dict:
    """The resolved-door specimen (#1229): one desk whose
    workers carry the door the re-derived supply carries —
    "signal", a door of GameRight's carried map, the value
    the wrapper's resolution writes — and one worker
    carrying no door at all, the record of a statement that
    never resolved. The two resolved workers band under the
    map's door; the door-less worker stands ungrouped after
    them, under no label."""
    now = int(time.time())
    events = [
        _worker("GameRight", "w-resolved-b", "GameRight#1229",
                now - 3000, phase="gather", door="signal"),
        _worker("GameRight", "w-resolved-a", "GameRight#1229",
                now - 1800, phase="prove", door="signal"),
        _worker("GameRight", "w-unresolved", "GameRight#1229",
                now - 1200, phase="gather"),
    ]
    events.sort(key=lambda e: e["occurred_at"])
    return {"events": events, "served_at": now, "viewers": 1}


def door_two_desk_feed() -> dict:
    """The per-desk specimen (#1162): two desks carrying a
    door of the same name. Grouping is per desk — the
    DepthDriver worker stands in its own column under its
    own desk's band, never gathered into GameRight's — and
    the banding, a place, stands at any scale, so this set
    asserts places and doors, not labels."""
    now = int(time.time())
    events = [
        _worker("GameRight", "w-chain-b", "GameRight#1051",
                now - 3000, phase="gather", door="the rename chain"),
        _worker("GameRight", "w-signal-a", "GameRight#951",
                now - 2400, phase="prove", door="the signal family"),
        _worker("DepthDriver HQ", "w-dd-chain", "DepthDriver#2340",
                now - 2000, phase="implement", door="the rename chain"),
        _worker("GameRight", "w-chain-a", "GameRight#1055",
                now - 1800, phase="prove", door="the rename chain"),
        _worker("GameRight", "w-loose", "GameRight#1162",
                now - 1200, phase="gather"),
    ]
    events.sort(key=lambda e: e["occurred_at"])
    return {"events": events, "served_at": now, "viewers": 1}


def population_feed() -> dict:
    """The desk population specimen (#1436): the drawn desk
    set is the declared population, not the feed's activity.
    One desk's only worker has finished (GameRight), one
    desk works (DepthDriver), the rest of the house never
    appears — and two names the old fold keyed forever
    stand in the feed: a specimen's stamp on an item alone,
    and the queue poller's job. The drawn set is the nine,
    exactly: the finished worker's desk stands empty, the
    silent desks stand, and neither specimen name keys a
    desk."""
    now = int(time.time())
    events = [
        _worker("GameRight", "w-done", "GameRight#1436",
                now - 1200),
        {"type": "worker finished", "occurred_at": now - 300,
         "sub_contact": "GameRight", "worker": "w-done",
         "refs": {"issue_ref": "GameRight#1436"}},
        _worker("DepthDriver", "w-live", "DepthDriver#2601",
                now - 900),
        {"type": "issue.opened", "occurred_at": now - 800,
         "sub_contact": "Specimen Desk",
         "repo": "ViraXVespa/GameRight",
         "refs": {"issue": 9999},
         "summary": "ViraXVespa/GameRight#9999 Issue opened: "
                    "A specimen the census caught"},
        {"type": "job started", "occurred_at": now - 700,
         "sub_contact": "queue-poller", "worker": "poller-1",
         "refs": {"job_id": "job-specimen-1"}},
    ]
    events.sort(key=lambda e: e["occurred_at"])
    return {"events": events, "served_at": now, "viewers": 1}


def door_tall_feed() -> dict:
    """The floor specimen (#1162): one desk, twenty workers
    in two doors of ten — a column tall enough that the fit
    deepens past the labels' band (0.62), where the door
    labels thin in the fit's order and the banding, the
    doors on the nodes, and every place stand."""
    now = int(time.time())
    events: list[dict] = []
    for i in range(10):
        events.append(_worker(
            "GameRight", f"w-winter{i + 1}", f"GameRight#{4101 + i}",
            now - 5000 + i * 60, door="the winter batch"))
    for i in range(10):
        events.append(_worker(
            "GameRight", f"w-spring{i + 1}", f"GameRight#{4201 + i}",
            now - 4000 + i * 60, door="the spring batch"))
    events.sort(key=lambda e: e["occurred_at"])
    return {"events": events, "served_at": now, "viewers": 1}


def phase_shaped_feed() -> dict:
    """One desk, three standing workers (#1079): the earliest
    starter states prove, the latest states gather, and the
    middle one states nothing — so start order alone would
    stand them prove, silent, gather, and only the phase
    bands stand them in the loop's order: the silent worker
    (derived gather) and the gather worker above the prove
    worker, however late each of them started."""
    now = int(time.time())
    events = [
        _worker("GameRight", "w-prove", "GameRight#1101",
                now - 3000, phase="prove"),
        _worker("GameRight", "w-silent", "GameRight#1102",
                now - 2400),
        _worker("GameRight", "w-gather", "GameRight#1103",
                now - 1800, phase="gather"),
    ]
    events.sort(key=lambda e: e["occurred_at"])
    return {"events": events, "served_at": now, "viewers": 1}


def stack_shaped_feed(count: int) -> dict:
    """One desk, `count` workers in one group (#1177): no
    doors, no stated phases — one band, so the whole set
    arranges by the stacking law for its count, in start
    order."""
    now = int(time.time())
    events = [_worker("GameRight", f"w-stack-{i + 1}",
                      f"GameRight#{3501 + i}", now - 3000 + i * 60)
              for i in range(count)]
    events.sort(key=lambda e: e["occurred_at"])
    return {"events": events, "served_at": now, "viewers": 1}
