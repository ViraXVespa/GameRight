"""The signaling page's fit, proven by a script (#951).

The Author's finding of 2026-12-17 — "You had to scroll to
see this but somehow didn't figure out that's unacceptable."
— is answered by the fit: the whole tree (the Orchestrator
at the top, the desks dealt into grouped rows and offset
vertically — GR #1350's reimagined layout, never a
horizontally aligned line — each desk's workers arranged
under it by the stacking law over the desk's whole sequence,
the GPU branch) stands on the screen at once, scaled
by a view transform, and the tree region never scrolls in
either direction. That promise is proven here by rendering
the generated page in a real browser at a phone's size
(360x800 CSS px — 720x1600 device px at DPR 2, the
Author's screen target) against a live-shaped set —
several desks, a tall column, the GPU branch standing —
and asserting the rendered facts:

- the tree region's scroll size does not exceed its client
  size in either axis (test_tree_region_never_scrolls_at_
  phone_size) — a future form that quietly reintroduces
  scrolling fails this suite instead of reaching the Author;
- every node's rendered box stands inside the tree region;
- the fit engages on the tall set (its scale is below 1)
  and recomputes smaller when the set grows, and again when
  the viewport changes — the places never move, the view
  transform does;
- the page itself never widens or lengthens past the
  viewport — no list sections stand in the page's order
  at all (the re-derived §6, #1207, as cured by #1219):
  the scene and the dock are the whole page, the status
  indicator floating at the top right;
- the flyout opens at its node under the fitted coordinates
  and stays inside the viewport;
- the GUIP phase bands order a desk's sequence in the
  loop's order — a stated phase and a derived one standing
  in the same band, a later band after an earlier whatever
  the start order was — and the flyout names each worker's
  phase with the kind of read it is, stated or derived
  (issue #1079);
- the controls stand in the bottom panel's dock — the
  monitor panel, the settings surface, and the one-row
  monitor bar carrying the monitor widgets and the
  gear, in the re-derived order — and work from there:
  the gear opens the settings surface, its depth bar
  changes the depth, its switch wakes the motion the
  page loads without, the widgets open and stage their
  panels — while no header stands to carry any
  of them and the fit still holds (issue #1080:
  everything except the main panel inside the bottom
  UI controls, the Author's spec; re-derived by #1167,
  founded again by #1207, cured by #1219);
- the dock's own width at the Author's screen target
  (720x1600 device pixels, rendered at a device pixel
  ratio of 2 — a 360x800 CSS viewport, captures at
  device pixels and layout measured in CSS pixels):
  every control in the bar stands inside the viewport's
  width, in both states of the panel. The bar's five
  controls carry a min-content floor wider than the
  phone; the assertion stands as the re-founded
  build's requirement (issue #1196) — the interim page
  fails it by the recorded measurement, and the form
  that met it in this seat (the depth bar on its own
  row at phone width, the toggles sharing the row
  under it) stands denominated on the issue's face as
  the rebuild's input;
- the monitor panel stands collapsed on load at phone
  size (the re-derived §6.2, #1207 — on the ground of
  her finding #1165, "There shouldn't be any tiles"):
  the bar's widgets stand with the counts exact, the
  panel shut; the reader's tap on a widget opens the
  panel on that monitor, a tap on another swaps the
  selection, a tap on the selected expands it — the
  chart labelled, the scrub reading the count at the
  dragged moment — and Back unwinds the stages in
  order, collapsing the panel into the selected
  monitor's widget, which becomes the resting bar's
  identity; the fit holds in every state of the panel;
- the movement figures state the journal's own rates
  exactly, over the stated window: the last hour's
  counts where the hour moved, the last day's rates
  where it did not, and no figures at all over an empty
  journal (issue #1081);
- the current work stands in the scene and its flyouts
  (#1081's direction in §6.3's form): the open set as
  nodes — a lined worker's flyout carrying its own
  line, a line-less worker's the reference its record
  carries, each naming its desk and phase — and a
  finished worker nowhere, on no node and in no list;
- the door bands group a desk's workers by their standing
  door — composing with the phase bands (door first, phase
  distance within the door's band), a door-less worker
  ungrouped after the named doors, each desk's doors its
  own — under a label standing at the band's head, and the
  flyout names a grouped worker's door; under a deep fit
  the labels thin in the fit's order while the banding and
  every place stand (issue #1162);
- each desk's whole banded sequence arranges by the
  Author's stacking law (issue #1177, her rendering;
  the whole-sequence form is #1219's cure): the drawn
  rows for the sequence's count — 1 through 11, the
  taper at 10 and the taper doubled at its last row
  at 11 — every row centered on the desk's axis, the
  workers filling the drawn positions in reading order
  in the sequence's order, the composition (door, then
  phase) deciding that order; and the fit holds at the
  widest cluster;
- no livestream control stands on the page at all
  (#1449): the mode stands off in every viewing the page
  serves — no button, no parameter, no settings switch,
  no stored state (the key the switch's form read is
  inert, read by nothing; the query parameter enables
  nothing) — so a direction stands nowhere on the page,
  fresh or recorded, and directions are never collected
  into a list; the mode's own discipline (live only,
  never retro-shown, a direction recorded after the
  mode was set in a viewing traveling to its recipient
  in the scene in its own mark, its meta naming the
  Author as its source) stands in the traveller layer
  for the route she states, and the crowded-gather
  specimen judges it there (issue #1082, as re-founded
  by #1207 and de-controlled by #1449);
- the derived phase reads the worker's own movement: a
  silent worker with its own movements past its start
  stands implement, one that has only started stands
  gather, and one whose issue carries a standing PR
  stands prove — all derived, none stated, none
- the state life (GR #1260): the same fixture journal
  lived two ways — the page folding the events, and the
  host's fold serving the standing state — renders
  identically, view by view, and the two folds' own
  outputs agree field by field (the parity gate); the
  state life's first answer is one bare ask, the scene
  complete from it with no backfill and no feed request;
  the monitors default to the last ten minutes (41
  points) and the expansion reaches the standing day
  (97 points) in one on-demand answer; a patch moves
  the standing scene and nothing else is ever asked;
  Understand (issue #1178);
- a worker's tag is the bare #NNNN or stands empty: a
  labelled worker's tag is its number alone, and a
  worker whose record carries no reference shows the
  gap as a gap, never a title fragment in the tag's
  place; and one feeder entry standing on two of the
  queue's surfaces folds into one job — one tenant, no
  staged twin, the work's title standing once on the
  graph (issue #1179);
- an item with no number is labelled by its title in
  the work-in-hand list, and one with no title by its
  kind named plainly — no "#null" stands anywhere on
  the page (issue #1425);
- the worker count is the live desk-worker open set
  (GR #1365): a machinery job holder planted in the
  graph changes no worker count anywhere, and a desk
  worker silent past the stale age stands in the graph
  aged — dimmed, dashed, named stale — not in the count
  as running, in both lives;
- the triggers view stands in the Triggers panel
  (§6.6, #1173): every census trigger as a row — a
  firing standing with its time, a refusal standing as
  its row's state, a trigger with no firing reading as
  never fired — and the fit holds with the Triggers
  panel open, at the Author's target as denominated
  above; in the domain life the view states the served
  document's standing triggers table instead (GR
  #1860): the counter and the panel agree with the
  table at two staged extents, each row's state folded
  from its own marks, and the scene's trigger points
  are the table's rows;
- the widgets open different panels (GR #1351): the
  Agents widget opens the Agents panel on its face
  monitor, the Work widget opens the panel carrying
  the work in hand, the Board widget opens the panel
  carrying the restored board views, the Triggers
  widget opens the panel carrying the trigger rows —
  one panel standing at a time, each panel a different
  surface;
- the Board panel carries the restored board views
  (GR #1351, the Author's missing-75% term): Open
  issues standing as their own view, Recently closed
  carrying the last hour's terminal items, Waiting
  carrying the unheld waits and blocks and the fresh
  openings, Latest carrying the newest work movements
  in plain lines — each a monitor with its counter,
  the selected monitor's lines under the row;
- the Workers monitor groups the standing workers by
  kind (GR #1351, over #1453's marking): its class
  account states the active and read-only counts
  apart, and its expanded form groups the workers
  themselves — together with the read-only class
  tagged, apart in two headed groups, or one class
  without the other — and carries the seat account
  where the served record states a staffing section,
  standing absent where it states none.

The suite runs wherever a browser stands — this machine
included. Where none stands it skips, with the reason on
its face, never silently passing: board CI carries no
browser today, so on the board this file stands as the
stated form and the string suite (test_signaling_demo.py)
carries the fit's form; the assertion itself runs on the
seat's machine at every landing. That gap is stated
on #951 with the fit's other stated forms.
"""
from __future__ import annotations

import json
import time
import unittest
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


def supply_shaped_feed() -> dict:
    """The supply specimens (#1178, #1179): one desk, five
    standing workers, none stating a phase. w-moved has its
    own movements past its start (an activity event under
    its own name, carrying a tool ref — never its item's
    ref), so the derived read stands it implement; w-fresh
    has only started, and reads gather; w-proving's issue
    carries a standing PR whose title names it, and reads
    prove. w-labelled carries a brief label and a reference
    both — its tag is the number alone. w-noref's record
    carries no reference at all, only a label in prose —
    its tag stands empty, the gap shown as a gap."""
    now = int(time.time())
    events = [
        _worker("GameRight", "w-moved", "GameRight#1178",
                now - 3000),
        {"type": "worker activity", "occurred_at": now - 2000,
         "sub_contact": "GameRight", "worker": "w-moved",
         "refs": {"tool": "exec", "tool_status": "completed"},
         "summary": "Completed: the movement the derivation reads"},
        _worker("GameRight", "w-proving", "GameRight#1181",
                now - 2800),
        {"type": "pr opened", "occurred_at": now - 1500,
         "repo": "ViraXVespa/GameRight", "refs": {"pr": 1199},
         "summary": "ViraXVespa/GameRight#1199 PR opened: "
                    "Land the cure (#1181)"},
        _worker("GameRight", "w-fresh", "GameRight#1179",
                now - 900),
    ]
    labelled = _worker("GameRight", "w-labelled",
                       "GameRight#1180", now - 2400)
    labelled["label"] = "Build the thing with the long label"
    events.append(labelled)
    noref = {"type": "worker started", "occurred_at": now - 2100,
             "sub_contact": "GameRight", "worker": "w-noref",
             "refs": {"issue_ref": ""},
             "label": "Fix WhatDwellsBelow #375"}
    events.append(noref)
    events.sort(key=lambda e: e["occurred_at"])
    return {"events": events, "served_at": now, "viewers": 1}


def feeder_pair_feed() -> dict:
    """The feeder-pair specimen (#1179): one piece of GPU
    work standing in the journal on two surfaces — the
    feeder's own movement keys it by its entry id under the
    submitting seat's name, and the queue poller's catch-up
    keys the same work by the running job's id under the
    feeder's name, both movements carrying the same
    feeder_entry. One work: one job, one tenant, one
    standing entry in the current-work list."""
    now = int(time.time())
    title = "DD #2340 corpus v2 re-standing: the machine pass"
    base = {"issue": "DepthDriver#2340", "job_title": title,
            "job_class": "productive",
            "feeder_entry": "entry-2340-r6"}
    events = [
        {"type": "gpu.job_queued", "occurred_at": now - 1200,
         "sub_contact": "DepthDriver HQ", "worker": "hq-seat",
         "refs": {**base, "job_id": "entry-2340-r6",
                  "queue_surface": "feeder"}},
        {"type": "gpu.job_queued", "occurred_at": now - 1100,
         "sub_contact": "DepthDriver HQ", "worker": "gpu-feeder",
         "refs": {**base, "job_id": "job-2340-r6",
                  "catch_up": True, "queue_surface": "running"}},
        {"type": "gpu.job_started", "occurred_at": now - 1000,
         "sub_contact": "DepthDriver HQ", "worker": "gpu-feeder",
         "refs": {**base, "job_id": "job-2340-r6"}},
    ]
    return {"events": events, "served_at": now, "viewers": 1}


def numberless_job_feed() -> dict:
    """The numberless specimen (#1425): one desk, three
    workers. w-probe holds a queue job whose record carries
    no issue — the sshd probe's shape: the job's own title
    stands in the record, and its label in the work-in-hand
    list is that title. w-untitled holds a job with no
    title either: its label names its kind plainly.
    w-numbered holds an ordinary issue, its label the repo
    and number as ever. No "#null" stands anywhere."""
    now = int(time.time())
    events = [
        {"type": "worker started", "occurred_at": now - 900,
         "sub_contact": "GameRight", "worker": "w-probe",
         "refs": {"job_id": "job-probe-1",
                  "job_title": "sshd log probe for GR #1315"},
         "summary": "Worker started"},
        {"type": "worker started", "occurred_at": now - 800,
         "sub_contact": "GameRight", "worker": "w-untitled",
         "refs": {"job_id": "job-untitled-1"},
         "summary": "Worker started"},
        _worker("GameRight", "w-numbered", "GameRight#1425",
                now - 700),
    ]
    events.sort(key=lambda e: e["occurred_at"])
    return {"events": events, "served_at": now, "viewers": 1}


def stale_shaped_feed() -> dict:
    """The stale specimen (GR #1365): one desk with a live
    worker and a worker whose started stands three hours
    behind the feed's head with no movement since — past
    the stale age, twice over — and, on a second desk, a
    machinery identity whose standing comes only from a
    queue job still running. Three standings stand open;
    the monitors' worker count is the live desk worker
    alone: the job holder is machinery, not a seat, and
    the stale worker stands in the graph aged, not in the
    count as running."""
    now = int(time.time())

    def ev(seq, type_, at, **fields):
        base = {
            "event_id": f"stale-{seq}",
            "type": type_,
            "occurred_at": at,
            "observed_at": at,
            "provenance": "reported",
            "source_key": f"stale:{seq}",
            "source_hash": "",
            "ingress": "script-reader",
            "sub_contact": None,
            "worker": None,
            "refs": {},
            "summary": type_,
            "repo": None,
            "seq": seq,
        }
        base.update(fields)
        return base

    events = [
        ev(1, "worker started", now - 3 * 3600, worker="w-stale",
           sub_contact="GameRight",
           refs={"issue_ref": "GameRight#1255"},
           summary="worker started"),
        ev(2, "gpu.job_started", now - 1500, worker="gpu-feeder",
           sub_contact="DepthDriver HQ",
           refs={"job_id": "job-1365",
                 "job_title": "a long render",
                 "issue": "DepthDriver#2340"},
           summary="gpu.job_started"),
        ev(3, "worker started", now - 300, worker="w-live",
           sub_contact="GameRight",
           refs={"issue_ref": "GameRight#1365"},
           summary="worker started"),
    ]
    return {"events": events, "served_at": now, "viewers": 1}


def readonly_shaped_feed() -> dict:
    """The read-only specimen (GR #1455): one desk with
    two workers standing side by side — an audit worker
    whose started carries the read-only standing on its
    refs (the marking GR #1453 put there), and a build
    worker whose started carries no marking. The first
    draws hollow, the second filled: the page
    distinguishes only what the data marks, and an
    unmarked worker draws as a write worker."""
    now = int(time.time())

    def ev(seq, type_, at, **fields):
        base = {
            "event_id": f"ro-{seq}",
            "type": type_,
            "occurred_at": at,
            "observed_at": at,
            "provenance": "reported",
            "source_key": f"ro:{seq}",
            "source_hash": "",
            "ingress": "script-reader",
            "sub_contact": None,
            "worker": None,
            "refs": {},
            "summary": type_,
            "repo": None,
            "seq": seq,
        }
        base.update(fields)
        return base

    events = [
        ev(1, "worker started", now - 600, worker="w-audit",
           sub_contact="GameRight",
           refs={"issue_ref": "GameRight#1455",
                 "readonly": True},
           summary="worker started"),
        ev(2, "worker started", now - 500, worker="w-build",
           sub_contact="GameRight",
           refs={"issue_ref": "GameRight#1456"},
           summary="worker started"),
    ]
    return {"events": events, "served_at": now, "viewers": 1}



def gap_shaped_feed() -> dict:
    """The gapped-reconstruction specimen (GR #1478): three
    desk workers stand open over two desks — two on
    GameRight, one on DepthDriver — and the state counts
    all three over both desks. The record the page holds
    in the test (the holder's gap) carries two of the
    three in its counts but not in its subjects: the
    reconstruction class the Author's "down to two
    workers" read stood in (2026-12-19 — the page said 2
    over a state counting 13), where the page's held
    subjects understated the state its counts carried."""
    now = int(time.time())

    def ev(seq, type_, at, **fields):
        base = {
            "event_id": f"gap-{seq}",
            "type": type_,
            "occurred_at": at,
            "observed_at": at,
            "provenance": "reported",
            "source_key": f"gap:{seq}",
            "source_hash": "",
            "ingress": "script-reader",
            "sub_contact": None,
            "worker": None,
            "refs": {},
            "summary": type_,
            "repo": None,
            "seq": seq,
        }
        base.update(fields)
        return base

    events = [
        ev(1, "worker started", now - 900, worker="w-one",
           sub_contact="GameRight",
           refs={"issue_ref": "GameRight#1478"},
           summary="worker started"),
        ev(2, "worker started", now - 800, worker="w-two",
           sub_contact="GameRight",
           refs={"issue_ref": "GameRight#1478"},
           summary="worker started"),
        ev(3, "worker started", now - 700, worker="w-three",
           sub_contact="DepthDriver",
           refs={"issue_ref": "DepthDriver#1478"},
           summary="worker started"),
    ]
    return {"events": events, "served_at": now, "viewers": 1}


def lane_gap_feed() -> dict:
    """The lane's no-issue case (#1241): a tenant whose
    queue record states no issue, and a staged job whose
    record states one. The tenant's tag stands empty — the
    gap shown as a gap — and the flyout states the case in
    words; the staged point carries its number like the
    rest of the graph."""
    now = int(time.time())
    events = [
        {"type": "gpu.job_started", "occurred_at": now - 900,
         "refs": {"job_id": "job-unlinked",
                  "job_title": "An unlinked GPU piece",
                  "job_class": "productive"}},
        {"type": "gpu.job_queued", "occurred_at": now - 800,
         "refs": {"job_id": "job-linked",
                  "job_title": "A linked GPU piece",
                  "job_class": "productive",
                  "issue": "DepthDriver#2355"}},
    ]
    return {"events": events, "served_at": now, "viewers": 1}


def prefixing_feed() -> dict:
    """The card's remainder specimen (#1271): one worker
    whose label is the opening of its line, and one whose
    label and line differ. The first card shows the opening
    once and the remainder after it; the second shows both
    whole."""
    now = int(time.time())
    prefix = _worker(
        "GameRight", "w-prefix", "GameRight#1271", now - 600,
        line="DD #2340 smoke corpus v2 BAR RUN: 15 specimens")
    prefix["label"] = "DD #2340 smoke corpus v2 BAR RUN"
    distinct = _worker(
        "GameRight", "w-differ", "GameRight#1270", now - 500,
        line="The line says something else")
    distinct["label"] = "A different label"
    return {"events": [prefix, distinct],
            "served_at": now, "viewers": 1}


def restating_feed() -> dict:
    """The card's one-saying specimen (#1242): one worker
    whose current activity restates its viewer line word
    for word, and one whose activity says something the
    line does not. The first card shows the text once; the
    second keeps its "Now:" line."""
    now = int(time.time())
    events = [
        _worker("GameRight", "w-echo", "GameRight#1242", now - 600,
                line="Tuning the bar run"),
        {"type": "worker activity", "occurred_at": now - 300,
         "sub_contact": "GameRight", "worker": "w-echo",
         "summary": "Tuning the bar run"},
        _worker("GameRight", "w-distinct", "GameRight#1241",
                now - 600, line="Tuning the bar run"),
        {"type": "worker activity", "occurred_at": now - 300,
         "sub_contact": "GameRight", "worker": "w-distinct",
         "summary": "Edited the cure in"},
    ]
    return {"events": events, "served_at": now, "viewers": 1}


def directed_feed() -> dict:
    """One standing worker, and one direction already in
    the journal (#1082): the Author directed the GameRight
    desk at this very work two minutes ago — recorded
    before any viewing, while the mode stands off, so it
    stands nowhere on the page, and no viewing the page
    serves stands under the mode to retro-show it
    (#1449)."""
    now = int(time.time())
    events = [
        _worker("GameRight", "w-standing", "GameRight#1082",
                now - 900, line="Building the livestream mode"),
        {"type": "principal.directed", "event_id": "dir-old",
         "occurred_at": now - 120, "sub_contact": "GameRight",
         "refs": {"issue_ref": "GameRight#1082"},
         "line": "Take the rename chain next, ahead of the sweep",
         "line_source": "authored",
         "summary": "The Author directed GameRight at GameRight#1082"},
    ]
    events.sort(key=lambda e: e["occurred_at"])
    return {"events": events, "served_at": now, "viewers": 1}


def live_shaped_feed(tall: int = 14) -> dict:
    """A live-shaped set: several desks, one tall column, the
    GPU branch standing, authored movement lines."""
    now = int(time.time())
    events: list[dict] = []
    words = ["alpha", "bravo", "charlie", "delta", "echo", "foxtrot",
             "golf", "hotel", "india", "juliet", "kilo", "lima",
             "mike", "november", "oscar", "papa", "quebec", "romeo",
             "sierra", "tango", "uniform", "victor", "whiskey", "xray"]
    for i in range(tall):
        events.append(_worker(
            "DepthDriver HQ", f"dd-w{i + 1}", f"DepthDriver#{2401 + i}",
            now - 3000 + i * 60,
            line=f"DepthDriver {words[i % len(words)]} work is moving"
            if i % 4 == 0 else None))
    for i in range(5):
        events.append(_worker(
            "GameRight", f"gr-w{i + 1}", f"GameRight#{1001 + i}",
            now - 2000 + i * 60,
            line="GameRight harness work is moving" if i == 0 else None))
    events.append({
        "type": "pr.opened", "occurred_at": now - 900,
        "repo": "ViraXVespa/WhatDwellsBelow", "refs": {"pr": 382},
        "summary": "ViraXVespa/WhatDwellsBelow#382 PR opened: "
                   "The hub's standing work"})
    events.append({
        "type": "gpu.job_started", "occurred_at": now - 1500,
        "refs": {"job_id": "job-tenant",
                 "job_title": "DepthDriver mesh pass for the contest store",
                 "job_class": "productive", "issue": "DepthDriver#2340"}})
    for i in range(3):
        events.append({
            "type": "gpu.job_queued", "occurred_at": now - 1400 + i * 60,
            "refs": {"job_id": f"job-staged-{i + 1}",
                     "job_title": f"Staged GPU piece {i + 1}",
                     "job_class": "productive",
                     "issue": f"DepthDriver#{2350 + i}"}})
    events.sort(key=lambda e: e["occurred_at"])
    return {"events": events, "served_at": now, "viewers": 3}


def wide_shaped_feed() -> dict:
    """A wide, short set: many desks, one worker each — the
    fit is width-bound in portrait and height-bound turned,
    so a viewport change moves the scale by construction."""
    now = int(time.time())
    desks = [("DepthDriver HQ", "DepthDriver#2401"),
             ("GameRight", "GameRight#1001"),
             ("WDB hub", "WhatDwellsBelow#501"),
             ("Marketing", "GameRight#1002"),
             ("The Critic", "GameRight#1003"),
             ("Grok", "GameRight#1004"),
             ("Man on the Street", "GameRight#1005")]
    events = [
        _worker(name, f"w-{i}", ref, now - 1000 + i * 60,
                line=f"{name} work is moving" if i < 2 else None)
        for i, (name, ref) in enumerate(desks)
    ]
    events.append({
        "type": "gpu.job_started", "occurred_at": now - 500,
        "refs": {"job_id": "job-tenant", "job_title": "A GPU piece",
                 "job_class": "productive", "issue": "DepthDriver#2340"}})
    events.sort(key=lambda e: e["occurred_at"])
    return {"events": events, "served_at": now, "viewers": 1}


def convening_feed(convened: bool) -> dict:
    """The convening specimen (GR #1350): four desks, each
    with a worker of its own on its own work — and, while
    the convening stands, a second worker holding one
    shared proceeding (Theoviralogy#8) open alongside the
    other desks' workers on the same proceeding. In the
    dissolved form the convening workers' lifecycles on
    the proceeding stand finished; the desks' own work
    stands untouched in both."""
    now = int(time.time())
    desks = [("DepthDriver", "DepthDriver#2401"),
             ("GameRight", "GameRight#1001"),
             ("WhatDwellsBelow", "WhatDwellsBelow#501"),
             ("Marketing", "GameRight#1002")]
    events: list[dict] = []
    for i, (name, ref) in enumerate(desks):
        events.append(_worker(
            name, f"w-own-{i}", ref, now - 2000 + i * 60,
            line=f"{name} work is moving" if i == 0 else None))
        events.append(_worker(
            name, f"w-conv-{i}", "Theoviralogy#8",
            now - 1500 + i * 60))
        if not convened:
            events.append({
                "type": "worker finished",
                "occurred_at": now - 300 + i * 10,
                "sub_contact": name, "worker": f"w-conv-{i}",
                "refs": {"issue_ref": "Theoviralogy#8"}})
    events.sort(key=lambda e: e["occurred_at"])
    return {"events": events, "served_at": now, "viewers": 1}


def convening_never_feed() -> dict:
    """The convening specimen's control (GR #1350): the
    same four desks with the same work of their own, and
    the convening workers never present at all — the
    standing set the dissolved scene must read back to,
    place for place."""
    now = int(time.time())
    desks = [("DepthDriver", "DepthDriver#2401"),
             ("GameRight", "GameRight#1001"),
             ("WhatDwellsBelow", "WhatDwellsBelow#501"),
             ("Marketing", "GameRight#1002")]
    events = [
        _worker(name, f"w-own-{i}", ref, now - 2000 + i * 60,
                line=f"{name} work is moving" if i == 0 else None)
        for i, (name, ref) in enumerate(desks)
    ]
    events.sort(key=lambda e: e["occurred_at"])
    return {"events": events, "served_at": now, "viewers": 1}


def working_shaped_feed() -> dict:
    """The current-work panel's specimen (#1081): two open
    workers — one carrying its own authored line and a
    stated phase, one with neither, standing by the
    reference its record carries — and one finished worker,
    who stands nowhere on the page."""
    now = int(time.time())
    events = [
        _worker("GameRight", "w-lined", "GameRight#1081",
                now - 1200, line="Building the current-work view",
                phase="prove"),
        _worker("DepthDriver HQ", "w-plain", "DepthDriver#2401",
                now - 900),
        _worker("GameRight", "w-done", "GameRight#1079",
                now - 600),
        {"type": "worker finished", "occurred_at": now - 300,
         "sub_contact": "GameRight", "worker": "w-done",
         "refs": {"issue_ref": "GameRight#1079"}},
    ]
    events.sort(key=lambda e: e["occurred_at"])
    return {"events": events, "served_at": now, "viewers": 1}


def figures_hour_feed() -> dict:
    """Hand-counted movement inside the last hour: 2 issues
    opened, 1 PR opened, 1 PR merged, 3 workers started,
    1 worker finished — the feed whose movement would have
    filled both tile rows, standing as the no-tiles
    specimen's input after the batch (#1165)."""
    now = int(time.time())
    events: list[dict] = []
    for i in range(2):
        events.append({
            "type": "issue.opened", "occurred_at": now - 1500 + i * 60,
            "repo": "ViraXVespa/GameRight",
            "refs": {"issue": 2101 + i},
            "summary": f"ViraXVespa/GameRight#{2101 + i} Issue opened: "
                       "A specimen piece of work"})
    events.append({
        "type": "pr.opened", "occurred_at": now - 1200,
        "repo": "ViraXVespa/GameRight", "refs": {"pr": 1201},
        "summary": "ViraXVespa/GameRight#1201 PR opened: "
                   "A specimen change"})
    events.append({
        "type": "pr.merged", "occurred_at": now - 1100,
        "repo": "ViraXVespa/GameRight", "refs": {"pr": 1200},
        "summary": "ViraXVespa/GameRight#1200 PR merged: "
                   "A specimen landing"})
    for i in range(3):
        events.append(_worker("GameRight", f"w-fig{i + 1}",
                              f"GameRight#{2201 + i}",
                              now - 900 + i * 60))
    events.append({
        "type": "worker finished", "occurred_at": now - 300,
        "sub_contact": "GameRight", "worker": "w-fig3",
        "refs": {"issue_ref": "GameRight#2203"}})
    events.sort(key=lambda e: e["occurred_at"])
    return {"events": events, "served_at": now, "viewers": 1}


def figures_day_feed() -> dict:
    """Hand-counted movement in the last day and none in
    the last hour (#1081): the row falls back to the day
    together — 12 issues opened (0.5 an hour), 24 PRs
    opened (1 an hour), 48 PRs merged (2 an hour), 12
    workers started (0.5 an hour), none finished (0)."""
    now = int(time.time())
    at = now - 3 * 3600
    events: list[dict] = []
    for i in range(12):
        events.append({
            "type": "issue.opened", "occurred_at": at + i * 30,
            "repo": "ViraXVespa/GameRight",
            "refs": {"issue": 3101 + i},
            "summary": f"ViraXVespa/GameRight#{3101 + i} Issue opened: "
                       "A specimen piece of work"})
    for i in range(24):
        events.append({
            "type": "pr.opened", "occurred_at": at + i * 30,
            "repo": "ViraXVespa/GameRight", "refs": {"pr": 3201 + i},
            "summary": f"ViraXVespa/GameRight#{3201 + i} PR opened: "
                       "A specimen change"})
    for i in range(48):
        events.append({
            "type": "pr.merged", "occurred_at": at + i * 30,
            "repo": "ViraXVespa/GameRight", "refs": {"pr": 3301 + i},
            "summary": f"ViraXVespa/GameRight#{3301 + i} PR merged: "
                       "A specimen landing"})
    for i in range(12):
        events.append(_worker("GameRight", f"w-day{i + 1}",
                              f"GameRight#{3401 + i}", at + i * 30))
    events.sort(key=lambda e: e["occurred_at"])
    return {"events": events, "served_at": now, "viewers": 1}


def board_shaped_feed() -> dict:
    """The Board panel's specimen (GR #1351): four items
    standing in the journal's window — an open issue a
    worker holds, an open issue nobody holds, an issue
    closed inside the hour, and a PR merged inside the
    hour, the merge the newest movement of the four."""
    now = int(time.time())
    repo = "ViraXVespa/GameRight"
    events: list[dict] = [
        {"type": "issue.opened", "occurred_at": now - 3000,
         "repo": repo, "refs": {"issue": 2403},
         "summary": "Issue #2403 opened — "
                    "The closed specimen"},
        {"type": "pr.opened", "occurred_at": now - 2000,
         "repo": repo, "refs": {"pr": 2404},
         "summary": "PR #2404 opened — "
                    "The merged specimen"},
        {"type": "issue.opened", "occurred_at": now - 1500,
         "repo": repo, "refs": {"issue": 2401},
         "summary": "Issue #2401 opened — "
                    "The held specimen"},
        _worker("GameRight", "w-board", "GameRight#2401",
                now - 1400),
        {"type": "issue.opened", "occurred_at": now - 1300,
         "repo": repo, "refs": {"issue": 2402},
         "summary": "Issue #2402 opened — "
                    "The waiting specimen"},
        {"type": "issue.closed", "occurred_at": now - 1200,
         "repo": repo, "refs": {"issue": 2403},
         "summary": "Issue #2403 closed — "
                    "The closed specimen"},
        {"type": "pr.merged", "occurred_at": now - 600,
         "repo": repo, "refs": {"pr": 2404},
         "summary": "PR #2404 merged — "
                    "The merged specimen"},
    ]
    events.sort(key=lambda e: e["occurred_at"])
    return {"events": events, "served_at": now, "viewers": 1}


def ghost_feed() -> dict:
    """The ghost specimen (GR #1697), live-shaped from the
    journal's own rows: the canary diag-page-1040, started
    on GameRight#1656 and finished against GameRight#1690 —
    a mis-keyed finish, flagged worker.orphan_finish in the
    act — beside the DepthDriver #1884 form (a finish, its
    duplicate, and the orphan flag standing as the item's
    latest work event), and one worker genuinely standing.
    The projection closes the canary whole (its rows key
    by desk and name), so the serve counts one worker; the
    page's fold must read the same one, list the same one,
    and stand neither ghost item on the board."""
    now = int(time.time())
    events: list[dict] = [
        {"type": "issue.opened", "occurred_at": now - 3000,
         "repo": "ViraXVespa/DepthDriver", "refs": {"issue": 1884},
         "summary": "Issue #1884 opened — "
                    "The orphan specimen"},
        _worker("DepthDriver", "w-orphan", "DepthDriver#1884",
                now - 2900),
        {"type": "worker.finished", "occurred_at": now - 1200,
         "sub_contact": "DepthDriver", "worker": "w-orphan",
         "refs": {"issue_ref": "DepthDriver#1884"},
         "summary": "worker finished"},
        {"type": "worker.finished", "occurred_at": now - 1190,
         "sub_contact": "DepthDriver", "worker": "w-orphan",
         "refs": {"issue_ref": "DepthDriver#1884"},
         "summary": "worker finished"},
        {"type": "worker.orphan_finish",
         "occurred_at": now - 1180,
         "sub_contact": "DepthDriver", "worker": "w-orphan",
         "refs": {"issue_ref": "DepthDriver#1884",
                  "form": "duplicate"},
         "summary": "worker orphan finish"},
        _worker("GameRight", "w-canary", "GameRight#1656",
                now - 2400),
        {"type": "worker.finished", "occurred_at": now - 600,
         "sub_contact": "GameRight", "worker": "w-canary",
         "refs": {"issue_ref": "GameRight#1690"},
         "summary": "worker finished"},
        {"type": "worker.orphan_finish", "occurred_at": now - 540,
         "sub_contact": "GameRight", "worker": "w-canary",
         "refs": {"issue_ref": "GameRight#1690",
                  "form": "mis-keyed"},
         "summary": "worker orphan finish"},
        _worker("GameRight", "w-standing", "GameRight#1701",
                now - 300),
    ]
    events.sort(key=lambda e: e["occurred_at"])
    return {"events": events, "served_at": now, "viewers": 1}


def grouped_workers_feed() -> dict:
    """The Workers grouping specimen (GR #1351, over
    #1453's marking): two workers standing open on one
    desk — one dispatched read-only, its started carrying
    the marking in its refs, and one unmarked, standing
    active by the record's own rule."""
    now = int(time.time())
    events = [
        _worker("GameRight", "w-active", "GameRight#2301",
                now - 900),
        _worker("GameRight", "w-reader", "GameRight#2302",
                now - 600, readonly=True),
    ]
    events.sort(key=lambda e: e["occurred_at"])
    return {"events": events, "served_at": now, "viewers": 1}


def _seq_event(seq, type_, at, **fields):
    ev = {
        "event_id": f"seq-{seq}",
        "type": type_,
        "occurred_at": at,
        "observed_at": at,
        "provenance": "reported",
        "source_key": f"seq:{seq}",
        "ingress": "script-reader",
        "sub_contact": None,
        "worker": None,
        "refs": {},
        "summary": type_,
        "repo": None,
        "seq": seq,
    }
    ev.update(fields)
    return ev


def staged_feed(small=False):
    """The sequence contract's window (#1223): events carry
    their journal seq, and the envelope's head stands as
    `latest`. The large form holds 2,600 events — a first
    slice of 1,500 cannot contain the worker whose start
    stands at seq 5, so its standing on the scene proves
    the backfill walked; the small form holds one worker's
    start in six events, for the delta specimen."""
    now = int(time.time())
    if small:
        events = [
            _seq_event(i, "issue opened", now - 600 + i,
                       repo="ViraXVespa/GameRight",
                       refs={"issue": 1222},
                       summary=f"ViraXVespa/GameRight#1222 filler {i}")
            for i in range(1, 6)
        ]
        events.append(_seq_event(
            6, "worker started", now - 300, worker="w-first",
            sub_contact="GameRight", summary="worker started",
            refs={"issue_ref": "GameRight#1223"}))
        return {"envelope": "signaling-journal/1",
                "served_at": now, "viewers": 1, "events": events}
    events = []
    for i in range(1, 2601):
        if i == 5:
            events.append(_seq_event(
                i, "worker started", now - 1100, worker="w-old",
                sub_contact="GameRight", summary="worker started",
                refs={"issue_ref": "GameRight#1223"}))
        elif i == 2595:
            events.append(_seq_event(
                i, "worker started", now - 120, worker="w-new",
                sub_contact="GameRight", summary="worker started",
                refs={"issue_ref": "GameRight#1222"}))
        else:
            events.append(_seq_event(
                i, "issue opened", now - 1200 + i // 3,
                repo="ViraXVespa/GameRight",
                refs={"issue": 4000 + i},
                summary=f"ViraXVespa/GameRight#{4000 + i} filler"))
    return {"envelope": "signaling-journal/1",
            "served_at": now, "viewers": 1, "events": events}


def derivations_feed():
    """The #1222 derivations, one worker per defect: the
    scaffolding label, the turn-state act, the movement
    lines' subjects, the duplicate started, the split
    lifecycle forms, and the 16:02 witness pair."""
    now = int(time.time())

    def ev(type_, at, **fields):
        base = {
            "type": type_,
            "occurred_at": at,
            "observed_at": at,
            "provenance": "reported",
            "source_key": f"deriv:{type_}:{at}:{fields.get('worker', '')}",
            "ingress": "script-reader",
            "sub_contact": None,
            "worker": None,
            "refs": {},
            "summary": type_,
            "repo": None,
        }
        base.update(fields)
        return base

    events = [
        ev("issue opened", now - 4000,
           repo="ViraXVespa/GameRight", refs={"issue": 1233},
           summary="ViraXVespa/GameRight#1233 Issue opened: "
                   "The triggers are not represented in the main area"),
        # The scaffolding label (#1222): the brief's slot line
        # stands as the worker's recorded label; the work's
        # title stands in the item above.
        ev("worker started", now - 3900, worker="w-scaffold",
           sub_contact="GameRight",
           refs={"issue_ref": "GameRight#1233"},
           summary="worker started",
           label="TASK (under 120 chars)",
           line="Building the triggers' place in the main area"),
        # The turn-state (#1222): the newest activity is the
        # runtime's name for a turn that did nothing; the
        # worker's last real act stands under it.
        ev("worker started", now - 3000, worker="w-quietend",
           sub_contact="GameRight",
           refs={"issue_ref": "GameRight#1241"},
           summary="worker started"),
        ev("worker activity", now - 2000, worker="w-quietend",
           sub_contact="GameRight",
           summary="Completed: the real act"),
        ev("worker activity", now - 1000, worker="w-quietend",
           sub_contact="GameRight", summary="nothing_to_do"),
        # The movement lines (#1222): the worker's own newest
        # event is a minute old; its item's newest event —
        # another worker's finish — is two minutes old.
        ev("worker started", now - 3000, worker="w-mover",
           sub_contact="GameRight",
           refs={"issue_ref": "GameRight#1242"},
           summary="worker started"),
        ev("worker activity", now - 60, worker="w-mover",
           sub_contact="GameRight", summary="Edited the cure in"),
        ev("worker started", now - 2500, worker="w-other",
           sub_contact="GameRight",
           refs={"issue_ref": "GameRight#1242"},
           summary="worker started"),
        ev("worker finished", now - 120, worker="w-other",
           sub_contact="GameRight",
           refs={"issue_ref": "GameRight#1242",
                 "terminal_status": "completed"},
           summary="worker finished"),
        # The duplicate started (#1222): the reader's form and
        # the desk's form of one start, an hour and a minute
        # apart in the telling — the clock runs from the
        # first, the second stands as the segment.
        ev("worker started", now - 3600, worker="w-dupe",
           sub_contact="GameRight",
           refs={"issue_ref": "GameRight#1243", "parent": "p-dupe"},
           summary="worker started"),
        ev("worker started", now - 3540, worker="w-dupe",
           sub_contact="GameRight",
           refs={"issue_ref": "GameRight#1243", "parent": ""},
           summary="worker started"),
        # The split forms (#1222): a started carrying no item
        # ref, a finished carrying one — one lifecycle.
        ev("worker started", now - 3000, worker="w-split",
           sub_contact="GameRight", refs={"issue_ref": ""},
           summary="worker started"),
        ev("worker finished", now - 2000, worker="w-split",
           sub_contact="GameRight",
           refs={"issue_ref": "GameRight#1244",
                 "terminal_status": "completed"},
           summary="worker finished"),
        # The 16:02 witness pair: both started forms, then
        # the finish — the worker stands nowhere.
        ev("worker started", now - 2900, worker="w-pair",
           sub_contact="GameRight",
           refs={"issue_ref": "GameRight#1233", "parent": "p-pair"},
           summary="worker started"),
        ev("worker started", now - 2800, worker="w-pair",
           sub_contact="GameRight",
           refs={"issue_ref": "GameRight#1233", "parent": ""},
           summary="worker started"),
        ev("worker finished", now - 600, worker="w-pair",
           sub_contact="GameRight",
           refs={"issue_ref": "GameRight#1233", "parent": "p-pair",
                 "terminal_status": "completed"},
           summary="worker finished"),
    ]
    return {"envelope": "signaling-journal/1",
            "served_at": now, "viewers": 1, "events": events}


def parity_feed():
    """The parity corpus (GR #1260): the fixture journal the
    state fold and the event fold must agree on, view by
    view — the split lifecycle forms and the duplicate
    started (#1222), the GPU alias learned late (#1179),
    trigger payload evidence (firing events, a webhook
    delivery, the reported stream), a stated phase and door,
    a derived prove standing on a PR's title, desk-level
    work no worker holds, a screen text past its freshness,
    and a worker whose standing start is older than any
    recent slice. Every event stands in occurred order, the
    order both folds read."""
    now = int(time.time())

    def ev(seq, type_, ago, **fields):
        base = {
            "event_id": f"parity-{seq}",
            "type": type_,
            "occurred_at": now - ago,
            "observed_at": now - ago,
            "provenance": "reported",
            "source_key": f"parity:{seq}",
            "source_hash": "",
            "ingress": "script-reader",
            "sub_contact": None,
            "worker": None,
            "refs": {},
            "summary": type_,
            "repo": None,
            "seq": seq,
        }
        base.update(fields)
        return base

    events = [
        ev(1, "worker started", 20000, worker="w-old",
           sub_contact="GameRight",
           refs={"issue_ref": "GameRight#1255"},
           summary="worker started"),
        ev(2, "gpu.tenant_idle", 9000, provenance="observed",
           ingress="queue-poller", summary="GPU tenant idle"),
        ev(3, "issue opened", 5400, repo="ViraXVespa/GameRight",
           refs={"issue": 1260},
           summary="ViraXVespa/GameRight#1260 Issue opened: "
                   "Serve the signal page its standing state"),
        ev(4, "worker started", 5300, worker="w-alpha",
           sub_contact="GameRight",
           refs={"issue_ref": "GameRight#1260"},
           summary="worker started", label="State feed build",
           line="Building the state-shaped feed",
           line_source="authored", phase="implement",
           door="state batch"),
        ev(5, "worker activity", 5200, worker="w-alpha",
           sub_contact="GameRight", summary="Editing the state fold"),
        ev(6, "worker started", 5150, worker="w-beta",
           sub_contact="GameRight",
           refs={"issue_ref": "GameRight#1261"},
           summary="worker started"),
        ev(7, "pr opened", 5100, repo="ViraXVespa/GameRight",
           refs={"pr": 78},
           summary="ViraXVespa/GameRight#78 PR opened: "
                   "Serve the state record (#1261)"),
        ev(8, "gpu.job_started", 5000, provenance="observed",
           ingress="queue-poller",
           refs={"job_id": "job-7", "job_title": "Mesh bake",
                 "job_class": "productive",
                 "issue": "DepthDriver#2340"},
           summary="GPU job started"),
        ev(9, "gpu.job_queued", 4900, provenance="observed",
           ingress="feeder",
           refs={"job_id": "job-7", "feeder_entry": "entry-3",
                 "job_title": "Mesh bake"},
           summary="GPU job queued"),
        ev(10, "gpu.job_queued", 4800, provenance="observed",
           ingress="feeder",
           refs={"job_id": "job-8", "feeder_entry": "entry-8",
                 "job_title": "Smoke pass"},
           summary="GPU job queued"),
        ev(11, "trigger fired", 4700, ingress="warden",
           refs={"trigger": "warden", "outcome": "quiet",
                 "detail": ""},
           summary="Warden fired and found nothing to do"),
        ev(12, "trigger fired", 4600, ingress="github-webhook",
           repo="ViraXVespa/GameRight",
           refs={"trigger": "webhook", "outcome": "refused",
                 "detail": "a delivery's signature did not verify"},
           summary="GitHub webhook: a delivery was refused"),
        ev(13, "issue opened", 4500, ingress="github-webhook",
           repo="ViraXVespa/DepthDriver", refs={"issue": 999},
           summary="ViraXVespa/DepthDriver#999 Issue opened: "
                   "A desk-level piece of work"),
        ev(14, "worker started", 4400, worker="w-split",
           sub_contact="GameRight", refs={},
           summary="worker started"),
        ev(15, "worker finished", 4300, worker="w-split",
           sub_contact="GameRight",
           refs={"issue_ref": "GameRight#1262"},
           summary="worker finished"),
        ev(16, "worker started", 4200, worker="w-dupe",
           sub_contact="GameRight",
           refs={"issue_ref": "GameRight#1263"},
           summary="worker started"),
        ev(17, "worker started", 4140, worker="w-dupe",
           sub_contact="GameRight",
           refs={"issue_ref": "GameRight#1263"},
           summary="worker started"),
        ev(18, "worker started", 4000, worker="w-pair",
           sub_contact="GameRight",
           refs={"issue_ref": "GameRight#1260", "parent": "p-pair"},
           summary="worker started"),
        ev(19, "worker started", 3950, worker="w-pair",
           sub_contact="GameRight",
           refs={"issue_ref": "GameRight#1260", "parent": ""},
           summary="worker started"),
        ev(20, "worker finished", 3900, worker="w-pair",
           sub_contact="GameRight",
           refs={"issue_ref": "GameRight#1260"},
           summary="worker finished"),
        ev(21, "worker screen", 3800, worker="w-alpha",
           provenance="observed", ingress="activity-poller",
           sub_contact="GameRight",
           refs={"screen_status": "Running"},
           summary="Editing statefold.py"),
        ev(22, "pr merged", 240, repo="ViraXVespa/GameRight",
           refs={"pr": 79},
           summary="ViraXVespa/GameRight#79 PR merged: "
                   "A landed piece"),
    ]
    return {"events": events, "served_at": now, "viewers": 1}


def parity_day_feed():
    """The parity corpus' day form: every counted movement
    stands in the last day and none in the last hour, so the
    figures read their fallback window — and the state
    record's counts must read it identically."""
    now = int(time.time())

    def ev(seq, type_, ago, **fields):
        base = {
            "event_id": f"parity-day-{seq}",
            "type": type_,
            "occurred_at": now - ago,
            "observed_at": now - ago,
            "provenance": "reported",
            "source_key": f"parity-day:{seq}",
            "source_hash": "",
            "ingress": "script-reader",
            "sub_contact": None,
            "worker": None,
            "refs": {},
            "summary": type_,
            "repo": None,
            "seq": seq,
        }
        base.update(fields)
        return base

    events = [
        ev(1, "issue opened", 9000, repo="ViraXVespa/GameRight",
           refs={"issue": 1270},
           summary="ViraXVespa/GameRight#1270 Issue opened: "
                   "A day-window piece"),
        ev(2, "worker started", 8900, worker="w-day1",
           sub_contact="GameRight",
           refs={"issue_ref": "GameRight#1270"},
           summary="worker started"),
        ev(3, "worker finished", 8800, worker="w-day1",
           sub_contact="GameRight",
           refs={"issue_ref": "GameRight#1270"},
           summary="worker finished"),
        ev(4, "pr opened", 8700, repo="ViraXVespa/GameRight",
           refs={"pr": 90},
           summary="ViraXVespa/GameRight#90 PR opened: A day piece"),
        ev(5, "pr merged", 8600, repo="ViraXVespa/GameRight",
           refs={"pr": 90},
           summary="ViraXVespa/GameRight#90 PR merged: A day piece"),
        ev(6, "worker started", 8500, worker="w-day2",
           sub_contact="GameRight",
           refs={"issue_ref": "GameRight#1271"},
           summary="worker started"),
    ]
    return {"events": events, "served_at": now, "viewers": 1}


def parity_quiet_feed():
    """The quiet-receipt corpus (GR #1514): a webhook
    delivery that derived an event, then a later quiet
    receipt for the same repo, and a quiet receipt for a
    repo no delivery reached. The receipt is the intake's
    own firing — the record's webhook delivery evidence
    must stand at the derived event's moment alone, in the
    fold and the view alike, while the receipts stand in
    the fired evidence as what they are."""
    now = int(time.time())

    def ev(seq, type_, ago, **fields):
        base = {
            "event_id": f"parity-quiet-{seq}",
            "type": type_,
            "occurred_at": now - ago,
            "observed_at": now - ago,
            "provenance": "reported",
            "source_key": f"parity-quiet:{seq}",
            "source_hash": "",
            "ingress": "script-reader",
            "sub_contact": None,
            "worker": None,
            "refs": {},
            "summary": type_,
            "repo": None,
            "seq": seq,
        }
        base.update(fields)
        return base

    events = [
        ev(1, "issue opened", 1000, ingress="github-webhook",
           repo="ViraXVespa/GameRight", refs={"issue": 1514},
           summary="ViraXVespa/GameRight#1514 Issue opened: "
                   "The webhook's quiet receipt"),
        ev(2, "trigger fired", 500, ingress="github-webhook",
           repo="ViraXVespa/GameRight",
           refs={"trigger": "webhook", "outcome": "quiet",
                 "detail": "a check_run delivery carried no "
                           "movement the journal records"},
           summary="GitHub webhook: a check_run delivery from "
                   "ViraXVespa/GameRight carried no movement "
                   "the journal records."),
        ev(3, "trigger fired", 400, ingress="github-webhook",
           repo="ViraXVespa/DepthDriver",
           refs={"trigger": "webhook", "outcome": "quiet",
                 "detail": "an issues delivery carried no "
                           "movement the journal records"},
           summary="GitHub webhook: an issues delivery from "
                   "ViraXVespa/DepthDriver carried no movement "
                   "the journal records."),
    ]
    return {"events": events, "served_at": now, "viewers": 1}


_SIGNAL_SRC = ROOT / "packages" / "gameright-signal" / "src"


def _statefold():
    import sys
    if str(_SIGNAL_SRC) not in sys.path:
        sys.path.insert(0, str(_SIGNAL_SRC))
    from gameright.signal import statefold
    return statefold


def _served_corpus(events: list) -> list:
    """The corpus in the form the endpoint serves it: the
    served-event derivation (the viewer's line and its
    source) applied to every event, so the legacy side
    folds what the feed would actually carry — the state
    side derives the same fields inside its own fold."""
    statefold = _statefold()
    from gameright.signal.envelope import Event
    return [statefold.served_event(Event.from_dict(e), e["seq"])
            for e in events]


def _state_answer(holder: dict, query: dict) -> dict:
    """One state answer over the holder's journal, computed
    by the host fold itself — the same code the endpoint
    runs (publish.py's route is its thin wrapper, held by
    the signal package's own route suite). The holder's
    events are the journal in seq order; its served_at is
    the answer's clock."""
    statefold = _statefold()
    from gameright.signal.envelope import Event
    pairs = [(e["seq"], Event.from_dict(e)) for e in holder["events"]]
    now = holder["served_at"]
    samples = [(now - 3600, 1), (now, 1)]
    head = pairs[-1][0] if pairs else 0
    if query.get("initial", [None])[0] is not None:
        # The bounded initial (GR #1354), as the endpoint
        # serves it on its local path: the fold's record
        # bounded to the present set and marked initial —
        # never the whole record unmarked (GR #1522).
        record = statefold.build_record(pairs, now=now,
                                        samples=samples)
        return {"envelope": "signaling-state/1", "served_at": now,
                "viewers": 1, "latest": head, "initial": True,
                "state": statefold.bounded_record(record)}
    if query.get("series", [None])[0] == "long":
        ordered = statefold.order_events(pairs)
        return {"envelope": "signaling-state/1", "served_at": now,
                "viewers": 1, "latest": head, "users_from": now - 3600,
                "series": statefold.long_series(
                    ordered, now * 1000, samples)}
    if "at" in query:
        at = float(query["at"][0])
        ordered = statefold.order_events(pairs)
        counts = statefold.point_counts(ordered, at * 1000)
        return {"envelope": "signaling-state/1", "served_at": now,
                "viewers": 1, "latest": head, "at": at, **counts}
    if "from_seq" in query:
        cursor = int(query["from_seq"][0])
        if holder.get("force_reset"):
            # One unusable patch (GR #1511): the cursor sits
            # outside the retained window. The answer is a
            # reset body, not a patch the page can apply.
            holder["force_reset"] = False
            record = statefold.build_record(
                pairs, now=now, samples=samples)
            return {"envelope": "signaling-state/1",
                    "served_at": now, "viewers": 1,
                    "latest": head, "reset": True,
                    "from": cursor, "to": head,
                    "state": record}
        new = statefold.build_record(pairs, now=now, samples=samples)
        old = statefold.build_record(
            [p for p in pairs if p[0] <= cursor],
            now=now, samples=[], subjects_only=True)
        subjects, removals = statefold.diff_records(old, new)
        transients = [statefold.served_event(event, seq)
                      for seq, event in pairs if seq > cursor]
        transients.sort(key=lambda e: (
            statefold.ts_ms(e["occurred_at"]), e["seq"]))
        answer = {"envelope": "signaling-state/1",
                  "served_at": now,
                  "viewers": 1, "latest": head, "patch": True,
                  "from": cursor, "to": head, "subjects": subjects,
                  "removals": removals, "figures": new["figures"],
                  "counts": new["counts"], "series": new["series"],
                  "windowEvents": new["windowEvents"],
                  "journal": new["journal"],
                  "transients": transients}
        if "view_scope" in holder:
            answer["view_scope"] = holder["view_scope"]
        return answer
    record = statefold.build_record(pairs, now=now, samples=samples)
    if holder.get("gap_workers"):
        # GR #1478's specimen shape: the record the page
        # holds stands with a gap in its subjects — the
        # named workers stand in the counts but not in the
        # subjects the scene is drawn from. The counts are
        # the state's and stay whole.
        gap = set(holder["gap_workers"])
        record["workers"] = {
            k: w for k, w in record["workers"].items()
            if k not in gap}
        for d in record["desks"].values():
            d["workers"] = [k for k in d["workers"]
                            if k not in gap]
    if "staffing" in holder:
        # GR #1351's seat-account specimen shape: the
        # staged record carries the staffing section in
        # the form GR #1550's supply leg will serve it —
        # the page reads the section where it stands.
        record["staffing"] = holder["staffing"]
    answer = {"envelope": "signaling-state/1", "served_at": now,
              "viewers": 1, "latest": head, "state": record}
    if "view_scope" in holder:
        # The endpoint serves the scope on every answer
        # (GR #1323); a holder carrying one stands for a
        # scoped deployment.
        answer["view_scope"] = holder["view_scope"]
    return answer


def _record_projection(events: list) -> dict:
    """The state record projected into the page fold's own
    shape, for the fold-level parity read: the same fields
    the browser-side projection reads off fold(), computed
    from the record the host's fold serialized."""
    statefold = _statefold()
    from gameright.signal.envelope import Event
    pairs = [(e["seq"], Event.from_dict(e)) for e in events]
    rec = statefold.build_record(pairs, now=0, samples=[],
                                 subjects_only=True)
    items = {}
    for key, i in rec["items"].items():
        items[key] = {
            "repo": i["repo"], "number": i["number"],
            "kind": i["kind"], "title": i["title"],
            "prState": i["prState"], "desk": i["desk"],
            "worker": i["worker"], "line": i["line"],
            "lineSource": i["lineSource"],
            "latest": i["latest"]["type"] if i["latest"] else None,
            "latestAt": (i["latest"]["occurred_at"] * 1000
                         if i["latest"] else None),
            "workLatest": (i["workLatest"]["type"]
                           if i["workLatest"] else None),
        }

    def prs_of(w):
        # workerPrs, over the record: the PRs the fold ties
        # to the worker's work in hand.
        cur = None
        if w["open"] and w["openItem"]:
            cur = rec["items"].get(w["openItem"])
        out = []
        for item in rec["items"].values():
            if item["kind"] != "pr":
                continue
            tied = item["worker"] and item["worker"] == w["name"]
            if not tied and cur and item["key"] == cur["key"]:
                tied = True
            if not tied and cur and cur["kind"] != "job" and \
                    item["repo"] == cur["repo"] and \
                    cur["number"] is not None:
                import re as _re
                names = _re.compile(
                    r"(?:#|issue )" + str(cur["number"]) + r"(\D|$)")
                if names.search(item["title"] or ""):
                    tied = True
            if tied:
                out.append(item)
        out.sort(key=lambda i: -(i["latest"]["occurred_at"]
                                 if i["latest"] else 0))
        return out[:3]

    def phase_of(w):
        # workerPhase, over the record.
        if w["statedPhase"]:
            return {"phase": w["statedPhase"], "source": "stated"}
        if not w["open"]:
            return None
        for pr in prs_of(w):
            if pr["prState"] not in ("merged", "closed"):
                return {"phase": "prove", "source": "derived"}
        start = None
        for lc in w["lifecycles"].values():
            if lc["last"] == "worker started" and lc["startedAt"] and \
                    (start is None or lc["startedAt"] < start):
                start = lc["startedAt"]
        if start is None and w["openItem"]:
            cur = rec["items"].get(w["openItem"])
            if cur and cur["kind"] == "job":
                start = cur["jobStartedAt"]
        if start is not None and w["directPastStart"]:
            return {"phase": "implement", "source": "derived"}
        return {"phase": "gather", "source": "derived"}

    workers = {}
    for key, w in rec["workers"].items():
        face = dict(w["face"])
        # workerFace's item half: the current item, else the
        # newest the worker carries; the line falls back to
        # the item's, and the reference is the record's own.
        item = None
        if w["open"] and w["openItem"]:
            item = rec["items"].get(w["openItem"])
        if item is None and w["items"]:
            item = max((rec["items"][k] for k in w["items"]),
                       key=lambda i: i["latest"]["occurred_at"])
        line = face["line"] or (item["line"] if item else "")
        cur = rec["items"].get(w["openItem"]) \
            if (w["open"] and w["openItem"]) else None
        if cur is not None and cur["repo"] and \
                cur["number"] is not None:
            ref = f"{cur['repo']} #{cur['number']}"
        else:
            ref = w["scanRef"]
        workers[key] = {
            "open": w["open"], "jobHolder": w["jobHolder"],
            "readonly": w["readonly"],
            "stale": w["stale"], "staleSince": w["staleSince"],
            "statedPhase": w["statedPhase"],
            "statedDoor": w["statedDoor"], "shade": w["shade"],
            "openItem": w["openItem"], "last": w["last"],
            "lifecycles": w["lifecycles"], "items": w["items"],
            "face": {"label": face["label"], "line": line,
                     "activity": face["activity"],
                     "screen": face["screen"]
                     if face["screen"] and
                     (time.time() * 1000 - face["screenAt"]
                      <= 15 * 60 * 1000) else "",
                     "screenStatus": face["screenStatus"]
                     if face["screen"] and
                     (time.time() * 1000 - face["screenAt"]
                      <= 15 * 60 * 1000) else "",
                     "lastMove": face["lastMove"]},
            "ref": ref, "sortStart": w["sortStart"],
            "phase": phase_of(w),
        }
    desks = {name: {"workers": d["workers"], "last": d["last"]}
             for name, d in rec["desks"].items()}
    jobs = {key: {f: job[f] for f in (
        "id", "title", "cls", "issue", "status", "queuedAt",
        "startedAt", "endedAt", "stagedNext", "feederEntry")}
        for key, job in rec["gpu"]["jobs"].items()}
    tenant = rec["gpu"]["tenant"]
    return {
        "items": items, "workers": workers, "desks": desks,
        "jobs": jobs,
        "tenant": jobs[tenant]["id"] if tenant else None,
        "staged": [jobs[k]["id"] for k in rec["gpu"]["staged"]],
        "rest": rec["gpu"]["rest"], "held": rec["gpu"]["held"],
    }


# The prepared document (GR #1732): a genuine read_state
# document, produced by the read layer itself
# (gameright.signal.domainread.read_state) over a scratch
# PostgreSQL house built for this suite — desks GameRight
# and DepthDriver, three workers standing (gr-alpha-seat
# holding GameRight#9001, gr-beta-seat holding
# GameRight#9002 and stopped on an approval flag,
# dd-alpha-seat holding DepthDriver#9001), one worker
# finished (gr-done-seat, standing nowhere — its
# finished Job on GameRight#9003 standing in the
# work_records member, GR #1786), six open
# issues, one open pull request. Frozen here as the
# layer's output stood; the layer's own suite proves the
# document's production, this suite proves the page binds
# it.
PREPARED_DOCUMENT = json.loads(r'''{
 "presentation": {
  "form": "build",
  "generation": 1,
  "keys": [
   "apply"
  ],
  "refreshed_at": "2026-12-22 12:17:28.000425+00:00"
 },
 "state": {
  "figures": {
   "facepalm": 1
  },
  "flag_stops": [
   {
    "act": "the push",
    "cleared_at": null,
    "id": 1,
    "open": true,
    "species": "approval",
    "stopped_at": "2026-12-22T12:17:27.778283+00:00",
    "tree": "seat/beta",
    "worker_id": 4,
    "worker_name": "gr-beta-seat"
   }
  ],
  "issues": [
   {
    "blocked_by": null,
    "can_claim": false,
    "claimed_at": "2026-12-22T12:17:27.717431+00:00",
    "claimed_by": 3,
    "claimed_by_name": "gr-alpha-seat",
    "id": 1,
    "is_claimed": true,
    "labels": [
     "task:signal"
    ],
    "milestone": "Signaling",
    "number": 9001,
    "repo_name": "GameRight",
    "repo_owner": "ViraXVespa",
    "repository_id": 1,
    "state": "open",
    "title": "The prepared page binds the state"
   },
   {
    "blocked_by": null,
    "can_claim": false,
    "claimed_at": "2026-12-22T12:17:27.718786+00:00",
    "claimed_by": 4,
    "claimed_by_name": "gr-beta-seat",
    "id": 2,
    "is_claimed": true,
    "labels": [
     "priority:high",
     "task:signal"
    ],
    "milestone": "Signaling",
    "number": 9002,
    "repo_name": "GameRight",
    "repo_owner": "ViraXVespa",
    "repository_id": 1,
    "state": "open",
    "title": "Consumption re-homes the consumers"
   },
   {
    "blocked_by": 1,
    "can_claim": false,
    "claimed_at": null,
    "claimed_by": null,
    "claimed_by_name": null,
    "id": 3,
    "is_claimed": false,
    "labels": [
     "task:signal"
    ],
    "milestone": "Signaling",
    "number": 9003,
    "repo_name": "GameRight",
    "repo_owner": "ViraXVespa",
    "repository_id": 1,
    "state": "open",
    "title": "The read layer carries no completed-work panel"
   },
   {
    "blocked_by": null,
    "can_claim": true,
    "claimed_at": null,
    "claimed_by": null,
    "claimed_by_name": null,
    "id": 4,
    "is_claimed": false,
    "labels": [],
    "milestone": "Signaling",
    "number": 9004,
    "repo_name": "GameRight",
    "repo_owner": "ViraXVespa",
    "repository_id": 1,
    "state": "open",
    "title": "The trial gate runs when the page is ready"
   },
   {
    "blocked_by": null,
    "can_claim": false,
    "claimed_at": "2026-12-22T12:17:27.71923+00:00",
    "claimed_by": 5,
    "claimed_by_name": "dd-alpha-seat",
    "id": 5,
    "is_claimed": true,
    "labels": [],
    "milestone": "Contest",
    "number": 9001,
    "repo_name": "DepthDriver",
    "repo_owner": "ViraXVespa",
    "repository_id": 2,
    "state": "open",
    "title": "The acceptance leg's tenth run"
   },
   {
    "blocked_by": null,
    "can_claim": true,
    "claimed_at": null,
    "claimed_by": null,
    "claimed_by_name": null,
    "id": 6,
    "is_claimed": false,
    "labels": [],
    "milestone": "",
    "number": 9002,
    "repo_name": "DepthDriver",
    "repo_owner": "ViraXVespa",
    "repository_id": 2,
    "state": "open",
    "title": "A second repo's open work"
   }
  ],
  "pull_requests": [
   {
    "checks": {},
    "head": "abc123",
    "id": 1,
    "number": 9001,
    "repo_name": "GameRight",
    "repo_owner": "ViraXVespa",
    "repository_id": 1,
    "state": "merged",
    "title": "The read layer",
    "worker_id": 6,
    "worker_name": "gr-done-seat"
   },
   {
    "checks": {},
    "head": "def456",
    "id": 2,
    "number": 9002,
    "repo_name": "GameRight",
    "repo_owner": "ViraXVespa",
    "repository_id": 1,
    "state": "open",
    "title": "The prepared page",
    "worker_id": null,
    "worker_name": null
   }
  ],
  "relations": [
   {
    "door": "signal.page",
    "id": 1,
    "name": "GameRight",
    "repo_name": "GameRight",
    "repo_owner": "ViraXVespa",
    "repository_id": 1,
    "root_name": "GameRight",
    "root_worker_id": 1,
    "seat_cap": 7
   },
   {
    "door": null,
    "id": 2,
    "name": "DepthDriver",
    "repo_name": "DepthDriver",
    "repo_owner": "ViraXVespa",
    "repository_id": 2,
    "root_name": "DepthDriver",
    "root_worker_id": 2,
    "seat_cap": 6
   }
  ],
  "resources": {
   "queue": [
    {
     "error": null,
     "finished_at": null,
     "id": 1,
     "issue_id": 5,
     "issue_number": 9001,
     "issue_repository_id": 2,
     "kind": "train",
     "queue": "gpu",
     "queued_at": "2026-12-22T11:17:27.779685+00:00",
     "started_at": "2026-12-22T11:27:27.779685+00:00",
     "state": "started",
     "worker_id": 5,
     "worker_name": "dd-alpha-seat"
    },
    {
     "error": null,
     "finished_at": null,
     "id": 2,
     "issue_id": null,
     "issue_number": null,
     "issue_repository_id": null,
     "kind": "train",
     "queue": "gpu",
     "queued_at": "2026-12-22T12:17:27.781794+00:00",
     "started_at": null,
     "state": "queued",
     "worker_id": null,
     "worker_name": null
    }
   ],
   "worktrees": []
  },
  "triggers": [
   {
    "config": {},
    "failed_fires": 1,
    "id": 1,
    "last_fire_at": "2026-12-22T12:17:27.783311+00:00",
    "last_success_at": null,
    "name": "size-sweep"
   }
  ],
  "work_records": [
   {
    "desk": "GameRight",
    "door": "signal.page",
    "finished_at": "2026-12-22T11:00:00+00:00",
    "id": 1,
    "issue_id": 3,
    "number": 9003,
    "outcome": "finished",
    "proof": "PR #9001",
    "pull_request_id": null,
    "repo_name": "GameRight",
    "repo_owner": "ViraXVespa",
    "started_at": "2026-12-22T10:00:00+00:00",
    "title": "The read layer carries no completed-work panel",
    "worker_id": 6,
    "worker_name": "gr-done-seat"
   }
  ],
  "workers": [
   {
    "current_item": null,
    "desk_id": 1,
    "desk_name": "GameRight",
    "id": 1,
    "kind": "desk",
    "level": 0,
    "name": "GameRight",
    "parent_id": null,
    "standing": "open"
   },
   {
    "current_item": null,
    "desk_id": 2,
    "desk_name": "DepthDriver",
    "id": 2,
    "kind": "desk",
    "level": 0,
    "name": "DepthDriver",
    "parent_id": null,
    "standing": "open"
   },
   {
    "current_item": "GameRight#9001",
    "desk_id": 1,
    "desk_name": "GameRight",
    "id": 3,
    "kind": "",
    "level": 1,
    "name": "gr-alpha-seat",
    "parent_id": 1,
    "standing": "open"
   },
   {
    "current_item": "GameRight#9002",
    "desk_id": 1,
    "desk_name": "GameRight",
    "id": 4,
    "kind": "",
    "level": 1,
    "name": "gr-beta-seat",
    "parent_id": 1,
    "standing": "open"
   },
   {
    "current_item": "DepthDriver#9001",
    "desk_id": 2,
    "desk_name": "DepthDriver",
    "id": 5,
    "kind": "",
    "level": 1,
    "name": "dd-alpha-seat",
    "parent_id": 2,
    "standing": "open"
   },
   {
    "current_item": null,
    "desk_id": 1,
    "desk_name": "GameRight",
    "id": 6,
    "kind": "",
    "level": 1,
    "name": "gr-done-seat",
    "parent_id": 1,
    "standing": "finished"
   }
  ]
 }
}''')


def _page_html() -> str:
    import sys
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    from tools import showcase
    files, problems = showcase.build(ROOT)
    assert not problems, problems
    return files["signaling/index.html"]


@unittest.skipUnless(sync_playwright is not None,
                     "playwright is not installed on this machine — "
                     "the fit assertion runs wherever a browser stands")
class SignalingFitTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls._pw = sync_playwright().start()
        try:
            cls._browser = cls._pw.chromium.launch(args=["--no-sandbox"])
        except Exception as exc:  # no browser stands here
            cls._pw.stop()
            raise unittest.SkipTest(
                f"no browser stands on this machine ({exc}) — the fit "
                "assertion runs wherever a browser stands") from exc
        cls._html = _page_html()

    @classmethod
    def tearDownClass(cls) -> None:
        cls._browser.close()
        cls._pw.stop()

    def _open(self, feed_holder: dict, width: int = 360, height: int = 800,
              url: str | None = None, dsf: float | None = None):
        page_kwargs: dict = {"viewport": {"width": width,
                                           "height": height}}
        if dsf is not None:
            page_kwargs["device_scale_factor"] = dsf
        page = self._browser.new_page(**page_kwargs)
        page.route("**/*", lambda r: r.abort())

        def feed_route(route):
            route.fulfill(status=200, content_type="application/json",
                          headers=CORS,
                          body=json.dumps(feed_holder["feed"]))

        def github_route(route):
            route.fulfill(status=200, content_type="application/json",
                          headers=CORS, body="{}")

        page.route("**/feed**", feed_route)
        page.route("https://api.github.com/**", github_route)
        if url is not None:
            # The page opened at its own URL — the form the
            # livestream specimens need, since they open the
            # page at a URL carrying the `livestream` query
            # parameter and judge that it enables nothing
            # (issues #1168, #1449).
            def doc_route(route):
                route.fulfill(status=200, content_type="text/html",
                              body=self._html)

            page.route("http://signaling.test/**", doc_route)
            page.goto(url)
        else:
            page.set_content(self._html)
        page.wait_for_selector("#tree [data-node]", timeout=15000)
        # The fit's transform transition settles before any
        # rendered box is measured.
        page.wait_for_timeout(700)
        return page

    def _fit_facts(self, page) -> dict:
        return page.evaluate("""() => {
          const box = document.getElementById('tree');
          const br = box.getBoundingClientRect();
          const nodes = [...document.querySelectorAll('#tree [data-node]')];
          let outside = 0;
          for (const n of nodes) {
            const r = n.getBoundingClientRect();
            if (r.left < br.left - 1.5 || r.right > br.right + 1.5 ||
                r.top < br.top - 1.5 || r.bottom > br.bottom + 1.5) {
              outside++;
            }
          }
          return {
            scrollW: box.scrollWidth, clientW: box.clientWidth,
            scrollH: box.scrollHeight, clientH: box.clientHeight,
            scale: treeFit.s, nodes: nodes.length, outside,
            docW: document.documentElement.scrollWidth,
            winW: window.innerWidth
          };
        }""")

    def test_tree_region_never_scrolls_at_phone_size(self):
        holder = {"feed": live_shaped_feed()}
        page = self._open(holder)
        try:
            # The full-set scene is the specimen: the fit
            # carries the whole graph at phone size (the
            # fresh view's default set is the layer test's
            # specimen, GR #1464).
            self._stand_full_set(page)
            facts = self._fit_facts(page)
            self.assertGreaterEqual(facts["nodes"], 25)
            self.assertLessEqual(facts["scrollW"], facts["clientW"])
            self.assertLessEqual(facts["scrollH"], facts["clientH"])
            self.assertEqual(facts["outside"], 0)
            self.assertLess(facts["scale"], 1)
            self.assertLessEqual(facts["docW"], facts["winW"] + 1.5)
        finally:
            page.close()

    def test_fit_recomputes_on_a_set_change(self):
        holder = {"feed": live_shaped_feed(tall=14)}
        page = self._open(holder)
        try:
            # The full-set scene is the specimen, on both
            # sides of the change (GR #1464: the fresh
            # view's defaults stand the layers down, and
            # the reload resets them, so the set is stood
            # again after it).
            self._stand_full_set(page)
            first = self._fit_facts(page)
            holder["feed"] = live_shaped_feed(tall=24)
            page.set_content(self._html)
            # The wait judges the new set itself, not a
            # count the standing content can already
            # satisfy: the tall set's last worker stands
            # only in the new feed, so the wait cannot
            # fire on pre-reload content (GR #1432).
            page.wait_for_selector("#tree [data-node]",
                                   timeout=15000)
            page.wait_for_timeout(700)
            self._stand_full_set(page)
            page.wait_for_function(
                "document.querySelector("
                "'#tree [data-node=\"worker:DepthDriver|dd-w24\"]')",
                timeout=15000)
            page.wait_for_timeout(700)
            grown = self._fit_facts(page)
            self.assertLess(grown["scale"], first["scale"])
            self.assertLessEqual(grown["scrollW"], grown["clientW"])
            self.assertLessEqual(grown["scrollH"], grown["clientH"])
            self.assertEqual(grown["outside"], 0)
        finally:
            page.close()

    def test_fit_recomputes_on_a_viewport_change(self):
        holder = {"feed": wide_shaped_feed()}
        page = self._open(holder)
        try:
            first = self._fit_facts(page)
            page.set_viewport_size({"width": 740, "height": 360})
            page.wait_for_timeout(900)
            turned = self._fit_facts(page)
            self.assertNotEqual(turned["scale"], first["scale"])
            self.assertLessEqual(turned["scrollW"], turned["clientW"])
            self.assertLessEqual(turned["scrollH"], turned["clientH"])
            self.assertEqual(turned["outside"], 0)
        finally:
            page.close()

    def test_phase_bands_order_the_sequence(self):
        holder = {"feed": phase_shaped_feed()}
        page = self._open(holder)
        try:
            facts = page.evaluate("""() => {
              const out = {};
              for (const id of ["w-silent", "w-gather", "w-prove"]) {
                const g = document.querySelector(
                  '[data-node="worker:GameRight|' + id + '"]');
                const r = g.getBoundingClientRect();
                out[id] = {
                  top: r.top, cx: r.left + r.width / 2,
                  phase: g.getAttribute("data-phase"),
                  source: g.getAttribute("data-phase-source")
                };
              }
              return out;
            }""")
            # The bands stand in the loop's order through
            # the desk's sequence: both gather workers (one
            # stated, one derived) before the prove worker,
            # though the prove worker started first and the
            # gather worker last — and the stacking law
            # arranges the whole sequence (#1219), so the
            # two gathers stand side by side in the head
            # row, start order holding left to right within
            # the band, the prove worker in the row below.
            self.assertAlmostEqual(facts["w-silent"]["top"],
                                   facts["w-gather"]["top"],
                                   delta=2)
            self.assertLess(facts["w-silent"]["cx"],
                            facts["w-gather"]["cx"])
            self.assertLess(facts["w-gather"]["top"],
                            facts["w-prove"]["top"])
            self.assertEqual(facts["w-prove"]["phase"], "prove")
            self.assertEqual(facts["w-prove"]["source"], "stated")
            self.assertEqual(facts["w-gather"]["phase"], "gather")
            self.assertEqual(facts["w-gather"]["source"], "stated")
            # The silent worker's phase is the page's derived
            # read, named as its own kind — never a statement,
            # and never Understand.
            self.assertEqual(facts["w-silent"]["phase"], "gather")
            self.assertEqual(facts["w-silent"]["source"], "derived")
        finally:
            page.close()

    def test_the_flyout_names_the_phase_and_its_kind(self):
        holder = {"feed": phase_shaped_feed()}
        page = self._open(holder)
        try:
            text = page.evaluate("""() => {
              const g = document.querySelector(
                '[data-node="worker:GameRight|w-prove"]');
              g.dispatchEvent(new MouseEvent('click', {bubbles: true}));
              return document.getElementById('nodepanel').textContent;
            }""")
            self.assertIn("Phase: Prove — stated by the worker", text)
            text = page.evaluate("""() => {
              const g = document.querySelector(
                '[data-node="worker:GameRight|w-silent"]');
              g.dispatchEvent(new MouseEvent('click', {bubbles: true}));
              return document.getElementById('nodepanel').textContent;
            }""")
            self.assertIn(
                "Phase: Gather — the page's read of its standing work",
                text)
        finally:
            page.close()

    def test_the_derived_phase_reads_the_workers_own_movement(self):
        holder = {"feed": supply_shaped_feed()}
        page = self._open(holder)
        try:
            facts = page.evaluate("""() => {
              const out = {};
              for (const id of ["w-moved", "w-fresh", "w-proving"]) {
                const g = document.querySelector(
                  '[data-node="worker:GameRight|' + id + '"]');
                out[id] = {
                  phase: g.getAttribute("data-phase"),
                  source: g.getAttribute("data-phase-source")
                };
              }
              return out;
            }""")
            # The derivation's evidence is the worker's own
            # record (#1178): a worker whose own movements
            # stand past its start reads implement — though
            # its movements never carry its item's ref — a
            # worker that has only started reads gather, and
            # a standing PR naming the work reads prove. All
            # three are the page's derived read, none stated,
            # and none is Understand.
            self.assertEqual(facts["w-moved"],
                             {"phase": "implement",
                              "source": "derived"})
            self.assertEqual(facts["w-fresh"],
                             {"phase": "gather",
                              "source": "derived"})
            self.assertEqual(facts["w-proving"],
                             {"phase": "prove",
                              "source": "derived"})
        finally:
            page.close()

    def test_worker_tags_are_the_number_or_a_gap(self):
        holder = {"feed": supply_shaped_feed()}
        page = self._open(holder)
        try:
            facts = page.evaluate("""() => {
              const out = {};
              for (const id of ["w-moved", "w-labelled",
                                "w-noref"]) {
                const g = document.querySelector(
                  '[data-node="worker:GameRight|' + id + '"]');
                const tag = g.querySelector('.tag');
                out[id] = tag ? tag.textContent : null;
              }
              return out;
            }""")
            # The tag's place carries the bare #NNNN or
            # nothing (#1179): a labelled worker's tag is
            # its number alone — the label stands in its
            # flyout, not beside the node — and a worker
            # whose record carries no reference stands with
            # an empty tag, the gap shown as a gap, never a
            # title fragment in the tag's place.
            self.assertEqual(facts["w-moved"], "#1178")
            self.assertEqual(facts["w-labelled"], "#1180")
            self.assertEqual(facts["w-noref"], "")
        finally:
            page.close()

    def test_a_numberless_job_item_reads_its_title_in_the_list(self):
        holder = {"feed": numberless_job_feed()}
        page = self._open(holder)
        try:
            self._stand_full_set(page)
            facts = page.evaluate("""() => {
              const refs = [...document.querySelectorAll(
                '.tile .tref')].map(s => s.textContent);
              return { refs,
                text: document.body.innerText };
            }""")
            # The work-in-hand list labels an item by the
            # reference its record carries (#1425): a
            # numbered item by its repo and number, as ever;
            # a numberless job by its own title; a job with
            # no title by its kind named plainly. The null
            # reference stands nowhere on the page.
            self.assertIn("GameRight #1425", facts["refs"])
            self.assertIn("sshd log probe for GR #1315",
                          facts["refs"])
            self.assertIn("Job", facts["refs"])
            self.assertNotIn("#null", facts["text"])
        finally:
            page.close()

    def test_a_feeder_pair_stands_once(self):
        holder = {"feed": feeder_pair_feed()}
        page = self._open(holder)
        try:
            self._stand_full_set(page)
            facts = page.evaluate("""() => {
              const title = "DD #2340 corpus v2 re-standing";
              const titled = [...document.querySelectorAll(
                '#tree [data-node]')].filter(n =>
                  n.textContent.includes(title));
              return {
                titled: titled.map(n =>
                  n.getAttribute('data-node')),
                tenants: document.querySelectorAll(
                  '[data-node^="gpu:gpu-tenant"]').length,
                staged: document.querySelectorAll(
                  '[data-node^="gpu:gpu-staged"]').length,
                jobWorker: !!document.querySelector(
                  '[data-node="worker:DepthDriver|gpu-feeder"]'),
                seatWorker: !!document.querySelector(
                  '[data-node="worker:DepthDriver|hq-seat"]')
              };
            }""")
            # One feeder entry is one work (#1179): the
            # feeder's read and the poller's catch-up fold
            # into a single job — the lane's tenant, with no
            # staged twin of itself behind it — under the
            # one worker the merged record names; the work's
            # full title stands only on the tenant's node,
            # once on the whole graph.
            self.assertEqual(facts["tenants"], 1)
            self.assertEqual(facts["staged"], 0)
            self.assertEqual(len(facts["titled"]), 1)
            self.assertTrue(facts["jobWorker"])
            self.assertFalse(facts["seatWorker"])
        finally:
            page.close()

    def test_lane_points_carry_issue_labels_like_the_rest(self):
        holder = {"feed": live_shaped_feed()}
        page = self._open(holder)
        try:
            self._stand_full_set(page)
            facts = page.evaluate("""() => {
              const tag = sel => {
                const g = document.querySelector(sel);
                const t = g && g.querySelector('.tag');
                return t ? t.textContent : null;
              };
              return {
                tenant: tag('[data-node="gpu:gpu-tenant:job-tenant"]'),
                staged: [1, 2, 3].map(i =>
                  tag('[data-node="gpu:gpu-staged:job-staged-' +
                    i + '"]'))
              };
            }""")
            # The lane's points carry the compact issue label
            # the workers wear (#1241): the number the job's
            # own record states, beside the point — the
            # tenant's #2340 and each staged job's number,
            # read the same way as the workers' tags.
            self.assertEqual(facts["tenant"], "#2340")
            self.assertEqual(facts["staged"],
                             ["#2350", "#2351", "#2352"])
        finally:
            page.close()

    def test_a_lane_point_with_no_issue_on_its_record_states_the_case(self):
        holder = {"feed": lane_gap_feed()}
        page = self._open(holder)
        try:
            self._stand_full_set(page)
            facts = page.evaluate("""() => {
              const tag = sel => {
                const g = document.querySelector(sel);
                const t = g && g.querySelector('.tag');
                return t ? t.textContent : null;
              };
              const g = document.querySelector(
                '[data-node="gpu:gpu-tenant:job-unlinked"]');
              g.dispatchEvent(new MouseEvent('click',
                {bubbles: true}));
              return {
                tenant: tag(
                  '[data-node="gpu:gpu-tenant:job-unlinked"]'),
                staged: tag('[data-node="gpu:gpu-staged:job-linked"]'),
                card: document.getElementById('nodepanel').textContent
              };
            }""")
            # No number is invented for a job whose record
            # states none (#1241): its tag stands empty, and
            # the flyout states the case in words — while the
            # staged job behind it carries its number and is
            # named by it in the same card.
            self.assertEqual(facts["tenant"], "")
            self.assertEqual(facts["staged"], "#2355")
            self.assertIn("its record names no issue for this work",
                          facts["card"])
            self.assertIn("DepthDriver#2355", facts["card"])
        finally:
            page.close()

    def test_the_card_is_light_and_its_state_stays_inside_it(self):
        holder = {"feed": live_shaped_feed()}
        page = self._open(holder)
        try:
            self._stand_full_set(page)
            facts = page.evaluate("""() => {
              const panel = document.getElementById('nodepanel');
              const read = sel => {
                const g = document.querySelector(sel);
                g.dispatchEvent(new MouseEvent('click',
                  {bubbles: true}));
                const pr = panel.getBoundingClientRect();
                const sr = panel.querySelector('.state')
                  .getBoundingClientRect();
                return {
                  width: pr.width,
                  role: !!panel.querySelector('.npanel-role'),
                  stateInside: sr.left >= pr.left - 1 &&
                    sr.right <= pr.right + 1 &&
                    sr.top >= pr.top - 1 &&
                    sr.bottom <= pr.bottom + 1
                };
              };
              return {
                worker: read(
                  '[data-node="worker:DepthDriver|dd-w14"]'),
                tenant: read('[data-node="gpu:gpu-tenant:job-tenant"]')
              };
            }""")
            # The lightened card (#1242): the page's light
            # measures in place of the slab's, no role word
            # standing in the head, and the state word inside
            # the card on every card — never clipped at its
            # edge, as the finding's capture showed it
            # ("QUEUED FOR TH…" past the card's edge).
            for card in (facts["worker"], facts["tenant"]):
                self.assertLessEqual(card["width"], 272)
                self.assertFalse(card["role"])
                self.assertTrue(card["stateInside"])
        finally:
            page.close()

    def test_the_card_says_a_restated_line_once(self):
        holder = {"feed": restating_feed()}
        page = self._open(holder)
        try:
            facts = page.evaluate("""() => {
              const panel = document.getElementById('nodepanel');
              const tap = sel => {
                const g = document.querySelector(sel);
                g.dispatchEvent(new MouseEvent('click',
                  {bubbles: true}));
                return panel.textContent;
              };
              return {
                echo: tap('[data-node="worker:GameRight|w-echo"]'),
                distinct: tap(
                  '[data-node="worker:GameRight|w-distinct"]')
              };
            }""")
            # One saying of the same text (#1242): a worker
            # whose current activity restates its line sees
            # the text once on its card, with no "Now:" line
            # repeating it; a worker whose activity says
            # something the line does not keeps its "Now:".
            self.assertEqual(
                facts["echo"].count("Tuning the bar run"), 1)
            self.assertNotIn("Now:", facts["echo"])
            self.assertIn("Now: Edited the cure in",
                          facts["distinct"])
        finally:
            page.close()

    def test_the_card_shows_the_lines_remainder(self):
        holder = {"feed": prefixing_feed()}
        page = self._open(holder)
        try:
            facts = page.evaluate("""() => {
              const panel = document.getElementById('nodepanel');
              const tap = sel => {
                const g = document.querySelector(sel);
                g.dispatchEvent(new MouseEvent('click',
                  {bubbles: true}));
                const line = panel.querySelector('.vline');
                return {
                  text: panel.textContent,
                  line: line ? line.textContent : ''
                };
              };
              return {
                prefix: tap('[data-node="worker:GameRight|w-prefix"]'),
                differ: tap('[data-node="worker:GameRight|w-differ"]'),
                empty: linePastLabel('Same words', 'Same words'),
                rest: linePastLabel('Label', 'Label — the rest'),
                whole: linePastLabel('Label', 'Other line')
              };
            }""")
            # The opening stands once (#1271): the head
            # carries the label, and the line under it is
            # only the remainder. A card whose label and
            # line differ keeps both whole.
            self.assertEqual(
                facts["prefix"]["text"].count(
                    "DD #2340 smoke corpus v2 BAR RUN"), 1)
            self.assertEqual(
                facts["prefix"]["line"], "15 specimens")
            self.assertIn("A different label",
                          facts["differ"]["text"])
            self.assertEqual(
                facts["differ"]["line"],
                "The line says something else")
            self.assertEqual(facts["empty"], "")
            self.assertEqual(facts["rest"], "the rest")
            self.assertEqual(facts["whole"], "Other line")
        finally:
            page.close()

    def test_door_bands_group_the_sequence_door_first(self):
        holder = {"feed": door_shaped_feed()}
        # The feed opens at 480x900 CSS px, not the
        # default 360x800: the triggers branch (#1233)
        # deepened this feed's tree past what the fit's
        # shallow band holds at phone size, so the specimen
        # re-opens where the feed stands shallow again.
        # Measured on the rendered page: the fit on this
        # feed binds on height — at 480 wide and 800 tall
        # the scale stands at 0.585 with the labels thinned
        # away; at 900 tall it stands at 0.665 and both
        # labels stand. The banding assertions below stand
        # unchanged; the larger opening is the branch's
        # recorded cost.
        page = self._open(holder, width=480, height=900)
        try:
            facts = page.evaluate("""() => {
              const facts = { scale: treeFit.s, workers: {}, labels: [] };
              for (const id of ["GameRight|w-chain-b",
                                "GameRight|w-chain-a",
                                "GameRight|w-signal-a",
                                "GameRight|w-loose"]) {
                const g = document.querySelector(
                  '[data-node="worker:' + id + '"]');
                const r = g.querySelector('.shape')
                  .getBoundingClientRect();
                facts.workers[id] = {
                  top: r.top, cx: r.left + r.width / 2,
                  door: g.getAttribute("data-door"),
                  phase: g.getAttribute("data-phase")
                };
              }
              for (const t of document.querySelectorAll(
                  '#tree .doorlabel')) {
                const r = t.getBoundingClientRect();
                facts.labels.push({
                  text: t.textContent,
                  cx: r.left + r.width / 2,
                  bottom: r.bottom
                });
              }
              return facts;
            }""")
            w = facts["workers"]
            # The fit stands shallow here, so the labels stand.
            self.assertGreaterEqual(facts["scale"], 0.62)
            # Door first: the chain's two workers stand
            # together at the sequence's head — side by side
            # in the head row, its gather at its prove's
            # left, the phase composing inside the door's
            # band — then the family's worker and the
            # door-less worker in the row below, the
            # door-less at the right though it started last
            # and reads gather: no door, no band.
            self.assertAlmostEqual(w["GameRight|w-chain-b"]["top"],
                                   w["GameRight|w-chain-a"]["top"],
                                   delta=2)
            self.assertLess(w["GameRight|w-chain-b"]["cx"],
                            w["GameRight|w-chain-a"]["cx"])
            self.assertLess(w["GameRight|w-chain-a"]["top"],
                            w["GameRight|w-signal-a"]["top"])
            self.assertAlmostEqual(w["GameRight|w-signal-a"]["top"],
                                   w["GameRight|w-loose"]["top"],
                                   delta=2)
            self.assertLess(w["GameRight|w-signal-a"]["cx"],
                            w["GameRight|w-loose"]["cx"])
            self.assertEqual(w["GameRight|w-chain-a"]["door"],
                             "the rename chain")
            self.assertEqual(w["GameRight|w-chain-a"]["phase"], "prove")
            self.assertEqual(w["GameRight|w-signal-a"]["door"],
                             "the signal family")
            self.assertIsNone(w["GameRight|w-loose"]["door"])
            # One label per door, each standing at its
            # head's own place above its band's first
            # worker; the door-less worker heads no band and
            # no label stands over it.
            labels = facts["labels"]
            self.assertEqual(
                sorted(lb["text"] for lb in labels),
                ["the rename chain", "the signal family"])
            heads = {"the rename chain": w["GameRight|w-chain-b"],
                     "the signal family": w["GameRight|w-signal-a"]}
            for lb in labels:
                head = heads[lb["text"]]
                self.assertLess(abs(lb["cx"] - head["cx"]), 3)
                self.assertLess(lb["bottom"], head["top"] + 2)
        finally:
            page.close()

    def test_grouping_is_per_desk(self):
        holder = {"feed": door_two_desk_feed()}
        page = self._open(holder)
        try:
            self._stand_full_set(page)
            facts = page.evaluate("""() => {
              const facts = { workers: {} };
              for (const id of ["GameRight|w-chain-b",
                                "GameRight|w-chain-a",
                                "GameRight|w-signal-a",
                                "DepthDriver|w-dd-chain"]) {
                const g = document.querySelector(
                  '[data-node="worker:' + id + '"]');
                const r = g.querySelector('.shape')
                  .getBoundingClientRect();
                facts.workers[id] = {
                  top: r.top, cx: r.left + r.width / 2,
                  door: g.getAttribute("data-door")
                };
              }
              return facts;
            }""")
            w = facts["workers"]
            # The same door name bands in both desks, and
            # gathers nobody across: the DepthDriver worker
            # carries the chain's name and stands in its own
            # desk's place, its centre a desk away from
            # GameRight's workers, while GameRight's
            # sequence keeps its door-first order around it
            # — the chain's pair in the head row, the
            # family's worker in the row below.
            self.assertEqual(w["DepthDriver|w-dd-chain"]["door"],
                             "the rename chain")
            self.assertGreater(
                abs(w["DepthDriver|w-dd-chain"]["cx"] -
                    w["GameRight|w-chain-b"]["cx"]), 30)
            self.assertAlmostEqual(w["GameRight|w-chain-b"]["top"],
                                   w["GameRight|w-chain-a"]["top"],
                                   delta=2)
            self.assertLess(w["GameRight|w-chain-b"]["cx"],
                            w["GameRight|w-chain-a"]["cx"])
            self.assertLess(w["GameRight|w-chain-a"]["top"],
                            w["GameRight|w-signal-a"]["top"])
        finally:
            page.close()

    def test_the_flyout_names_the_door(self):
        holder = {"feed": door_shaped_feed()}
        page = self._open(holder)
        try:
            text = page.evaluate("""() => {
              const g = document.querySelector(
                '[data-node="worker:GameRight|w-chain-a"]');
              g.dispatchEvent(new MouseEvent('click', {bubbles: true}));
              return document.getElementById('nodepanel').textContent;
            }""")
            self.assertIn(
                "Door: the rename chain — stated by the dispatching desk",
                text)
            text = page.evaluate("""() => {
              const g = document.querySelector(
                '[data-node="worker:GameRight|w-loose"]');
              g.dispatchEvent(new MouseEvent('click', {bubbles: true}));
              return document.getElementById('nodepanel').textContent;
            }""")
            self.assertNotIn("Door:", text)
        finally:
            page.close()

    def test_a_resolved_door_bands_and_a_doorless_worker_stands_ungrouped(self):
        holder = {"feed": resolved_door_feed()}
        # The specimen opens at the Author's screen target,
        # 720x1600: at the default phone size the fit thins
        # the door labels away on this feed (the standing
        # door specimen's recorded behavior), and the band
        # head's standing is part of what this specimen
        # witnesses.
        page = self._open(holder, width=720, height=1600)
        try:
            facts = page.evaluate("""() => {
              const facts = { workers: {}, labels: [] };
              for (const id of ["GameRight|w-resolved-b",
                                "GameRight|w-resolved-a",
                                "GameRight|w-unresolved"]) {
                const g = document.querySelector(
                  '[data-node="worker:' + id + '"]');
                const r = g.querySelector('.shape')
                  .getBoundingClientRect();
                facts.workers[id] = {
                  top: r.top, cx: r.left + r.width / 2,
                  door: g.getAttribute("data-door")
                };
              }
              for (const t of document.querySelectorAll(
                  '#tree .doorlabel')) {
                facts.labels.push(t.textContent);
              }
              return facts;
            }""")
            w = facts["workers"]
            # The resolved door bands its two workers at the
            # sequence's head under the map's own name; the
            # worker the supply resolved nothing for carries
            # no door, heads no band, and stands after them.
            self.assertEqual(w["GameRight|w-resolved-b"]["door"], "signal")
            self.assertEqual(w["GameRight|w-resolved-a"]["door"], "signal")
            self.assertIsNone(w["GameRight|w-unresolved"]["door"])
            self.assertEqual(facts["labels"], ["signal"])
            self.assertAlmostEqual(w["GameRight|w-resolved-b"]["top"],
                                   w["GameRight|w-resolved-a"]["top"],
                                   delta=2)
            self.assertLess(w["GameRight|w-resolved-a"]["top"],
                            w["GameRight|w-unresolved"]["top"])
        finally:
            page.close()

    def _stack_rows(self, page) -> dict:
        return page.evaluate("""() => {
          const nodes = [...nodeById.values()];
          const desk = nodes.find(
            n => n.id === 'desk:GameRight');
          const workers = nodes.filter(n => n.kind === 'worker')
            .map(n => ({ id: n.id, x: n.x, y: n.y }));
          const rows = [];
          for (const w of workers) {
            const row = rows.find(r => Math.abs(r.y - w.y) < 2);
            if (row) row.members.push(w); else rows.push({y: w.y, members: [w]});
          }
          rows.sort((a, b) => a.y - b.y);
          for (const r of rows) r.members.sort((a, b) => a.x - b.x);
          return {
            axis: desk.x,
            rows: rows.map(r => ({
              size: r.members.length,
              meanX: r.members.reduce((s, m) => s + m.x, 0) / r.members.length,
              order: r.members.map(m => m.id)
            })),
            readingOrder: rows.flatMap(r => r.members.map(m => m.id))
          };
        }""")

    def test_the_stacking_law_arranges_counts_as_drawn(self):
        # Her rendering (#1177): the rows for each count,
        # read off the drawing and measured — balanced rows
        # at the drawn widths, the taper at 10, the taper
        # with its last row doubled at 11, every row
        # centered on the desk's axis, the workers
        # filling the drawn positions in reading order in
        # their standing order.
        table = {1: [1], 2: [1, 1], 3: [2, 1], 4: [2, 2],
                 5: [2, 2, 1], 6: [2, 2, 2], 7: [3, 2, 2],
                 8: [3, 3, 2], 9: [3, 3, 3], 10: [4, 3, 2, 1],
                 11: [4, 3, 2, 2]}
        for count, want in table.items():
            holder = {"feed": stack_shaped_feed(count)}
            page = self._open(holder)
            try:
                self._stand_full_set(page)
                facts = self._stack_rows(page)
                self.assertEqual(
                    [r["size"] for r in facts["rows"]], want,
                    f"count {count}")
                for r in facts["rows"]:
                    self.assertAlmostEqual(
                        r["meanX"], facts["axis"], delta=1.5,
                        msg=f"count {count} row of {r['size']}")
                self.assertEqual(
                    facts["readingOrder"],
                    [f"worker:GameRight|w-stack-{i + 1}"
                     for i in range(count)],
                    f"count {count}")
                if count == 11:
                    fit = self._fit_facts(page)
                    self.assertLessEqual(fit["scrollW"], fit["clientW"])
                    self.assertLessEqual(fit["scrollH"], fit["clientH"])
                    self.assertEqual(fit["outside"], 0)
            finally:
                page.close()

    def test_the_stacking_composes_with_the_bands(self):
        # The composition stands (#1177 with #1079/#1162),
        # as cured (#1219): the phase bands decide the
        # sequence's order — gather before prove, however
        # late each started — and the law arranges the
        # WHOLE sequence in its place, never each band in
        # its own: the two gathers (the stated one and the
        # silent one, derived gather) as the head row's
        # pair, symmetric about the desk's axis, the prove
        # worker alone in the row below, on the axis.
        holder = {"feed": phase_shaped_feed()}
        page = self._open(holder)
        try:
            self._stand_full_set(page)
            facts = page.evaluate("""() => {
              const nodes = [...nodeById.values()];
              const desk = nodes.find(
                n => n.id === 'desk:GameRight');
              const at = id => nodes.find(
                n => n.kind === 'worker' && n.id.endsWith(id));
              const pick = id => { const n = at(id);
                return { x: n.x, y: n.y }; };
              return { axis: desk.x, silent: pick('w-silent'),
                gather: pick('w-gather'), prove: pick('w-prove') };
            }""")
            self.assertLess(facts["silent"]["y"], facts["prove"]["y"])
            self.assertLess(facts["gather"]["y"], facts["prove"]["y"])
            self.assertAlmostEqual(facts["silent"]["y"],
                                   facts["gather"]["y"], delta=1.5)
            self.assertLess(facts["silent"]["x"], facts["axis"])
            self.assertGreater(facts["gather"]["x"], facts["axis"])
            self.assertAlmostEqual(
                (facts["silent"]["x"] + facts["gather"]["x"]) / 2,
                facts["axis"], delta=1.5)
            self.assertAlmostEqual(facts["prove"]["x"],
                                   facts["axis"], delta=1.5)
        finally:
            page.close()

    def _desk_places(self, page) -> dict:
        return page.evaluate("""() => {
          const out = {};
          for (const n of nodeById.values()) {
            if (n.kind === 'desk') out[n.id] = { x: n.x, y: n.y };
          }
          return out;
        }""")

    def test_desks_stand_grouped_and_offset_not_in_a_line(self):
        # Her direction (GR #1350, 2026-12-19): "Your
        # current desk layout is a horizontally aligned
        # line. They should be offset vertically so they
        # can be better grouped for visibility." The wide
        # set stands composed (GR #1436): the population's
        # desk nodes — eight, Main Chat standing as the
        # root — plus the feed's one foreign desk on its
        # workers' lifecycles (Grok); the feed's other
        # names resolve into the population through the
        # naming table's aliases (DepthDriver HQ to
        # DepthDriver, WDB hub to WhatDwellsBelow), as
        # they always have. Under the grouped dealing no
        # two desks
        # share a top — every desk's y is its own, the
        # offsets growing in dealing order — and the desks
        # spread across more than one row and more than
        # one column, grouped in the area instead of strung
        # along it. The fit holds over the dealing as over
        # every form before it.
        holder = {"feed": wide_shaped_feed()}
        page = self._open(holder)
        try:
            self._stand_full_set(page)
            places = self._desk_places(page)
            self.assertEqual(sorted(places), sorted(
                "desk:" + name for name in (
                    "DepthDriver", "GameRight",
                    "WhatDwellsBelow", "Marketing", "Cutter",
                    "The Critic", "Man on the Street", "Isekai",
                    "Grok")))
            ys = [p["y"] for p in places.values()]
            self.assertEqual(len(set(ys)), len(places),
                             "two desks share a top: the line "
                             "stands")
            xs = {p["x"] for p in places.values()}
            self.assertGreater(len(xs), 1)
            facts = self._fit_facts(page)
            self.assertLessEqual(facts["scrollW"], facts["clientW"])
            self.assertLessEqual(facts["scrollH"], facts["clientH"])
            self.assertEqual(facts["outside"], 0)
        finally:
            page.close()

    def test_the_desk_set_is_the_population_not_the_feed(self):
        # GR #1436: desks never dissolve. The drawn desk set
        # is the declared population — the desks with chats
        # in the house — whatever the feed carries: a desk
        # whose last worker finished stands drawn, empty; a
        # desk the feed never names stands; and a name the
        # fold once keyed forever — a specimen's stamp, the
        # queue poller's job — keys no desk at all.
        holder = {"feed": population_feed()}
        page = self._open(holder)
        try:
            self._stand_full_set(page)
            desks = page.evaluate("""() => [...document
              .querySelectorAll('#tree [data-node^="desk:"]')]
              .map(n => n.getAttribute('data-node'))""")
            # The population stands drawn whole: eight desk
            # nodes, and the ninth — Main Chat — stands as
            # the root itself, the graph's head under its own
            # name, as it always has.
            self.assertEqual(sorted(desks), sorted(
                "desk:" + name for name in (
                    "DepthDriver", "GameRight",
                    "WhatDwellsBelow", "Marketing", "Cutter",
                    "The Critic", "Man on the Street",
                    "Isekai")),
                "the drawn desk set is the population")
            self.assertIsNotNone(page.query_selector(
                '#tree [data-node="root"]'),
                "the main desk stands as the root")
            workers = page.evaluate("""() => [...document
              .querySelectorAll('#tree [data-node^="worker:"]')]
              .map(n => n.getAttribute('data-node'))""")
            self.assertEqual(workers,
                             ["worker:DepthDriver|w-live"],
                             "the finished worker dissolved; "
                             "its desk stands empty")
        finally:
            page.close()

    def test_a_convening_stands_as_its_own_grouping_and_dissolves(self):
        # GR #1350's acceptance, driven: while four desks'
        # workers hold one proceeding open at once, the
        # convening stands as its own grouping — a
        # formation node in the tree, the four participants
        # its children, drawn together around its axis in
        # their own desks' colours — and when the holding
        # ends the formation is gone and the desks' places
        # read back exactly as the same standing set
        # without the convening deals them.
        holder = {"feed": convening_feed(convened=True)}
        page = self._open(holder)
        try:
            self._stand_full_set(page)
            facts = page.evaluate("""() => {
              const nodes = [...nodeById.values()];
              const f = nodes.find(n => n.kind === 'formation');
              if (!f) return { formation: null };
              return {
                formation: { id: f.id, x: f.x, y: f.y,
                  label: f.label },
                children: f.children.map(c => c.id),
                parts: f.children.map(c => ({
                  id: c.id, x: c.x, y: c.y, desk: c.w.desk })),
              };
            }""")
            self.assertIsNotNone(facts["formation"])
            self.assertEqual(
                sorted(facts["children"]),
                sorted(f"worker:{d}|w-conv-{i}" for i, d in
                       enumerate(["DepthDriver", "GameRight",
                                  "WhatDwellsBelow", "Marketing"])))
            f = facts["formation"]
            self.assertEqual(len(facts["parts"]), 4)
            for p in facts["parts"]:
                self.assertGreater(p["y"], f["y"])
                self.assertLessEqual(abs(p["x"] - f["x"]), 60,
                                     "a participant stands away "
                                     "from its convening")
            fit = self._fit_facts(page)
            self.assertLessEqual(fit["scrollW"], fit["clientW"])
            self.assertLessEqual(fit["scrollH"], fit["clientH"])
            self.assertEqual(fit["outside"], 0)
        finally:
            page.close()
        # The dissolved form: the holding has ended.
        holder = {"feed": convening_feed(convened=False)}
        page = self._open(holder)
        try:
            gone = page.evaluate("""() =>
              [...nodeById.values()]
                .some(n => n.kind === 'formation')""")
            self.assertFalse(gone)
            dissolved = self._desk_places(page)
        finally:
            page.close()
        # The control: the convening never stood.
        holder = {"feed": convening_never_feed()}
        page = self._open(holder)
        try:
            never = self._desk_places(page)
        finally:
            page.close()
        self.assertEqual(dissolved, never,
                         "the desks' places did not read back "
                         "as they were")

    def test_door_labels_thin_at_the_floor(self):
        holder = {"feed": door_tall_feed()}
        page = self._open(holder)
        try:
            facts = self._fit_facts(page)
            extra = page.evaluate("""() => ({
              scale: treeFit.s,
              labels: document.querySelectorAll('#tree .doorlabel').length,
              doored: document.querySelectorAll('#tree [data-door]').length
            })""")
            # The fit has deepened past the labels' band: the
            # labels have thinned in the fit's order — and
            # nothing else has moved: the banding stands on
            # the nodes, the tree still does not scroll, and
            # every node stands inside the region.
            self.assertLess(extra["scale"], 0.62)
            self.assertEqual(extra["labels"], 0)
            self.assertEqual(extra["doored"], 20)
            self.assertLessEqual(facts["scrollW"], facts["clientW"])
            self.assertLessEqual(facts["scrollH"], facts["clientH"])
            self.assertEqual(facts["outside"], 0)
        finally:
            page.close()

    def test_the_controls_stand_in_the_bottom_strip(self):
        holder = {"feed": live_shaped_feed()}
        page = self._open(holder)
        try:
            facts = page.evaluate("""() => {
              const dock = document.querySelector('.stripdock');
              const status = document.getElementById('statusbtn');
              const sr = status.getBoundingClientRect();
              const legendBtn = document.getElementById('legendbtn');
              const lr = legendBtn.getBoundingClientRect();
              const before = {
                header: !!document.querySelector('header'),
                statusTopRight: sr.top < 40 &&
                  sr.right > window.innerWidth - 40,
                legendBtnTopLeft: lr.top < 40 && lr.left < 40,
                legendClosedAtRest:
                  document.getElementById('legendpop').hidden,
                legendInDock: !!dock.querySelector('.legend'),
                legendInScene: !!document.querySelector(
                  '#tree .legend'),
                dockChildren: [...dock.children].map(
                  c => c.id || c.className),
                dockBottom: dock.getBoundingClientRect().bottom,
                depth: document.getElementById('main').className,
                stilledOnLoad:
                  document.body.classList.contains('noanim'),
                switchOnLoad:
                  document.getElementById('animswitch').checked
              };
              document.getElementById('legendbtn').click();
              const legendOpened =
                !document.getElementById('legendpop').hidden;
              document.getElementById('settingsbtn').click();
              const settingsOpen =
                !document.getElementById('settingspanel').hidden;
              document.querySelector(
                '#settingspanel [data-depth="1"]').click();
              const afterDepth =
                document.getElementById('main').className;
              const sw = document.getElementById('animswitch');
              sw.click();
              return { ...before, afterDepth, settingsOpen,
                legendOpened,
                noanim: document.body.classList.contains('noanim'),
                switchOn: sw.checked };
            }""")
            # No header stands on the page (the Author's
            # witness finding, item 6 on #1219): a tiny,
            # tappable status indicator stands in the top
            # right instead. The controls stand in the dock
            # — and the dock carries nothing else (the
            # re-derived §6.2/§6.5, #1207, as cured): the
            # monitor panel (collapsed), the settings
            # surface, and the one-row monitor bar carrying
            # the monitors' widget and the gear; the graph
            # key stands behind its ? toggle at the top
            # left (GR #1342), closed at rest and out of
            # the scene, not in the dock. The dock stands at the
            # viewport's bottom. The controls work from
            # there: the gear opens the settings surface,
            # its depth bar re-depths the scene, and its
            # switch is the scene's master — the page loads
            # with its ground stilled, animations-off the
            # working state for the decorative class
            # (§6.7), and its flow live (the split, GR
            # #1494), the switch standing on for the flow,
            # its own form showing its state; one click
            # stills the scene whole.
            self.assertFalse(facts["header"])
            self.assertTrue(facts["statusTopRight"])
            self.assertTrue(facts["legendBtnTopLeft"])
            self.assertTrue(facts["legendClosedAtRest"])
            self.assertTrue(facts["legendOpened"])
            self.assertFalse(facts["legendInDock"])
            self.assertFalse(facts["legendInScene"])
            self.assertEqual(facts["dockChildren"],
                             ["monitorpanel", "settingspanel",
                              "monitorbar"])
            self.assertLessEqual(facts["dockBottom"], 800 + 1.5)
            self.assertIn("depth-3", facts["depth"])
            self.assertIn("depth-1", facts["afterDepth"])
            self.assertTrue(facts["stilledOnLoad"])
            self.assertTrue(facts["switchOnLoad"])
            self.assertTrue(facts["settingsOpen"])
            self.assertTrue(facts["noanim"])
            self.assertFalse(facts["switchOn"])
            # And the fit still holds with the controls in
            # the dock: the tree region does not scroll and
            # every node stands inside it.
            fit = self._fit_facts(page)
            self.assertLessEqual(fit["scrollW"], fit["clientW"])
            self.assertLessEqual(fit["scrollH"], fit["clientH"])
            self.assertEqual(fit["outside"], 0)
        finally:
            page.close()

    def test_the_legend_opens_from_its_toggle_and_back_closes_it(self):
        # GR #1342 (stage 1 of #1336), read at the Author's
        # screen target against her sentence: "The legend
        # at the top of the page should be managed by a ?
        # toggle in the top left of the screen and should
        # present in a way that makes sense in that flow."
        # At rest the scene stands whole with no legend in
        # it; one tap on the ? presents the legend; Back
        # closes it and the scene is as it was; a second
        # tap closes it the same way. The page stands at
        # its own URL so the history stack is real.
        holder = {"feed": live_shaped_feed()}
        page = self._open(holder, url="http://signaling.test/")
        try:
            def pop_hidden():
                return page.evaluate(
                    "() => document.getElementById("
                    "'legendpop').hidden")

            self.assertTrue(pop_hidden())
            page.click("#legendbtn")
            page.wait_for_timeout(250)
            self.assertFalse(pop_hidden())
            entries = page.evaluate(
                "() => document.querySelector("
                "'#legendpop .legend').textContent")
            for name in ("Muse", "Desk", "Worker"):
                self.assertIn(name, entries)
            self.assertNotIn("Verifier", entries)
            page.evaluate("() => history.back()")
            page.wait_for_timeout(350)
            self.assertTrue(pop_hidden())
            page.click("#legendbtn")
            page.wait_for_timeout(250)
            self.assertFalse(pop_hidden())
            page.click("#legendbtn")
            page.wait_for_timeout(350)
            self.assertTrue(pop_hidden())
        finally:
            page.close()

    def test_the_dock_fits_the_phone_width(self):
        # The dock's own width at the Author's screen
        # target (issue #1196). The target, denominated in
        # the harness's own terms (her correction of
        # 2026-12-18: "Screen target should be 720x1600"):
        # 720x1600 is the device resolution; the harness
        # renders it at a device pixel ratio of 2, so the
        # CSS viewport is 360x800 — captures come out at
        # 720x1600 device pixels, and layout is measured
        # in the CSS pixels the page is laid out in, never
        # one reported as the other. This specimen is the
        # suite's first measured at that target; the older
        # specimens' 360x740 stands provisional under the
        # correction.
        #
        # The finding it guards: the control bar's five
        # controls carry a min-content floor (~442 CSS px)
        # wider than the phone, and the row could not
        # shrink them below it — re-measured at this
        # target on the pre-cure page, the Monitors
        # toggle's right edge stood at 442 against the 360
        # CSS px viewport, the only element on the page
        # over the width, reachable only by a sideways
        # drag. The dock specimen above asserts the dock's
        # children and its bottom; this one asserts its
        # width: the dock does not overflow itself, the
        # page does not widen past the viewport, and every
        # control's box stands inside the width — in the
        # panel's standing (collapsed) state and in its
        # open state alike.
        #
        # The specimen stands as the re-founded build's
        # requirement (the desk's routing, 2026-12-18):
        # the page stands interim until the build to the
        # re-derived §6 replaces it, and on the interim
        # page this specimen fails by the recorded
        # measurement — 442 against 360 — wherever a
        # browser stands. The bar rearrangement that met
        # it here (the depth bar on its own row at phone
        # width, the toggles sharing the row under it;
        # measured whole at the target) stands
        # denominated on #1196's face as the rebuild's
        # input, held with the rest of the bottom panel's
        # form for the re-derived plan to govern. The
        # re-founded build's form (§6.2/§6.5, #1207), as
        # cured on the Author's witness findings (#1219)
        # and re-derived by GR #1351:
        # the bottom UI is exactly one row — the monitor
        # widgets and the settings gear — and the
        # controls this specimen measures are the dock's
        # whole standing set: the four widgets and the
        # gear.
        holder = {"feed": live_shaped_feed()}
        page = self._open(holder, width=360, height=800, dsf=2)
        try:
            def width_facts() -> dict:
                return page.evaluate("""() => {
                  const dock = document.querySelector('.stripdock');
                  const controls = [...dock.querySelectorAll(
                    '#monitorwidgets .mwidget, #settingsbtn')];
                  return {
                    dpr: window.devicePixelRatio,
                    dockScrollW: dock.scrollWidth,
                    dockClientW: dock.clientWidth,
                    docScrollW:
                      document.documentElement.scrollWidth,
                    edges: controls.map(b => {
                      const r = b.getBoundingClientRect();
                      return { label: b.textContent.trim(),
                        left: r.left, right: r.right };
                    })
                  };
                }""")

            for state in ("standing", "expanded"):
                if state == "expanded":
                    page.click(
                      '#monitorwidgets .mwidget[data-panel="agents"]')
                    # The panel's opening re-fits the tree;
                    # its transition settles before any box
                    # is measured.
                    page.wait_for_timeout(700)
                facts = width_facts()
                self.assertEqual(facts["dpr"], 2)
                self.assertLessEqual(facts["dockScrollW"],
                                     facts["dockClientW"] + 1.5)
                self.assertLessEqual(facts["docScrollW"], 360 + 1.5)
                self.assertEqual(len(facts["edges"]), 5)
                for edge in facts["edges"]:
                    self.assertGreaterEqual(edge["left"], -1.5,
                                            edge["label"])
                    self.assertLessEqual(edge["right"], 360 + 1.5,
                                         edge["label"])
            # And the fit still holds with the bar in its
            # phone form: the tree region does not scroll and
            # every node stands inside it.
            fit = self._fit_facts(page)
            self.assertLessEqual(fit["scrollW"], fit["clientW"])
            self.assertLessEqual(fit["scrollH"], fit["clientH"])
            self.assertEqual(fit["outside"], 0)
        finally:
            page.close()

    def test_no_livestream_control_stands_on_the_page(self):
        holder = {"feed": directed_feed()}

        def traveller_facts(page) -> dict:
            return page.evaluate("""() => {
              const items = [...document.querySelectorAll(
                '#tree .traveler')];
              return {
                texts: items.map(t => t.textContent),
                directions: items.filter(t =>
                  t.classList.contains('direction')).length,
                hasToggle: !!document.getElementById('livetoggle'),
                hasSwitch: !!document.getElementById('liveswitch'),
                settingsSwitch: !!document.querySelector(
                  '#settingspanel #liveswitch'),
                hasAnim: !!document.getElementById('animswitch'),
                hasMoves: !!document.getElementById('moves'),
                stored: window.localStorage.getItem(
                  'signal-livestream'),
                liveOn
              };
            }""")

        # A visitor's page: no livestream control stands
        # anywhere — not in the page's standing chrome (her
        # finding, #1168 — the old dock switch's id stands
        # nowhere) and not in the settings surface (the
        # switch the #1400 cure housed there, the control's
        # third form, removed whole by #1449) — the mode
        # stands off with cold storage, the page writes no
        # stored state of its own, no list stands to carry
        # a direction in (§6.3, #1207), and the direction
        # the journal already carries stands nowhere.
        page = self._open(holder, url="http://signaling.test/")
        try:
            facts = traveller_facts(page)
            self.assertFalse(facts["hasToggle"])
            self.assertFalse(facts["hasSwitch"])
            self.assertFalse(facts["settingsSwitch"])
            self.assertTrue(facts["hasAnim"])
            self.assertFalse(facts["hasMoves"])
            self.assertIsNone(facts["stored"])
            self.assertFalse(facts["liveOn"])
            self.assertEqual(facts["directions"], 0)
            self.assertFalse(
                any("rename chain" in t for t in facts["texts"]))
            # The settings surface, opened and read whole:
            # its rows are the animations switch and the
            # depth control — no Livestream row stands
            # among them.
            page.click("#settingsbtn")
            rows = page.evaluate(
                "[...document.querySelectorAll("
                "'#settingspanel .setrow')]"
                ".map(r => r.textContent)")
            self.assertFalse(
                any("Livestream" in r for r in rows))
            self.assertTrue(
                any("Animations" in r for r in rows))
        finally:
            page.close()

        # The parameter enables nothing: the page opened
        # with `livestream` on its URL and cold storage
        # stands exactly as a page without it — mode off,
        # the recorded direction nowhere.
        page = self._open(
            holder, url="http://signaling.test/?livestream=1")
        try:
            facts = traveller_facts(page)
            self.assertFalse(facts["hasToggle"])
            self.assertFalse(facts["hasSwitch"])
            self.assertFalse(facts["hasMoves"])
            self.assertFalse(facts["liveOn"])
            self.assertEqual(facts["directions"], 0)
            self.assertFalse(
                any("rename chain" in t for t in facts["texts"]))
        finally:
            page.close()

        # The stored key is inert (#1449): a browser still
        # holding the #1400 form's value under
        # `signal-livestream` opens with the mode off —
        # nothing in the page reads the key — and a fresh
        # direction recorded while the value stands there
        # travels nowhere: with no control on the page, no
        # viewing the page serves stands under the mode
        # at all.
        page = self._open(holder, url="http://signaling.test/")
        try:
            page.evaluate(
                "window.localStorage.setItem("
                "'signal-livestream', 'on')")
            page.reload()
            page.wait_for_selector("#tree [data-node]",
                                   timeout=15000)
            page.wait_for_timeout(700)
            facts = traveller_facts(page)
            self.assertEqual(facts["stored"], "on")
            self.assertFalse(facts["liveOn"])
            self.assertEqual(facts["directions"], 0)
            now = int(time.time())
            feed = directed_feed()
            feed["events"].append({
                "type": "principal.directed", "event_id": "dir-fresh",
                "occurred_at": now, "sub_contact": "GameRight",
                "refs": {"issue_ref": "GameRight#1082"},
                "line": "Pause the sweep work until the corpus lands",
                "line_source": "authored",
                "summary":
                    "The Author directed GameRight at GameRight#1082"})
            feed["events"].sort(key=lambda e: e["occurred_at"])
            feed["served_at"] = now
            holder["feed"] = feed
            page.evaluate("load()")
            page.wait_for_timeout(1200)
            facts = traveller_facts(page)
            self.assertFalse(facts["liveOn"])
            self.assertEqual(facts["directions"], 0)
            self.assertFalse(
                any("Pause the sweep work" in t
                    for t in facts["texts"]))
            # And the fit still holds: the tree region does
            # not scroll and every node stands inside it.
            fit = self._fit_facts(page)
            self.assertLessEqual(fit["scrollW"], fit["clientW"])
            self.assertLessEqual(fit["scrollH"], fit["clientH"])
            self.assertEqual(fit["outside"], 0)
        finally:
            page.close()

    def test_a_facepalm_stands_nowhere_on_the_page(self):
        # The facepalm kind (#1377) is retired whole
        # (GR #1566): no reader lands it, no deriver builds
        # it, and the page carries no carriage for it in
        # any form — so a facepalm event standing in a feed
        # (the standing journal's record carries its past
        # events, and a feed may carry one still) stands
        # nowhere on the page: not on a cold page, not
        # under the `livestream` parameter (which enables
        # nothing), and not under a stored
        # `signal-livestream` value a browser still holds
        # from the switch's form (the key is inert, read by
        # nothing), fresh or recorded. Where the specimen
        # once judged a gate's discipline, it now judges
        # the retirement's trigger: nothing on the board
        # when the mode is off, and the inert routes
        # (the query, the stored key) still enable
        # nothing. The mode's own carriage is a later
        # specimen.
        def facepalm_feed():
            feed = directed_feed()
            feed["events"] = [
                e for e in feed["events"]
                if e["type"] != "principal.directed"]
            now = int(time.time())
            feed["events"].append({
                "type": "principal.facepalm",
                "event_id": "fp-old", "occurred_at": now - 120,
                "provenance": "observed",
                "ingress": "orchestrator",
                "sub_contact": "GameRight",
                "refs": {"chat": "chat-gr",
                         "message": "msg-old",
                         "form": "reaction"},
                "summary": "The Author 🤦 in GameRight"})
            feed["events"].sort(key=lambda e: e["occurred_at"])
            return feed

        def fresh_facepalm(now):
            return {
                "type": "principal.facepalm",
                "event_id": "fp-fresh", "occurred_at": now,
                "provenance": "observed",
                "ingress": "orchestrator",
                "sub_contact": "GameRight",
                "refs": {"chat": "chat-gr",
                         "message": "msg-fresh",
                         "form": "reaction"},
                "summary": "The Author 🤦 in GameRight"}

        def traveller_facts(page) -> dict:
            return page.evaluate("""() => {
              const items = [...document.querySelectorAll(
                '#tree .traveler')];
              return {
                texts: items.map(t => t.textContent),
                facepalms: items.filter(t =>
                  t.classList.contains('facepalm')).length,
                liveOn
              };
            }""")

        holder = {"feed": facepalm_feed()}
        page = self._open(holder, url="http://signaling.test/")
        try:
            facts = traveller_facts(page)
            self.assertFalse(facts["liveOn"])
            self.assertEqual(facts["facepalms"], 0)
        finally:
            page.close()

        page = self._open(
            holder, url="http://signaling.test/?livestream=1")
        try:
            facts = traveller_facts(page)
            self.assertFalse(facts["liveOn"])
            self.assertEqual(facts["facepalms"], 0)
        finally:
            page.close()

        # The stored key seeded with the switch form's
        # value: the page opens with the mode off all the
        # same, and a fresh marker recorded while the value
        # stands there travels nowhere.
        page = self._open(holder, url="http://signaling.test/")
        try:
            page.evaluate(
                "window.localStorage.setItem("
                "'signal-livestream', 'on')")
            page.reload()
            page.wait_for_selector("#tree [data-node]",
                                   timeout=15000)
            page.wait_for_timeout(700)
            facts = traveller_facts(page)
            self.assertFalse(facts["liveOn"])
            self.assertEqual(facts["facepalms"], 0)
            now = int(time.time())
            feed = facepalm_feed()
            feed["events"].append(fresh_facepalm(now))
            feed["events"].sort(key=lambda e: e["occurred_at"])
            feed["served_at"] = now
            holder["feed"] = feed
            page.evaluate("load()")
            page.wait_for_timeout(1200)
            facts = traveller_facts(page)
            self.assertFalse(facts["liveOn"])
            self.assertEqual(facts["facepalms"], 0)
            self.assertFalse(
                any("🤦" in t for t in facts["texts"]))
            fit = self._fit_facts(page)
            self.assertLessEqual(fit["scrollW"], fit["clientW"])
            self.assertLessEqual(fit["scrollH"], fit["clientH"])
            self.assertEqual(fit["outside"], 0)
        finally:
            page.close()

    def test_a_direction_travels_through_a_crowded_gather(self):
        # The crowded gather (#1401): in the state life a
        # patch batches everything the journal did while
        # the patch was being computed, so a direction can
        # arrive inside a crowd of ordinary movements. The
        # traveller cap binds the movements; a principal
        # event is not a movement in that traffic and never
        # competes with it for the last six — the Author's
        # word is not dropped by the crowd it arrived in.
        # The specimen judges the direction. A facepalm
        # rides the same cap exemption when livestream
        # mode is on (GR #1488); that carriage is its
        # own specimen.
        holder = {"feed": directed_feed()}
        page = self._open(holder, url="http://signaling.test/")
        try:
            self._stand_full_set(page)
            # No control on the page sets the mode (#1449),
            # so the specimen sets the page's mode state
            # directly: the act judges the traveller layer's
            # cap exemption, not an activation route — the
            # assignment is a specimen act, standing in no
            # shipped surface — and the mode stands on from
            # before every event it judges (liveSince zero),
            # so no settling wait stands between the act and
            # the records.
            page.evaluate("() => { liveOn = true; liveSince = 0; }")
            self.assertTrue(page.evaluate("() => liveOn"))
            now = int(time.time())
            feed = directed_feed()
            feed["events"].append({
                "type": "principal.directed", "event_id": "dir-crowd",
                "occurred_at": now, "sub_contact": "GameRight",
                "refs": {"issue_ref": "GameRight#1082"},
                "line": "Hold the release until the audit lands",
                "line_source": "authored",
                "summary":
                    "The Author directed GameRight at GameRight#1082"})
            for i in range(8):
                feed["events"].append({
                    "type": "worker activity",
                    "event_id": f"crowd-{i}",
                    "occurred_at": now,
                    "sub_contact": "GameRight",
                    "worker": "w-standing",
                    "summary": f"Crowd movement {i} in the same gather"})
            feed["events"].sort(key=lambda e: e["occurred_at"])
            feed["served_at"] = now
            holder["feed"] = feed
            page.evaluate("load()")
            page.wait_for_function(
                "document.querySelectorAll("
                "'#tree .traveler.direction').length === 1",
                timeout=15000)
            texts = page.evaluate(
                "[...document.querySelectorAll('#tree .traveler')]"
                ".map(t => t.textContent)")
            carried = [t for t in texts
                       if "Hold the release" in t]
            self.assertEqual(len(carried), 1)
            self.assertIn("The Author", carried[0])
        finally:
            page.close()

    def test_the_flyout_anchors_under_the_fit(self):
        holder = {"feed": live_shaped_feed()}
        page = self._open(holder)
        try:
            facts = page.evaluate("""() => {
              const g = document.querySelector(
                '[data-node="worker:DepthDriver|dd-w14"]');
              const before = g.getBoundingClientRect();
              g.dispatchEvent(new MouseEvent('click', {bubbles: true}));
              const panel = document.getElementById('nodepanel');
              const pr = panel.getBoundingClientRect();
              return {
                hidden: panel.hidden,
                nodeCx: before.left + before.width / 2,
                panelLeft: pr.left, panelRight: pr.right,
                panelTop: pr.top, panelBottom: pr.bottom
              };
            }""")
            self.assertFalse(facts["hidden"])
            self.assertGreaterEqual(facts["panelLeft"], 0)
            self.assertLessEqual(facts["panelRight"], 360)
            self.assertGreaterEqual(facts["panelTop"], 0)
            self.assertLessEqual(facts["panelBottom"], 800)
            # The panel stands beside the node it was tapped
            # on, under the fitted coordinates — not at the
            # page's origin or its unfitted place.
            self.assertLess(
                abs(facts["panelLeft"] - facts["nodeCx"]), 200)
        finally:
            page.close()

    def test_the_current_work_stands_in_the_scene_and_its_flyouts(self):
        holder = {"feed": working_shaped_feed()}
        page = self._open(holder)
        try:
            facts = page.evaluate("""() => {
              const panel = document.getElementById('nodepanel');
              const tap = (sel) => {
                const g = document.querySelector(sel);
                g.dispatchEvent(new MouseEvent('click',
                  {bubbles: true}));
                return panel.textContent;
              };
              return {
                hasList: !!document.getElementById('working'),
                linedNode: !!document.querySelector(
                  '[data-node="worker:GameRight|w-lined"]'),
                plainNode: !!document.querySelector(
                  '[data-node="worker:DepthDriver|w-plain"]'),
                doneNode: !!document.querySelector(
                  '[data-node="worker:GameRight|w-done"]'),
                lined: tap('[data-node="worker:GameRight|w-lined"]'),
                plain: tap(
                  '[data-node="worker:DepthDriver|w-plain"]')
              };
            }""")
            # The open set stands in the scene (§6.3, #1207),
            # and each worker's work is read in its flyout:
            # the lined worker by its own line, the line-less
            # worker by the reference its record carries, each
            # flyout naming its desk and phase — and the
            # finished worker nowhere, on no node and in no
            # list, no list standing at all.
            self.assertFalse(facts["hasList"])
            self.assertTrue(facts["linedNode"])
            self.assertTrue(facts["plainNode"])
            self.assertFalse(facts["doneNode"])
            self.assertIn("Building the current-work view",
                          facts["lined"])
            self.assertIn("GameRight", facts["lined"])
            self.assertIn("Prove", facts["lined"])
            self.assertIn("stated by the worker", facts["lined"])
            self.assertIn("DepthDriver #2401", facts["plain"])
            self.assertIn("DepthDriver", facts["plain"])
            self.assertNotIn("DepthDriver HQ", facts["plain"])
            self.assertIn("Gather", facts["plain"])
            self.assertNotIn("#1079", facts["lined"])
            # And the fit still holds with the flyout standing:
            # the tree region does not scroll and every node
            # stands inside it.
            fit = self._fit_facts(page)
            self.assertLessEqual(fit["scrollW"], fit["clientW"])
            self.assertLessEqual(fit["scrollH"], fit["clientH"])
            self.assertEqual(fit["outside"], 0)
        finally:
            page.close()

    def _panel_facts(self, page) -> dict:
        return page.evaluate("""() => {
          const panel = document.getElementById('monitorpanel');
          const visible = e => !!e && e.getBoundingClientRect().height > 0;
          const counts = {};
          for (const stat of document.querySelectorAll(
              '#monitorsrow .mstat')) {
            counts[stat.dataset.monitor] =
              stat.querySelector('.mcount').textContent;
          }
          const exp = document.querySelector('.monitor.expanded');
          const ident = document.querySelector(
            '#monitorwidgets .mwidget.identity');
          const sel = document.querySelector(
            '#monitorsrow .monitor.selected');
          const openPage = [...document.querySelectorAll(
            '.panelpage')].find(p => !p.hidden);
          return {
            panelHidden: panel.hidden,
            panelVisible: visible(panel),
            counts,
            figures: document.querySelectorAll(
              '#figstrip .widget').length,
            figuresVisible: visible(
              document.getElementById('figstrip')),
            expanded: exp ? exp.dataset.monitor : null,
            selected: sel ? sel.dataset.monitor : null,
            openPanel: openPage
              ? openPage.id.replace('panel-', '') : null,
            identity: ident ? ident.dataset.identity : null
          };
        }""")

    def test_the_monitor_panel_stages_by_tap_and_back(self):
        holder = {"feed": figures_hour_feed()}
        page = self._open(holder)
        try:
            # The panel system (§6.2, GR #1351) in a real
            # browser over a feed with movement in it: the
            # panel stands collapsed on load — the bar's
            # widgets stand with their panels shut, the
            # Agents widget's face the Desks monitor's
            # widget; the counters stand exact over this
            # feed (the desk population standing — the
            # house's nine, GR #1436 — two workers open of
            # the three who started, the feed's one
            # viewer), read here from the Agents panel's
            # own stats — and the fit holds with the panel
            # collapsed.
            facts = self._panel_facts(page)
            self.assertTrue(facts["panelHidden"])
            self.assertFalse(facts["panelVisible"])
            self.assertEqual(facts["counts"],
                             {"users": "1", "desks": "9",
                              "workers": "2"})
            self.assertEqual(facts["selected"], "desks")
            self.assertEqual(facts["identity"], None)
            fit = self._fit_facts(page)
            self.assertLessEqual(fit["scrollW"], fit["clientW"])
            self.assertLessEqual(fit["scrollH"], fit["clientH"])
            self.assertEqual(fit["outside"], 0)
            # The widget is the control: tapping the Agents
            # widget opens the Agents panel on its face
            # monitor — the Desks monitor standing selected
            # — with the movement figures housed under the
            # monitors, and the tree re-fits to the area the
            # open panel leaves.
            page.click(
              '#monitorwidgets .mwidget[data-panel="agents"]')
            page.wait_for_timeout(700)
            facts = self._panel_facts(page)
            self.assertFalse(facts["panelHidden"])
            self.assertTrue(facts["panelVisible"])
            self.assertEqual(facts["openPanel"], "agents")
            self.assertEqual(facts["selected"], "desks")
            self.assertEqual(facts["figures"], 5)
            self.assertTrue(facts["figuresVisible"])
            fit = self._fit_facts(page)
            self.assertLessEqual(fit["scrollW"], fit["clientW"])
            self.assertLessEqual(fit["scrollH"], fit["clientH"])
            self.assertEqual(fit["outside"], 0)
            # A tap on another monitor swaps the selection —
            # no stage is pushed, the backgrounds swap — and
            # a tap on the selected monitor expands it: the
            # expansion tap lives on the panel's own card,
            # the bar widget's tap on the open panel being
            # Back (item 10), so the staged discipline's
            # taps are read where §6.2 puts them, on the
            # monitors themselves in the panel.
            page.click('.monitor[data-monitor="workers"]')
            page.wait_for_timeout(300)
            facts = self._panel_facts(page)
            self.assertEqual(facts["selected"], "workers")
            self.assertEqual(facts["expanded"], None)
            page.click('.monitor[data-monitor="desks"]')
            page.wait_for_timeout(300)
            facts = self._panel_facts(page)
            self.assertEqual(facts["selected"], "desks")
            page.click('.monitor[data-monitor="desks"]')
            page.wait_for_timeout(700)
            facts = self._panel_facts(page)
            self.assertEqual(facts["expanded"], "desks")
            fit = self._fit_facts(page)
            self.assertLessEqual(fit["scrollW"], fit["clientW"])
            self.assertLessEqual(fit["scrollH"], fit["clientH"])
            self.assertEqual(fit["outside"], 0)
            # The scrub: a thumb-drag on the expanded
            # monitor's chart reads that monitor's count at
            # the dragged moment — the tooltip follows the
            # thumb and names the monitor's value, its own
            # reading alone (GR #1351: the monitors scrub
            # separately, as they stand separately).
            chart = page.query_selector(
                '.monitor.expanded .mchart')
            box = chart.bounding_box()
            page.mouse.move(box["x"] + box["width"] * 0.25,
                            box["y"] + box["height"] / 2)
            page.mouse.down()
            page.mouse.move(box["x"] + box["width"] * 0.75,
                            box["y"] + box["height"] / 2,
                            steps=5)
            tip = page.evaluate(
                "document.querySelector('.monitor.expanded "
                ".mtooltip')?.textContent || ''")
            self.assertIn("Desks", tip)
            self.assertNotIn("Workers", tip)
            page.mouse.up()
            # Back unwinds in stages: the first Back shrinks
            # the expanded monitor, the panel standing open
            # still. Its landing state is recorded — the
            # strip walk below reads its own landings
            # against it.
            page.go_back()
            page.wait_for_timeout(700)
            facts = self._panel_facts(page)
            self.assertEqual(facts["expanded"], None)
            self.assertFalse(facts["panelHidden"])
            self.assertEqual(facts["openPanel"], "agents")
            back_stage1 = {k: facts[k] for k in
                           ("expanded", "panelHidden", "openPanel")}
            # The second Back collapses the panel into the
            # selected monitor's widget, which becomes the
            # resting bar's identity.
            page.go_back()
            page.wait_for_timeout(700)
            facts = self._panel_facts(page)
            self.assertTrue(facts["panelHidden"])
            self.assertEqual(facts["identity"], "agents:desks")
            back_stage0 = {k: facts[k] for k in
                           ("panelHidden", "identity")}
            # The strip tap is Back (the Author's witness
            # finding, item 10 on #1219, with her
            # clarification: "The tap should do the same
            # thing as back, btw."). The panel re-opens by
            # the Agents widget's tap and re-expands by its
            # selected monitor's, and then the widget's own
            # tap unwinds it — one act with two surfaces:
            # each strip landing reads exactly as the Back
            # landing from the same stage read above.
            page.click(
              '#monitorwidgets .mwidget[data-panel="agents"]')
            page.wait_for_timeout(300)
            page.click('.monitor[data-monitor="desks"]')
            page.wait_for_timeout(700)
            facts = self._panel_facts(page)
            self.assertEqual(facts["expanded"], "desks")
            page.click(
              '#monitorwidgets .mwidget[data-panel="agents"]')
            page.wait_for_timeout(700)
            facts = self._panel_facts(page)
            self.assertEqual(
                {k: facts[k] for k in back_stage1}, back_stage1)
            page.click(
              '#monitorwidgets .mwidget[data-panel="agents"]')
            page.wait_for_timeout(700)
            facts = self._panel_facts(page)
            self.assertEqual(
                {k: facts[k] for k in back_stage0}, back_stage0)
            # The work-in-hand tiles (item 11 on #1219)
            # stand in the Work panel, their own surface:
            # the Work widget opens it — one tile per open
            # worker over this feed, each carrying its
            # item's number and its PR state in words (no
            # PR ties to either worker here, and the tile
            # says so plainly) — and a tile's tap opens the
            # worker's flyout, the detail reached without
            # returning to the scene. Each slot stands in
            # its own panel: the figures in the Agents
            # panel, the tiles in the Work panel, the
            # triggers in the Triggers panel.
            page.click(
              '#monitorwidgets .mwidget[data-panel="work"]')
            page.wait_for_timeout(700)
            facts = self._panel_facts(page)
            self.assertEqual(facts["openPanel"], "work")
            tiles = page.evaluate("""() => {
              const slot = document.getElementById('tilesslot');
              const home = id => document.getElementById(id)
                .closest('.panelpage').id;
              return {
                homes: { fig: home('figstrip'),
                  tiles: home('tilesslot'),
                  triggers: home('triggerslot') },
                tiles: [...slot.querySelectorAll('.tile')]
                  .map(t => t.textContent)
              };
            }""")
            self.assertEqual(tiles["homes"], {
                "fig": "panel-agents", "tiles": "panel-work",
                "triggers": "panel-triggers"})
            self.assertEqual(len(tiles["tiles"]), 2)
            self.assertTrue(any("#2201" in t
                                for t in tiles["tiles"]))
            self.assertTrue(any("#2202" in t
                                for t in tiles["tiles"]))
            self.assertTrue(all("No PR yet" in t
                                for t in tiles["tiles"]))
            page.click('#tilesslot .tile')
            page.wait_for_timeout(300)
            flyout = page.evaluate("""() => {
              const p = document.getElementById('nodepanel');
              return { hidden: p.hidden, text: p.textContent };
            }""")
            self.assertFalse(flyout["hidden"])
            self.assertIn("2201", flyout["text"])
            fit = self._fit_facts(page)
            self.assertLessEqual(fit["scrollW"], fit["clientW"])
            self.assertLessEqual(fit["scrollH"], fit["clientH"])
            self.assertEqual(fit["outside"], 0)
        finally:
            page.close()

    def test_the_widgets_open_different_panels(self):
        holder = {"feed": figures_hour_feed()}
        page = self._open(holder)
        try:
            # GR #1351: each widget opens its own panel —
            # different surfaces, one standing at a time.
            # The Work widget opens the panel carrying the
            # work in hand; the Triggers widget switches
            # the standing panel to the trigger rows; the
            # Agents widget returns to the monitors.
            page.click(
              '#monitorwidgets .mwidget[data-panel="work"]')
            page.wait_for_timeout(700)
            facts = self._panel_facts(page)
            self.assertEqual(facts["openPanel"], "work")
            self.assertTrue(page.evaluate(
                "document.getElementById('panel-agents')"
                ".hidden"))
            self.assertFalse(page.evaluate(
                "document.getElementById('panel-work')"
                ".hidden"))
            page.click(
              '#monitorwidgets .mwidget[data-panel="triggers"]')
            page.wait_for_timeout(700)
            facts = self._panel_facts(page)
            self.assertEqual(facts["openPanel"], "triggers")
            self.assertTrue(page.evaluate(
                "document.getElementById('panel-work')"
                ".hidden"))
            self.assertGreater(page.evaluate(
                "document.querySelectorAll("
                "'#triggerslot .trigger').length"), 0)
            page.click(
              '#monitorwidgets .mwidget[data-panel="agents"]')
            page.wait_for_timeout(700)
            facts = self._panel_facts(page)
            self.assertEqual(facts["openPanel"], "agents")
            fit = self._fit_facts(page)
            self.assertLessEqual(fit["scrollW"], fit["clientW"])
            self.assertLessEqual(fit["scrollH"], fit["clientH"])
            self.assertEqual(fit["outside"], 0)
        finally:
            page.close()

    def test_the_board_panel_carries_the_restored_views(self):
        holder = {"feed": board_shaped_feed()}
        page = self._open(holder)
        try:
            # GR #1351, the missing-75% term: the Board
            # widget's count is the open issues standing,
            # and its panel carries the four restored
            # views as monitors — Open issues 2, Recently
            # closed 2 (the closed issue and the merged
            # PR, both terminal inside the hour), Waiting
            # 1 (the unheld opening alone), Latest 4.
            self.assertEqual(page.evaluate(
                "document.querySelector("
                "'#monitorwidgets .mwidget[data-panel=\"board\"]"
                " .mwcount').textContent"), "2")
            page.click(
              '#monitorwidgets .mwidget[data-panel="board"]')
            page.wait_for_timeout(700)
            counts = page.evaluate("""() => {
              const out = {};
              for (const s of document.querySelectorAll(
                  '#boardrow .mstat')) {
                out[s.dataset.monitor] =
                  s.querySelector('.mcount').textContent;
              }
              return out;
            }""")
            self.assertEqual(counts, {
                "open": "2", "closed": "2",
                "waiting": "1", "latest": "4"})
            # The selected view's lines stand under the
            # row: Open issues stands selected first,
            # carrying both open issues, newest work
            # movement first — the waiting specimen's
            # opening stands newer than the held one's
            # start.
            lines = page.evaluate("""() => [...document
              .querySelectorAll('#boardslot .bline .bref')]
              .map(s => s.textContent)""")
            self.assertEqual(lines, ["#2402", "#2401"])
            titles = page.evaluate("""() => [...document
              .querySelectorAll('#boardslot .bline .btitle')]
              .map(s => s.textContent)""")
            self.assertEqual(titles, ["The waiting specimen",
                                      "The held specimen"])
            # Recently closed carries the hour's terminal
            # items, newest first.
            page.click('.monitor[data-monitor="closed"]')
            page.wait_for_timeout(300)
            lines = page.evaluate("""() => [...document
              .querySelectorAll('#boardslot .bline .bref')]
              .map(s => s.textContent)""")
            self.assertEqual(lines, ["#2404", "#2403"])
            # Waiting carries the unheld opening alone.
            page.click('.monitor[data-monitor="waiting"]')
            page.wait_for_timeout(300)
            lines = page.evaluate("""() => [...document
              .querySelectorAll('#boardslot .bline .bref')]
              .map(s => s.textContent)""")
            self.assertEqual(lines, ["#2402"])
            # Latest carries every item's newest movement,
            # the merge first.
            page.click('.monitor[data-monitor="latest"]')
            page.wait_for_timeout(300)
            lines = page.evaluate("""() => [...document
              .querySelectorAll('#boardslot .bline .bref')]
              .map(s => s.textContent)""")
            self.assertEqual(lines[0], "#2404")
            self.assertEqual(sorted(lines),
                             ["#2401", "#2402", "#2403", "#2404"])
            fit = self._fit_facts(page)
            self.assertLessEqual(fit["scrollW"], fit["clientW"])
            self.assertLessEqual(fit["scrollH"], fit["clientH"])
            self.assertEqual(fit["outside"], 0)
        finally:
            page.close()

    def test_no_ghost_stands_in_the_count_the_list_or_the_board(self):
        holder = {"feed": ghost_feed()}
        page = self._open(holder)
        try:
            # GR #1697: the canary's finish named another
            # item than its start (the mis-keyed form the
            # journal flags as an orphan finish), and the
            # standing projection closed the worker whole —
            # so the fold's count is the one worker genuinely
            # standing, the work panel lists exactly that
            # worker, and neither ghost item stands on the
            # board: not the canary's item (its start's
            # standing follows its worker's finish), not the
            # finish's item, and not the item whose latest
            # work event is the orphan flag itself (the flag
            # is terminal vocabulary, not movement).
            page.wait_for_function(
                "() => document.querySelector("
                "'#monitorwidgets .mwidget[data-panel=\"work\"]"
                " .mwcount').textContent === '1'",
                timeout=15000)
            self.assertEqual(page.evaluate(
                "document.querySelector("
                "'#monitorwidgets .mwidget[data-panel=\"board\"]"
                " .mwcount').textContent"), "1")
            page.click(
              '#monitorwidgets .mwidget[data-panel="work"]')
            page.wait_for_timeout(700)
            tiles = page.evaluate("""() => [...document
              .querySelectorAll('#tilesslot .tile')]
              .map(t => t.textContent)""")
            self.assertEqual(len(tiles), 1)
            self.assertIn("w-standing", tiles[0])
            page.click(
              '#monitorwidgets .mwidget[data-panel="board"]')
            page.wait_for_timeout(700)
            lines = page.evaluate("""() => [...document
              .querySelectorAll('#boardslot .bline .bref')]
              .map(s => s.textContent)""")
            self.assertEqual(lines, ["#1701"])
        finally:
            page.close()

    def test_the_workers_monitor_groups_by_kind(self):
        holder = {"feed": grouped_workers_feed()}
        page = self._open(holder)
        try:
            # GR #1351 over #1453's marking: the Workers
            # monitor's class account states the classes
            # apart — one active, one read-only — and its
            # expanded form groups the workers themselves.
            page.click(
              '#monitorwidgets .mwidget[data-panel="agents"]')
            page.wait_for_timeout(700)
            account = page.evaluate(
                "document.querySelector("
                "'.monitor[data-monitor=\"workers\"] .mclasses')"
                ".textContent")
            self.assertIn("Active 1", account)
            self.assertIn("Read-only 1", account)
            page.click('.monitor[data-monitor="workers"]')
            page.wait_for_timeout(300)
            page.click('.monitor[data-monitor="workers"]')
            page.wait_for_timeout(700)
            # Together, the standing form: one list, the
            # read-only worker tagged with its class.
            together = page.evaluate("""() => {
              const card = document.querySelector(
                '.monitor[data-monitor="workers"]');
              return {
                names: [...card.querySelectorAll(
                  '.wlist .wname')].map(s => s.textContent),
                tags: [...card.querySelectorAll(
                  '.wlist .wtag')].map(s => s.textContent),
                account: !!card.querySelector('.seataccount')
              };
            }""")
            self.assertEqual(together["names"],
                             ["w-active", "w-reader"])
            self.assertEqual(together["tags"], ["read-only"])
            # No staffing section stands in this life's
            # record, so no seat account stands: the
            # monitor shows what the record states.
            self.assertFalse(together["account"])
            # Apart: two headed groups, each with its own.
            page.click(
              '.wswitch button[data-classview="apart"]')
            page.wait_for_timeout(300)
            apart = page.evaluate("""() => {
              const card = document.querySelector(
                '.monitor[data-monitor="workers"]');
              return [...card.querySelectorAll('.wgroup')]
                .map(g => ({
                  head: g.querySelector('.wghead')
                    .textContent,
                  names: [...g.querySelectorAll(
                    '.wlist .wname')].map(
                      s => s.textContent)
                }));
            }""")
            self.assertEqual(apart, [
                {"head": "Active · 1", "names": ["w-active"]},
                {"head": "Read-only · 1",
                 "names": ["w-reader"]}])
            # One class without the other: the read-only
            # group stands alone.
            page.click(
              '.wswitch button[data-classview="readonly"]')
            page.wait_for_timeout(300)
            only = page.evaluate("""() => {
              const card = document.querySelector(
                '.monitor[data-monitor="workers"]');
              return [...card.querySelectorAll(
                '.wlist .wname')].map(s => s.textContent);
            }""")
            self.assertEqual(only, ["w-reader"])
        finally:
            page.close()

    def test_the_seat_account_reads_the_staffing_section(self):
        feed = parity_feed()
        holder = {"events": feed["events"],
                  "served_at": feed["served_at"],
                  "staffing": {"pools": [{
                      "name": "GameRight", "desk": "GameRight",
                      "order": 7, "open": 5, "readonly": 1,
                      "reserved": 1}]}}
        page = self._open_state(holder)
        try:
            # GR #1351's reserved-seat term, on a staged
            # record carrying the staffing section in the
            # form GR #1550's supply leg will serve: the
            # expanded Workers monitor carries the seat
            # account — the pool's working seats, its
            # read-only seats named apart, its reserved
            # seat standing as a seat, and its order.
            page.click(
              '#monitorwidgets .mwidget[data-panel="agents"]')
            page.wait_for_timeout(700)
            page.click('.monitor[data-monitor="workers"]')
            page.wait_for_timeout(300)
            page.click('.monitor[data-monitor="workers"]')
            page.wait_for_timeout(700)
            text = page.evaluate(
                "document.querySelector("
                "'.monitor[data-monitor=\"workers\"] "
                ".seataccount')?.textContent || ''")
            self.assertIn("GameRight", text)
            self.assertIn("5 working", text)
            self.assertIn("1 read-only", text)
            self.assertIn("1 reserved", text)
            self.assertIn("order 7", text)
        finally:
            page.close()

    def _figures(self, page) -> dict:
        return page.evaluate("""() => {
          const out = {};
          for (const w of document.querySelectorAll(
              '#figstrip .widget')) {
            out[w.querySelector('span').textContent] =
              w.querySelector('b').textContent;
          }
          return out;
        }""")

    def test_the_figures_state_the_hours_rates(self):
        holder = {"feed": figures_hour_feed()}
        page = self._open(holder)
        try:
            # The hand-counted hour, stated exactly — the
            # counts themselves, each labelled with the hour.
            self.assertEqual(self._figures(page), {
                "Issues per hour · last hour": "2",
                "PRs per hour · last hour": "1",
                "Landings per hour · last hour": "1",
                "Started per hour · last hour": "3",
                "Finished per hour · last hour": "1",
            })
        finally:
            page.close()

    def test_the_figures_fall_back_to_the_day_together(self):
        holder = {"feed": figures_day_feed()}
        page = self._open(holder)
        try:
            # Nothing moved in the last hour, so the whole
            # row reads the last day — the day's counts
            # divided by its hours, each labelled with the
            # day, never a mix of windows.
            self.assertEqual(self._figures(page), {
                "Issues per hour · last day": "0.5",
                "PRs per hour · last day": "1",
                "Landings per hour · last day": "2",
                "Started per hour · last day": "0.5",
                "Finished per hour · last day": "0",
            })
        finally:
            page.close()

    def test_an_empty_journal_states_no_figures(self):
        holder = {"feed": {"events": [],
                           "served_at": int(time.time()),
                           "viewers": 0}}
        page = self._browser.new_page(
            viewport={"width": 360, "height": 800},
            device_scale_factor=2)
        page.route("**/*", lambda r: r.abort())

        def feed_route(route):
            route.fulfill(status=200, content_type="application/json",
                          headers=CORS,
                          body=json.dumps(holder["feed"]))

        page.route("**/feed**", feed_route)
        page.set_content(self._html)
        try:
            page.wait_for_function(
                "document.getElementById('feedline').textContent"
                ".indexOf('empty') >= 0", timeout=15000)
            facts = page.evaluate("""() => ({
              panelHidden: document.getElementById('monitorpanel')
                .hidden,
              figHidden: document.getElementById('figstrip').hidden,
              figCount: document.querySelectorAll(
                '#figstrip .widget').length,
              emptyShown: !document.getElementById('empty').hidden,
              emptyText: document.getElementById('empty')
                .textContent,
              treeNodes: document.querySelectorAll(
                '#tree [data-node]').length,
              desks: [...document.querySelectorAll(
                '#tree [data-node^="desk:"]')].map(n => ({
                  id: n.getAttribute('data-node'),
                  quiet: n.classList.contains('stale'),
                  shape: n.querySelector('.shape')
                    ? n.querySelector('.shape').tagName : ''
                })),
              workers: document.querySelectorAll(
                '#tree [data-node^="worker:"]').length,
              scene: getComputedStyle(
                document.getElementById('tree')).backgroundColor,
              widgetsIdle: [...document.querySelectorAll(
                '#monitorwidgets .mwidget')].every(
                  n => n.classList.contains('idle')),
              statsIdle: [...document.querySelectorAll(
                '#monitorsrow .mstat')].every(
                  n => n.classList.contains('idle')),
              house: HOUSE_DESKS.slice(),
              stands: deskStands({ workers: [] }, []),
              panelCounts: [...document.querySelectorAll(
                '#monitorsrow .mstat .mcount')].map(
                  b => b.textContent),
              barNames: [...document.querySelectorAll(
                '#monitorwidgets .mwidget .mwname')].map(
                  s => s.textContent),
              barCounters: document.querySelectorAll(
                '#monitorwidgets .mwidget .mwcount').length
            })""")
            # An empty journal states no figures: the rows
            # stand hidden rather than reading a stillness
            # into silence. The scene stands in its resting
            # state (§6.1, GR #1335): mostly black, the
            # house's desks drawn as inactive monitors —
            # squares, quiet, not removed — and the empty
            # sentence over them. No worker stands. The
            # population stays in the record (GR #1436)
            # and the Desks counter reads it. The dock's
            # monitors are idle. The panel stands
            # collapsed, as on every load, and the bar
            # carries its four widgets (GR #1351).
            self.assertTrue(facts["panelHidden"])
            self.assertTrue(facts["figHidden"])
            self.assertEqual(facts["figCount"], 0)
            self.assertTrue(facts["emptyShown"])
            self.assertEqual(
                " ".join(facts["emptyText"].replace(
                    "\u2019", "'").split()),
                "No one's here! Connect your agent(s) "
                "to begin!")
            self.assertEqual(facts["scene"], "rgb(7, 8, 10)")
            self.assertEqual(facts["workers"], 0)
            self.assertEqual(
                sorted(d["id"] for d in facts["desks"]),
                sorted("desk:" + name for name in (
                    "DepthDriver", "GameRight",
                    "WhatDwellsBelow", "Marketing", "Cutter",
                    "The Critic", "Man on the Street",
                    "Isekai")))
            self.assertTrue(all(
                d["quiet"] and d["shape"] == "rect"
                for d in facts["desks"]))
            self.assertEqual(facts["treeNodes"],
                             1 + len(facts["desks"]))
            self.assertEqual(facts["house"], [
                "Main Chat", "DepthDriver", "GameRight",
                "WhatDwellsBelow", "Marketing", "Cutter",
                "The Critic", "Man on the Street", "Isekai"])
            self.assertTrue(facts["stands"])
            self.assertTrue(facts["widgetsIdle"])
            self.assertTrue(facts["statsIdle"])
            self.assertEqual(facts["panelCounts"], ["0", "9", "0"])
            self.assertEqual(facts["barNames"],
                             ["Desks", "Work", "Board", "Triggers"])
            self.assertEqual(facts["barCounters"], 4)
        finally:
            page.close()

    def test_the_depth_levels_are_navigable_scenes(self):
        # GR #1335 item 1, at 720x1600 device pixels. Main
        # Chat, Main Chat plus desks, and Main Chat plus
        # desks plus workers are three scenes. A depth
        # change draws a different layer. It does not
        # delete a desk: deskStands stays true, the house
        # list stays seeded, and the Desks counter does
        # not move. The fresh view's boards switch stays
        # off (GR #1464), so the workers' depth draws
        # workers without desk squares until boards are
        # asked for. The desks' depth draws the squares
        # anyway — that level is the desks.
        page = self._open({"feed": live_shaped_feed()}, dsf=2)
        try:
            def scene():
                return page.evaluate("""() => {
                  const ids = [...document.querySelectorAll(
                    '#tree [data-node]')]
                    .map(g => g.getAttribute('data-node'));
                  const on = document.querySelector(
                    '.depthbar button.on');
                  const mon = {};
                  for (const s of document.querySelectorAll(
                      '#monitorsrow .mstat')) {
                    mon[s.querySelector('.mname').textContent] =
                      s.querySelector('.mcount').textContent;
                  }
                  const shapeOf = prefix => {
                    const g = document.querySelector(
                      '#tree [data-node' +
                      (prefix ? '^="' + prefix + '"' : '="root"')
                      + '] .shape');
                    return g ? g.tagName : '';
                  };
                  const worker = document.querySelector(
                    '#tree [data-node^="worker:"] .shape');
                  const pts = worker
                    ? worker.getAttribute('points').trim()
                      .split(/\\s+/).length : 0;
                  return {
                    desks: ids.filter(
                      i => i.startsWith('desk:')).sort(),
                    workers: ids.filter(
                      i => i.startsWith('worker:')).length,
                    triggers: ids.filter(
                      i => i.startsWith('trigger:')).length,
                    root: ids.includes('root'),
                    head: document.querySelector(
                      '#tree [data-node="root"]').textContent,
                    label: on.getAttribute('aria-label'),
                    level: on.dataset.depth,
                    mon, stands: deskStands({}, []),
                    house: HOUSE_DESKS.length,
                    rootShape: shapeOf(''),
                    deskShape: shapeOf('desk:'),
                    workerPoints: pts
                  };
                }""")

            def go(level):
                page.click("#settingsbtn")
                page.click(
                    f'#settingspanel [data-depth="{level}"]')
                page.wait_for_timeout(500)
                page.click("#settingsbtn")

            full = scene()
            self.assertEqual(full["level"], "3")
            self.assertEqual(full["label"],
                             "Main Chat plus desks plus workers")
            self.assertGreater(full["workers"], 0)
            self.assertEqual(full["desks"], [])
            self.assertEqual(full["triggers"], 0)
            self.assertTrue(full["root"])
            self.assertIn("Muse", full["head"])
            self.assertEqual(full["rootShape"], "circle")
            self.assertEqual(full["workerPoints"], 3)
            self.assertTrue(full["stands"])
            self.assertEqual(full["house"], 9)
            monitors = full["mon"]
            self.assertEqual(monitors["Desks"], "9")

            go(1)
            chat = scene()
            self.assertEqual(chat["label"], "Main Chat")
            self.assertEqual(chat["level"], "1")
            self.assertTrue(chat["root"])
            self.assertEqual(chat["desks"], [])
            self.assertEqual(chat["workers"], 0)
            self.assertEqual(chat["triggers"], 0)
            self.assertEqual(chat["mon"], monitors)
            self.assertTrue(chat["stands"])
            self.assertEqual(chat["house"], 9)
            self.assertIn("Muse", chat["head"])

            go(2)
            desks = scene()
            self.assertEqual(desks["label"],
                             "Main Chat plus desks")
            self.assertEqual(desks["workers"], 0)
            self.assertEqual(desks["triggers"], 0)
            self.assertEqual(desks["desks"], sorted(
                "desk:" + name for name in (
                    "DepthDriver", "GameRight",
                    "WhatDwellsBelow", "Marketing", "Cutter",
                    "The Critic", "Man on the Street",
                    "Isekai")))
            self.assertEqual(desks["deskShape"], "rect")
            self.assertEqual(desks["rootShape"], "circle")
            self.assertEqual(desks["mon"], monitors)
            self.assertTrue(desks["stands"])
            self.assertEqual(desks["house"], 9)
            fit = self._fit_facts(page)
            self.assertLessEqual(fit["scrollW"], fit["clientW"])
            self.assertLessEqual(fit["scrollH"], fit["clientH"])
            self.assertEqual(fit["outside"], 0)

            go(3)
            back = scene()
            self.assertGreater(back["workers"], 0)
            self.assertEqual(back["desks"], [])
            self.assertEqual(back["workerPoints"], 3)
            self.assertEqual(back["mon"], monitors)
            page.click("#settingsbtn")
            page.check("#boardswitch")
            page.wait_for_timeout(500)
            with_boards = scene()
            self.assertGreater(with_boards["workers"], 0)
            self.assertEqual(with_boards["desks"], desks["desks"])
            self.assertEqual(with_boards["mon"], monitors)
            self.assertEqual(with_boards["workerPoints"], 3)
            self.assertEqual(with_boards["deskShape"], "rect")
        finally:
            page.close()

    def test_the_triggers_view_stands_in_the_panel(self):
        # The triggers view (§6.6; #1173) in a real browser
        # at the Author's target — 360x800 CSS px (720x1600
        # device px at DPR 2): the Triggers panel opened by
        # its widget (GR #1351), a firing standing in its
        # row with its time, a refusal standing as its
        # row's state, and a trigger with no firing reading
        # as never fired, not as absent. The page does not
        # widen past the viewport and the tree still fits
        # the area the open panel leaves.
        now = int(time.time())
        feed = live_shaped_feed()
        feed["events"].extend([
            {"type": "trigger.fired", "occurred_at": now - 120,
             "provenance": "reported", "ingress": "queue-poller",
             "refs": {"trigger": "queue-poller",
                      "outcome": "delivered"},
             "summary": "Queue poller: the queue read landed."},
            {"type": "trigger.fired", "occurred_at": now - 600,
             "provenance": "reported", "ingress": "orchestrator",
             "refs": {"trigger": "board-reconciler",
                      "outcome": "refused",
                      "detail": "a board read was refused"},
             "summary": "Board reconciler: a board read was "
                        "refused."},
            {"type": "trigger.fired", "occurred_at": now - 60,
             "provenance": "reported", "ingress": "script-reader",
             "refs": {"trigger": "safety-pass",
                      "outcome": "delivered",
                      "detail": "2 lines held back"},
             "summary": "Safety pass: 2 lines held back."},
        ])
        feed["events"].sort(key=lambda e: e["occurred_at"])
        holder = {"feed": feed}
        page = self._open(holder, dsf=2)
        try:
            page.click(
              '#monitorwidgets .mwidget[data-panel="triggers"]')
            page.wait_for_timeout(700)
            rows = page.evaluate("""() => {
              const out = {};
              for (const sec of document.querySelectorAll(
                  '#triggerslot .trigger')) {
                out[sec.querySelector('.tname').textContent] = {
                  state: sec.querySelector('.tstate').textContent,
                  last: sec.querySelector('.tlast').textContent,
                  detail: sec.querySelector('.tdetail')
                    ? sec.querySelector('.tdetail').textContent
                    : ''
                };
              }
              return out;
            }""")
            # The count is the census's own (GR #1531, the
            # form GR #1523 asks): the page's TRIGGERS
            # length, read here, so the numeral moves when
            # the census does.
            census = page.evaluate("() => TRIGGERS.length")
            self.assertEqual(len(rows), census,
                             "every census trigger stands as a row")
            queue = rows["Queue poller"]
            self.assertEqual(queue["state"], "standing")
            self.assertIn("last firing", queue["last"])
            self.assertIn("ago", queue["last"])
            recon = rows["Board reconciler"]
            self.assertEqual(recon["state"], "refused")
            self.assertIn("a board read was refused",
                          recon["detail"])
            safety = rows["Safety pass"]
            self.assertEqual(safety["state"], "standing")
            self.assertIn("2 lines held back", safety["detail"])
            timers = rows["Router timers"]
            self.assertEqual(timers["state"], "never fired")
            self.assertEqual(timers["last"], "no firing recorded")
            fit = self._fit_facts(page)
            self.assertLessEqual(fit["docW"], fit["winW"])
            self.assertLessEqual(fit["scrollW"], fit["clientW"])
            self.assertLessEqual(fit["scrollH"], fit["clientH"])
            self.assertEqual(fit["outside"], 0)
        finally:
            page.close()

    def test_the_triggers_stand_as_points_in_the_graph(self):
        # The triggers integrated into the main area (GR
        # #1233; the Author's form, 2026-12-18: "Like...
        # More points in the graph."): in a real browser at
        # the Author's target, panel shut, the scene carries
        # the triggers scattered through the flow where
        # they logically belong (GR #1343, stage 3 of
        # #1336; the Author's correction of 2026-12-19:
        # the Boards and Staffing branches dissolved, no
        # branch head standing anywhere) — one point per
        # censused trigger at its home: each repo's webhook
        # in its own desk's place, the assigner in the
        # GameRight desk's, the queue poller's point in the
        # lane's column, the boards' round trip and the
        # staffing chains chained off the root — each point
        # reading its state
        # on itself: a fresh delivered firing filled in the
        # scene's working green and named firing, a refusal
        # in the defect red under the blocked class, a quiet
        # cycle a hollow ring in the triggers' hue, a cycle
        # past its trace span a hollow amber ring named
        # stale, and a trigger with no firing a hollow grey
        # ring named never fired. The whole graph still
        # fits its area, and the depth law holds: the points
        # stand only at the workers' depth, their homes at
        # their own.
        now = int(time.time())
        feed = live_shaped_feed()
        feed["events"].extend([
            {"type": "trigger.fired", "occurred_at": now - 120,
             "provenance": "reported", "ingress": "queue-poller",
             "refs": {"trigger": "queue-poller",
                      "outcome": "delivered"},
             "summary": "Queue poller: the queue read landed."},
            {"type": "trigger.fired", "occurred_at": now - 600,
             "provenance": "reported", "ingress": "orchestrator",
             "refs": {"trigger": "board-reconciler",
                      "outcome": "refused",
                      "detail": "a board read was refused"},
             "summary": "Board reconciler: a board read was "
                        "refused."},
            {"type": "trigger.fired", "occurred_at": now - 120,
             "provenance": "reported", "ingress": "runtime-poller",
             "refs": {"trigger": "runtime-poller",
                      "outcome": "quiet"},
             "summary": "Runtime poller: a quiet cycle."},
            {"type": "trigger.fired", "occurred_at": now - 3600,
             "provenance": "reported", "ingress": "activity-poller",
             "refs": {"trigger": "activity-poller",
                      "outcome": "delivered"},
             "summary": "Activity poller: an old trace."},
        ])
        feed["events"].sort(key=lambda e: e["occurred_at"])
        holder = {"feed": feed}
        page = self._open(holder, dsf=2)
        try:
            self._stand_full_set(page)
            points = page.evaluate("""() => {
              const out = {};
              for (const g of document.querySelectorAll(
                  '#tree [data-node^="trigger:"]')) {
                const shape = g.querySelector('circle.shape');
                const cs = getComputedStyle(shape);
                out[g.getAttribute('data-node')] = {
                  aria: g.getAttribute('aria-label'),
                  blocked: g.classList.contains('blocked'),
                  fill: cs.fill, stroke: cs.stroke,
                  texts: [...g.querySelectorAll('text')]
                    .map(t => t.textContent).join(' ')
                };
              }
              return out;
            }""")
            # The count is the census's own (GR #1531, the
            # form GR #1523 asks): the page's TRIGGERS
            # length, read here, so the numeral moves when
            # the census does. A restated constant is how
            # 18 survived GR #1566 after the census grew.
            census = page.evaluate("() => TRIGGERS.length")
            self.assertEqual(len(points), census,
                             "every census trigger stands as a "
                             "point in the graph")
            heads = page.evaluate("""() => {
              const out = {};
              for (const id of ["triggers:boards",
                                "triggers:staffing"]) {
                out[id] = !!document.querySelector(
                  '#tree [data-node="' + id + '"]');
              }
              return out;
            }""")
            self.assertFalse(heads["triggers:boards"],
                             "no Boards branch head stands in "
                             "the graph")
            self.assertFalse(heads["triggers:staffing"],
                             "no Staffing branch head stands "
                             "in the graph")
            # The scatter, read off the scene's own drawn
            # lineage and geometry: a desk-homed point's
            # link runs to its own desk; a chain's points
            # share one column, descend in the chain's
            # order, and link one to the next — the chain's
            # head itself hanging off nothing drawn, the
            # chain being its own (GR #1461); the queue
            # poller stands in the lane's column.
            geo = page.evaluate("""() => {
              const centre = g => {
                const s = g.querySelector('.shape');
                if (!s) return null;
                if (s.tagName === 'circle') return {
                  x: +s.getAttribute('cx'),
                  y: +s.getAttribute('cy') };
                if (s.tagName === 'rect') return {
                  x: +s.getAttribute('x') +
                    (+s.getAttribute('width')) / 2,
                  y: +s.getAttribute('y') +
                    (+s.getAttribute('height')) / 2 };
                const p = s.getAttribute('points')
                  .split(' ')[0].split(',').map(Number);
                return { x: p[0], y: p[1] };
              };
              const at = id => {
                const g = document.querySelector(
                  '#tree [data-node="' + id + '"]');
                return g ? centre(g) : null;
              };
              const out = { points: {}, desks: {}, gpu: {},
                parents: {}, root: at('root'), lane: null };
              for (const g of document.querySelectorAll(
                  '#tree [data-node^="gpu:"]')) {
                out.gpu[g.getAttribute('data-node')] =
                  centre(g);
              }
              for (const g of document.querySelectorAll(
                  '#tree [data-node^="desk:"]')) {
                out.desks[g.getAttribute('data-node')] =
                  centre(g);
              }
              for (const g of document.querySelectorAll(
                  '#tree [data-node^="trigger:"]')) {
                const id = g.getAttribute('data-node');
                out.points[id] = centre(g);
                const edge = document.getElementById(
                  'edge-' + id.replace(/[^a-zA-Z0-9]+/g, '-'));
                if (edge) {
                  const m = edge.getAttribute('d')
                    .match(/M ([\\d.-]+) ([\\d.-]+)/);
                  out.parents[id] = { x: +m[1],
                    y: +m[2] - 16 };
                }
              }
              const laneNode = document.querySelector(
                '#tree [data-node="gpu"]');
              out.lane = laneNode ? centre(laneNode) : null;
              return out;
            }""")

            def parent_is(pid, home):
                par = geo["parents"][pid]
                return (abs(par["x"] - home["x"]) < 0.6 and
                        abs(par["y"] - home["y"]) < 0.6)

            self.assertTrue(
                parent_is("trigger:webhook:GameRight",
                          geo["desks"]["desk:GameRight"]),
                "the GameRight webhook hangs off the "
                "GameRight desk")
            self.assertTrue(
                parent_is("trigger:webhook:DepthDriver",
                          geo["desks"]["desk:DepthDriver"]),
                "the DepthDriver webhook hangs off the "
                "DepthDriver desk")
            self.assertTrue(
                parent_is("trigger:webhook:WhatDwellsBelow",
                          geo["desks"]["desk:WhatDwellsBelow"]),
                "the WhatDwellsBelow webhook hangs off the "
                "WDB desk")
            self.assertTrue(
                parent_is("trigger:assigner",
                          geo["desks"]["desk:GameRight"]),
                "the assigner hangs off the GameRight desk")
            for chain in (
                    ["trigger:router-listen",
                     "trigger:router-timers",
                     "trigger:board-reconciler"],
                    ["trigger:emit-route",
                     "trigger:postgres-notify",
                     "trigger:staffing-listener",
                     "trigger:staffing-runner"],
                    ["trigger:runtime-poller",
                     "trigger:script-reader",
                     "trigger:safety-pass",
                     "trigger:activity-poller",
                     "trigger:warden",
                     "trigger:boot-recovery"]):
                xs = [geo["points"][pid]["x"] for pid in chain]
                ys = [geo["points"][pid]["y"] for pid in chain]
                self.assertTrue(
                    all(abs(x - xs[0]) < 0.5 for x in xs),
                    "a chain's points share one column: " +
                    chain[0])
                self.assertTrue(
                    all(b > a for a, b in zip(ys, ys[1:])),
                    "a chain's points descend in its order: " +
                    chain[0])
                self.assertNotIn(
                    chain[0], geo["parents"],
                    "a chain's head hangs off nothing drawn "
                    "— the chain is its own (GR #1461): " +
                    chain[0])
                for prev, pid in zip(chain, chain[1:]):
                    self.assertTrue(
                        parent_is(pid, geo["points"][prev]),
                        "each point in a chain hangs off the "
                        "one before it: " + pid)
            self.assertEqual(
                geo["points"]["trigger:queue-poller"]["x"],
                geo["lane"]["x"],
                "the queue poller stands in the lane's own "
                "column")
            self.assertTrue(
                any(parent_is("trigger:queue-poller", c)
                    for c in geo["gpu"].values()),
                "the queue poller hangs in the lane's chain")
            # The head reads under the surface's own name
            # (GR #1461): Muse, never the role title.
            head_text = page.evaluate(
                "() => document.querySelector("
                "'#tree [data-node=\"root\"]').textContent")
            self.assertIn("Muse", head_text)
            self.assertNotIn("Orchestrator", head_text)
            queue = points["trigger:queue-poller"]
            self.assertTrue(queue["aria"].endswith("firing"))
            self.assertEqual(queue["fill"], "rgb(67, 181, 129)")
            self.assertIn("Queue poller", queue["texts"])
            recon = points["trigger:board-reconciler"]
            self.assertTrue(recon["aria"].endswith("refused"))
            self.assertTrue(recon["blocked"])
            self.assertEqual(recon["fill"], "rgb(224, 82, 77)")
            runtime = points["trigger:runtime-poller"]
            self.assertTrue(runtime["aria"].endswith("quiet"))
            self.assertEqual(runtime["fill"], "none")
            activity = points["trigger:activity-poller"]
            self.assertTrue(activity["aria"].endswith("stale"))
            self.assertEqual(activity["fill"], "none")
            self.assertEqual(activity["stroke"],
                             "rgb(224, 165, 46)")
            timers = points["trigger:router-timers"]
            # A point with no firing is quiet (GR #1470): the
            # accessible name carries the scene word and the
            # quiet mark the node already draws.
            self.assertTrue(
                timers["aria"].endswith(
                    "never fired \u2014 quiet"))
            self.assertEqual(timers["fill"], "none")
            self.assertEqual(timers["stroke"],
                             "rgb(122, 129, 145)")
            fit = self._fit_facts(page)
            self.assertLessEqual(fit["docW"], fit["winW"])
            self.assertLessEqual(fit["scrollW"], fit["clientW"])
            self.assertLessEqual(fit["scrollH"], fit["clientH"])
            self.assertEqual(fit["outside"], 0)
            # The depth law: the points stand only at the
            # workers' depth — at the desks' depth and at
            # the head's depth the scene carries
            # their homes alone, and no branch head stands
            # at any depth.
            page.click("#settingsbtn")
            page.wait_for_timeout(300)
            page.click('#settingspanel [data-depth="2"]')
            page.wait_for_timeout(700)
            depth2 = page.evaluate("""() => ({
              boards: !!document.querySelector(
                '#tree [data-node="triggers:boards"]'),
              staffing: !!document.querySelector(
                '#tree [data-node="triggers:staffing"]'),
              points: document.querySelectorAll(
                '#tree [data-node^="trigger:"]').length
            })""")
            self.assertFalse(depth2["boards"])
            self.assertFalse(depth2["staffing"])
            self.assertEqual(depth2["points"], 0)
            page.click('#settingspanel [data-depth="1"]')
            page.wait_for_timeout(700)
            depth1 = page.evaluate("""() => ({
              boards: !!document.querySelector(
                '#tree [data-node="triggers:boards"]'),
              staffing: !!document.querySelector(
                '#tree [data-node="triggers:staffing"]'),
              points: document.querySelectorAll(
                '#tree [data-node^="trigger:"]').length
            })""")
            self.assertFalse(depth1["boards"])
            self.assertFalse(depth1["staffing"])
            self.assertEqual(depth1["points"], 0)
        finally:
            page.close()

    def test_the_journal_stands_as_a_point_in_the_graph(self):
        # The journal's own point (GR #1515): the chain's
        # sink drawn in the scene. In a real browser at the
        # Author's target, the journal stands in its ledger
        # form as the chain's own point (GR #1461: no link
        # runs from the head to it — it is attached to the
        # chain, not to any surface), its face carrying
        # its intake — the window's count and the last
        # hour's — in its own lines, and the whole graph
        # still fits its area. The census's "journal only"
        # routes name this point; the destination stands
        # drawn at last.
        now = int(time.time())
        feed = live_shaped_feed()
        feed["events"].extend([
            {"type": "trigger.fired", "occurred_at": now - 90,
             "provenance": "reported", "ingress": "emit-route",
             "refs": {"trigger": "emit-route",
                      "outcome": "delivered"},
             "summary": "Emit route: an emission landed."},
        ])
        feed["events"].sort(key=lambda e: e["occurred_at"])
        total = len(feed["events"])
        holder = {"feed": feed}
        page = self._open(holder, dsf=2)
        try:
            # The full-set scene is the specimen (GR
            # #1545: GR #1464's defaults stand the
            # triggers layer down in a fresh view, and
            # the journal stands down with its traffic —
            # the set is stood here as in every sibling
            # specimen).
            self._stand_full_set(page)
            facts = page.evaluate("""() => {
              const g = document.querySelector(
                '#tree [data-node="journal"]');
              if (!g) return { stands: false };
              const rect = g.querySelector('rect');
              return {
                stands: true,
                aria: g.getAttribute('aria-label'),
                texts: [...g.querySelectorAll('text')]
                  .map(t => t.textContent),
                edge: !!document.getElementById('edge-journal'),
                ledger: !!rect &&
                  (+rect.getAttribute('height') >
                   +rect.getAttribute('width'))
              };
            }""")
            self.assertTrue(facts["stands"],
                            "the journal stands as a point")
            self.assertTrue(facts["ledger"],
                            "the journal's form is the ledger")
            self.assertFalse(facts["edge"],
                             "no link runs from the head to "
                             "the journal — it stands as the "
                             "chain's own (GR #1461)")
            self.assertIn("Journal", facts["aria"])
            joined = " ".join(facts["texts"])
            self.assertIn(f"{total} entries", joined)
            self.assertIn("in the last hour", joined)
            fit = self._fit_facts(page)
            self.assertEqual(fit["outside"], 0)
            self.assertLessEqual(fit["scrollW"], fit["clientW"])
            self.assertLessEqual(fit["scrollH"], fit["clientH"])
        finally:
            page.close()

    def test_the_triggers_state_their_routing(self):
        # The trigger points state their routing (GR #1246;
        # the routing census on #1233's face): in a real
        # browser at the Author's target, every trigger's
        # point carries its routing in its own label beside
        # its state — delivered to a named consumer, acted
        # on where it fires, journaled only, or cannot fire —
        # its panel card states the routing in
        # plain words, and its flyout states the same line,
        # so a firing that reaches no consumer reads as one
        # at a glance on both surfaces. Batch B (#1270)
        # carries the class onto the graph itself: the
        # point's own visible label states the route word
        # under its name at scene scale, no tap needed —
        # the visible texts are read below alongside the
        # labels.
        now = int(time.time())
        feed = live_shaped_feed()
        feed["events"].extend([
            {"type": "trigger.fired", "occurred_at": now - 120,
             "provenance": "reported", "ingress": "queue-poller",
             "refs": {"trigger": "queue-poller",
                      "outcome": "delivered"},
             "summary": "Queue poller: the queue read landed."},
        ])
        feed["events"].sort(key=lambda e: e["occurred_at"])
        holder = {"feed": feed}
        page = self._open(holder, dsf=2)
        try:
            self._stand_full_set(page)
            arias = page.evaluate("""() => {
              const out = {};
              for (const g of document.querySelectorAll(
                  '#tree [data-node^="trigger:"]')) {
                out[g.getAttribute('data-node')] = {
                  aria: g.getAttribute('aria-label'),
                  texts: [...g.querySelectorAll('text')]
                    .map(t => t.textContent)
                };
              }
              return out;
            }""")
            # The count is the census's own (GR #1531, the
            # form GR #1523 asks): the page's TRIGGERS
            # length, read here, so the numeral moves when
            # the census does.
            census = page.evaluate("() => TRIGGERS.length")
            self.assertEqual(len(arias), census,
                             "every census trigger stands as a "
                             "point in the graph")
            self.assertIn("through the router",
                          arias["trigger:webhook:GameRight"]
                          ["aria"])
            self.assertIn("journal only",
                          arias["trigger:queue-poller"]["aria"])
            self.assertTrue(
                arias["trigger:queue-poller"]["aria"]
                .endswith("firing"))
            self.assertIn("journal only",
                          arias["trigger:runtime-poller"]["aria"])
            self.assertIn("reaches the evaluation",
                          arias["trigger:staffing-runner"]
                          ["aria"])
            self.assertIn("reaches the listener",
                          arias["trigger:postgres-notify"]["aria"])
            self.assertIn("cannot fire",
                          arias["trigger:router-timers"]["aria"])
            self.assertIn("delivered to the holder",
                          arias["trigger:router-listen"]["aria"])
            # The routing stands on the graph itself
            # (#1270): each point's visible label carries
            # its route word, readable at scene scale.
            self.assertIn("through the router",
                          arias["trigger:webhook:GameRight"]
                          ["texts"])
            self.assertIn("journal only",
                          arias["trigger:queue-poller"]["texts"])
            self.assertIn("journal only",
                          arias["trigger:runtime-poller"]
                          ["texts"])
            self.assertIn("reaches the evaluation",
                          arias["trigger:staffing-runner"]
                          ["texts"])
            self.assertIn("reaches the listener",
                          arias["trigger:postgres-notify"]
                          ["texts"])
            self.assertIn("cannot fire",
                          arias["trigger:router-timers"]["texts"])
            self.assertIn("delivered to the holder",
                          arias["trigger:router-listen"]["texts"])
            # The flyout states the routing in words.
            text = page.evaluate("""() => {
              const g = document.querySelector(
                '[data-node="trigger:queue-poller"]');
              g.dispatchEvent(new MouseEvent('click',
                {bubbles: true}));
              return document.getElementById('nodepanel')
                .textContent;
            }""")
            self.assertIn(
                "Recorded in the journal; the GPU facts "
                "it reads also reach DepthDriver through the "
                "smoke-fallback hook.", text)
            page.evaluate("""() => {
              document.querySelector('.npanel-close')
                .dispatchEvent(new MouseEvent('click',
                  {bubbles: true}));
            }""")
            # The Triggers panel's cards state the routing
            # too (GR #1351: the view stands in its own
            # panel, opened by its widget).
            page.click(
              '#monitorwidgets .mwidget[data-panel="triggers"]')
            page.wait_for_timeout(700)
            routes = page.evaluate("""() => {
              const out = {};
              for (const sec of document.querySelectorAll(
                  '#triggerslot .trigger')) {
                const r = sec.querySelector('.troute');
                out[sec.querySelector('.tname').textContent] =
                  r ? r.textContent : '';
              }
              return out;
            }""")
            self.assertEqual(len(routes), census,
                             "every census trigger stands as a row")
            self.assertEqual(
                routes["GitHub webhook — GameRight"],
                "Delivered to the seat holding the work "
                "through the board-event router.")
            self.assertEqual(
                routes["Staffing runner"],
                "The staffing evaluation reads this cycle, "
                "and a wake it raises is a delivery row.")
            self.assertEqual(
                routes["Runtime poller"],
                "Recorded in the journal. It publishes the "
                "worker lifecycle here; it does not deliver "
                "to the evaluator.")
            self.assertEqual(
                routes["Script reader"],
                "Recorded in the journal. Staffing is "
                "computed from its events; the firing itself "
                "lands here.")
            self.assertEqual(
                routes["Staffing listener"],
                "Its wake is the act: the listener runs the "
                "staffing cycle in-process, not as a second "
                "component.")
            self.assertEqual(
                routes["Queue poller"],
                "Recorded in the journal; the GPU facts it "
                "reads also reach DepthDriver through the "
                "smoke-fallback hook.")
            self.assertEqual(
                routes["Board reconciler"],
                "Recorded in the journal: flags written into "
                "the journal are not posted on the face; a "
                "reconcile act still records on the board.")
            self.assertEqual(
                routes["Router timers"],
                "Cannot fire: the engine is built and no "
                "standing process runs it (#1204).")
            self.assertEqual(
                routes["Board-event router"],
                "Delivered to the seat holding the work: a "
                "board event reaches its holder's inbox as "
                "it lands; a pass that routes nothing fires "
                "nothing (#1498). A merge also wakes the "
                "staged successor's holder, addressed from "
                "the predecessor's staging record (#1503).")
            fit = self._fit_facts(page)
            self.assertLessEqual(fit["docW"], fit["winW"])
            self.assertLessEqual(fit["scrollW"], fit["clientW"])
            self.assertLessEqual(fit["scrollH"], fit["clientH"])
            self.assertEqual(fit["outside"], 0)
        finally:
            page.close()

    def test_the_graph_repositions_and_zooms(self):
        # The graph's navigation (GR #1239; the Author's
        # direction of 2026-12-18: "the ability to
        # reposition and zoom the graph area of the signal
        # page like can be done on the Theoviralogy
        # graph"): in a real browser at the Author's
        # target, the settled view stands as the fit deals
        # it; a drag repositions the scene by the drag's
        # own measure; the wheel zooms it about the
        # pointer; a tap — a press with no travel — leaves
        # the view exactly where it stood, so taps never
        # drift the scene; and the settings surface's
        # reset returns the settled view whole.
        import re
        holder = {"feed": live_shaped_feed()}
        page = self._open(holder, dsf=2)
        try:
            def view():
                raw = page.evaluate(
                    "document.getElementById('treefit')"
                    ".style.transform")
                m = re.match(
                    r"translate\((-?[\d.]+)px, (-?[\d.]+)px\) "
                    r"scale\(([\d.]+)\)", raw)
                return (float(m.group(1)), float(m.group(2)),
                        float(m.group(3)))
            settled = view()
            self.assertEqual(settled, (0.0, 0.0, 1.0))
            # A drag repositions by its own measure.
            page.mouse.move(180, 400)
            page.mouse.down()
            page.mouse.move(230, 445, steps=5)
            page.mouse.up()
            page.wait_for_timeout(300)
            moved = view()
            self.assertAlmostEqual(moved[0], 50.0, delta=1.0)
            self.assertAlmostEqual(moved[1], 45.0, delta=1.0)
            self.assertEqual(moved[2], 1.0)
            # The wheel zooms about the pointer.
            page.mouse.move(180, 400)
            page.mouse.wheel(0, -300)
            page.wait_for_timeout(300)
            zoomed = view()
            self.assertGreater(zoomed[2], 1.0)
            # A tap leaves the view exactly where it stood.
            before = view()
            page.mouse.move(60, 120)
            page.mouse.down()
            page.mouse.up()
            page.wait_for_timeout(300)
            self.assertEqual(view(), before)
            # The reset returns the settled view.
            page.click("#settingsbtn")
            page.wait_for_timeout(300)
            page.click("#resetview")
            page.wait_for_timeout(300)
            self.assertEqual(view(), settled)
        finally:
            page.close()

    def _stand_full_set(self, page):
        """Stand the whole layer set on an opened page.

        The Author's defaults (GR #1464) stand a fresh
        view down to the Orchestrator and the workers;
        a test whose subject is the full-set scene — a
        placement, a banding, a form — stands the layers
        up first, in the switches' own terms. The
        switches' wiring and the defaults are the layer
        test's own subject; this helper only deals the
        set those tests read.
        """
        page.evaluate("""() => {
          layerOn.triggers = true;
          layerOn.boards = true;
          layerOn.gpu = true;
          layerOn.holders = true;
          if (lastFeed) render(lastFeed);
        }""")
        page.wait_for_timeout(500)

    def _open_staged(self, holder):
        """Open the page against a feed endpoint that serves
        the sequence contract (#1223): the route answers the
        staged forms from the holder's events — the newest
        slice, the backfill stage below a seq, the delta after
        a cursor — recording every query it is asked, holding
        a wait answer briefly the way the endpoint's own wait
        stands, and holding a backfill answer long enough for
        the first paint to be read before the window stands
        whole."""
        import urllib.parse
        page = self._browser.new_page(
            viewport={"width": 360, "height": 800},
            device_scale_factor=2)
        page.route("**/*", lambda r: r.abort())

        def feed_route(route):
            url = route.request.url
            query = (url.split("?", 1)[1] if "?" in url else "")
            holder.setdefault("queries", []).append(query)
            q = urllib.parse.parse_qs(query)
            events = holder["feed"]["events"]

            def serve(picked):
                body = {
                    "envelope": "signaling-journal/1",
                    "served_at": holder["feed"]["served_at"],
                    "viewers": 1,
                    "latest": max(
                        (e["seq"] for e in events), default=0),
                    "events": picked,
                }
                route.fulfill(
                    status=200, content_type="application/json",
                    headers=CORS, body=json.dumps(body))

            if "from_seq" in q:
                if "wait" in q:
                    time.sleep(0.7)
                n = int(q["from_seq"][0])
                if holder.get("hole"):
                    # The cursor has fallen out of the
                    # window (GR #1511): the head moved and
                    # this answer carries nothing the page
                    # can apply. One hole, then the resync
                    # reads the slice.
                    holder["hole"] = False
                    body = {
                        "envelope": "signaling-journal/1",
                        "served_at": holder["feed"]["served_at"],
                        "viewers": 1,
                        "latest": n + 40,
                        "events": [],
                    }
                    route.fulfill(
                        status=200, content_type="application/json",
                        headers=CORS, body=json.dumps(body))
                    return
                serve([e for e in events if e["seq"] > n])
            elif "before_seq" in q:
                time.sleep(0.8)
                n = int(q["before_seq"][0])
                k = int(q["limit"][0])
                serve([e for e in events if e["seq"] < n][-k:])
            elif "limit" in q:
                serve(events[-int(q["limit"][0]):])
            else:
                serve(events)

        page.route("**/feed**", feed_route)
        page.route("https://api.github.com/**", lambda r: r.fulfill(
            status=200, content_type="application/json", body="{}"))
        page.set_content(self._html)
        return page

    def _open_state(self, holder):
        """Open the page against an endpoint that serves the
        state form (GR #1260): the route answers the state
        forms from the holder's journal through the host fold
        itself (_state_answer), recording every query it is
        asked; the feed route stands as a trap that records
        and refuses, so a page living the state life proves
        it by never asking the feed at all."""
        import urllib.parse
        page = self._browser.new_page(
            viewport={"width": 360, "height": 800},
            device_scale_factor=2)
        page.route("**/*", lambda r: r.abort())
        holder.setdefault("queries", [])
        holder.setdefault("feed_queries", [])

        def state_route(route):
            url = route.request.url
            query = url.split("?", 1)[1] if "?" in url else ""
            holder["queries"].append(query)
            if "wait=" in query:
                # A wait answer stands briefly, the way the
                # endpoint's own long-poll wait stands — an
                # instant answer would spin the page's gather
                # at a rate no live endpoint produces.
                time.sleep(0.7)
            answer = _state_answer(
                holder, urllib.parse.parse_qs(query))
            route.fulfill(status=200, content_type="application/json",
                          headers=CORS, body=json.dumps(answer))

        def feed_trap(route):
            holder["feed_queries"].append(route.request.url)
            route.fulfill(status=404, content_type="application/json",
                          headers=CORS, body="{}")

        page.route("**/state**", state_route)
        page.route("**/feed**", feed_trap)
        page.route("https://api.github.com/**", lambda r: r.fulfill(
            status=200, content_type="application/json", body="{}"))
        page.set_content(self._html)
        page.wait_for_selector("#tree [data-node]", timeout=15000)
        page.wait_for_timeout(700)
        return page

    def _open_prepared(self, holder):
        """Open the page against an endpoint that answers
        the state route with the prepared document (GR
        #1732): the feed route serves a journal whose fold
        disagrees with the document — the live-shaped feed
        stands many workers where the document stands
        three — so the panels' reading the document, never
        the fold, is the specimen. The state life rejects
        the document by its own shape check (it carries no
        signaling-state envelope) and the page lives the
        feed life for its scene, as it stands."""
        page = self._browser.new_page(
            viewport={"width": 360, "height": 800},
            device_scale_factor=2)
        page.route("**/*", lambda r: r.abort())

        def state_route(route):
            route.fulfill(status=200, content_type="application/json",
                          headers=CORS,
                          body=json.dumps(holder["prepared"]))

        def feed_route(route):
            route.fulfill(status=200, content_type="application/json",
                          headers=CORS,
                          body=json.dumps(holder["feed"]))

        page.route("**/state**", state_route)
        page.route("**/feed**", feed_route)
        page.route("https://api.github.com/**", lambda r: r.fulfill(
            status=200, content_type="application/json", body="{}"))
        page.set_content(self._html)
        page.wait_for_selector("#tilesslot .pwork li",
                               state="attached", timeout=15000)
        page.wait_for_timeout(700)
        return page

    def test_the_work_panel_binds_the_prepared_state(self):
        holder = {"feed": live_shaped_feed(),
                  "prepared": PREPARED_DOCUMENT}
        page = self._open_prepared(holder)
        try:
            # The widgets' counts are the prepared state's
            # own extents — three workers standing, six
            # issues open — never the fold's: the feed's
            # fold stands many more workers than three (the
            # GR #1704 specimen's form, on the prepared
            # path).
            self.assertEqual(page.evaluate(
                "document.querySelector("
                "'#monitorwidgets .mwidget[data-panel=\"work\"]"
                " .mwcount').textContent"), "3")
            self.assertEqual(page.evaluate(
                "document.querySelector("
                "'#monitorwidgets .mwidget[data-panel=\"board\"]"
                " .mwcount').textContent"), "6")
            page.click(
              '#monitorwidgets .mwidget[data-panel="work"]')
            page.wait_for_timeout(300)
            facts = page.evaluate("""() => {
              const slot = document.getElementById('tilesslot');
              return {
                text: slot.textContent,
                tiles: slot.querySelectorAll('.tile').length,
                desks: [...slot.querySelectorAll('.pdesk')]
                  .map(d => d.textContent),
                lines: [...slot.querySelectorAll('.pwork li')]
                  .map(li => li.textContent)
              };
            }""")
            # The fold-derived tiles do not stand; the
            # prepared form does, with its metrics in plain
            # words off the document's own extents.
            self.assertEqual(facts["tiles"], 0)
            for words in ("3 workers standing", "3 items claimed",
                          "6 open issues", "1 open pull request",
                          "1 on the channel", "1 queued",
                          "1 flag stop open"):
                self.assertIn(words, facts["text"])
            self.assertEqual(facts["desks"],
                             ["DepthDriver", "GameRight"])
            self.assertEqual(len(facts["lines"]), 3)
            joined = " ".join(facts["lines"])
            self.assertIn("gr-alpha-seat", joined)
            self.assertIn(
                "GameRight#9001 — The prepared page binds the state",
                joined)
            self.assertIn("gr-beta-seat", joined)
            self.assertIn("stopped on a flag (approval)", joined)
            self.assertIn("dd-alpha-seat", joined)
            self.assertIn(
                "DepthDriver#9001 — The acceptance leg's tenth run",
                joined)
            # The finished worker stands nowhere.
            self.assertNotIn("gr-done-seat", facts["text"])
            fit = self._fit_facts(page)
            self.assertLessEqual(fit["scrollW"], fit["clientW"])
            self.assertLessEqual(fit["scrollH"], fit["clientH"])
        finally:
            page.close()

    def test_the_board_binds_the_prepared_state(self):
        holder = {"feed": live_shaped_feed(),
                  "prepared": PREPARED_DOCUMENT}
        page = self._open_prepared(holder)
        try:
            page.click(
              '#monitorwidgets .mwidget[data-panel="board"]')
            page.wait_for_timeout(300)
            facts = page.evaluate("""() => {
              const slot = document.getElementById('boardslot');
              return {
                rowHidden: document.getElementById('boardrow')
                  .hidden,
                tabs: [...slot.querySelectorAll('.btabs button')]
                  .map(b => b.textContent),
                rows: [...slot.querySelectorAll('.btable tr')]
                  .filter(tr => tr.querySelector('td'))
                  .map(tr => [...tr.querySelectorAll('td')]
                    .map(td => td.textContent)),
                headers: [...slot.querySelectorAll('.btable th')]
                  .map(th => th.textContent)
              };
            }""")
            # The fold form's monitors row stands hidden;
            # the prepared tabs stand in its place.
            self.assertTrue(facts["rowHidden"])
            self.assertEqual(facts["tabs"],
                             ["Open issues", "Recently completed"])
            self.assertEqual(len(facts["rows"]), 6)
            numbers = sorted(r[1] for r in facts["rows"])
            self.assertEqual(numbers, ["#9001", "#9001", "#9002",
                                       "#9002", "#9003", "#9004"])
            holders = {r[1] + r[0]: r[4] for r in facts["rows"]}
            self.assertEqual(holders["#9001GameRight"],
                             "gr-alpha-seat")
            self.assertEqual(holders["#9003GameRight"], "—")
            # Filtering by repo narrows the drawing alone.
            page.select_option("#boardslot .bfilters select",
                               "ViraXVespa/DepthDriver")
            page.wait_for_timeout(300)
            rows = page.evaluate("""() => [...document
              .querySelectorAll('#boardslot .btable tr')]
              .map(tr => [...tr.querySelectorAll('td')]
                .map(td => td.textContent))
              .filter(cells => cells.length)""")
            self.assertEqual(len(rows), 2)
            self.assertTrue(all(r[0] == "DepthDriver" for r in rows))
            page.select_option("#boardslot .bfilters select", "")
            page.wait_for_timeout(300)
            # Filtering by milestone: the configuration the
            # rows carry — Signaling narrows to its four.
            page.select_option(
                "#boardslot .bfilters select >> nth=1", "Signaling")
            page.wait_for_timeout(300)
            count = page.evaluate(
                "document.querySelectorAll("
                "'#boardslot .btable td.bnum').length")
            self.assertEqual(count, 4)
            page.select_option(
                "#boardslot .bfilters select >> nth=1", "")
            page.wait_for_timeout(300)
            # A header tap sorts; a second tap reverses.
            # The board stands sorted by number ascending,
            # so the first tap on its header reverses it.
            page.click("#boardslot .btable th >> nth=1")
            page.wait_for_timeout(300)
            first = page.evaluate(
                "document.querySelector("
                "'#boardslot .btable td.bnum').textContent")
            self.assertEqual(first, "#9004")
            page.click("#boardslot .btable th >> nth=1")
            page.wait_for_timeout(300)
            first = page.evaluate(
                "document.querySelector("
                "'#boardslot .btable td.bnum').textContent")
            self.assertEqual(first, "#9001")
            # The completed tab binds the work_records
            # member the read layer now carries (GR #1786):
            # the finished Job stands as its row — worker,
            # item, desk and door as they stood, its finish
            # and outcome — and the tab's stated-absence
            # form stands nowhere.
            page.click("#boardslot .btabs button >> nth=1")
            page.wait_for_timeout(300)
            done = page.evaluate("""() => {
              const slot = document.getElementById('boardslot');
              return {
                text: slot.textContent,
                rows: [...slot.querySelectorAll('.btable tr')]
                  .filter(tr => tr.querySelector('td'))
                  .map(tr => [...tr.querySelectorAll('td')]
                    .map(td => td.textContent)),
                headers: [...slot.querySelectorAll('.btable th')]
                  .map(th => th.textContent)
              };
            }""")
            self.assertNotIn("no completed-work panel yet",
                             done["text"])
            self.assertEqual(done["headers"],
                             ["Worker", "Item", "Desk", "Door",
                              "Finished", "Outcome"])
            self.assertEqual(len(done["rows"]), 1)
            row = done["rows"][0]
            self.assertEqual(row[0], "gr-done-seat")
            self.assertEqual(
                row[1],
                "GameRight#9003 — The read layer carries no"
                " completed-work panel")
            self.assertEqual(row[2], "GameRight")
            self.assertEqual(row[3], "signal.page")
            self.assertNotEqual(row[4], "—")
            self.assertEqual(row[5], "finished")
            fit = self._fit_facts(page)
            self.assertLessEqual(fit["scrollW"], fit["clientW"])
            self.assertLessEqual(fit["scrollH"], fit["clientH"])
        finally:
            page.close()

    def _staged_document(self, triggers):
        """A staged domain document in the serve's current
        answer shape (GR #1860): the frozen prepared
        document's state with its triggers member replaced
        by the staged rows, and the answer's own members
        the serve now carries — served_at, viewers, and
        the series the truth pass bound (GR #1818). The
        frozen document predates the series member; the
        staged form completes it to the answer the serve
        stands on today, so the page renders the document
        whole."""
        import copy
        doc = copy.deepcopy(PREPARED_DOCUMENT)
        doc["state"]["triggers"] = triggers
        now = time.time()
        doc["served_at"] = now
        doc["viewers"] = 1
        doc["series"] = {"t0": (now - 600) * 1000,
                         "t1": now * 1000, "pts": []}
        return doc

    def _open_staged_document(self, holder, count):
        """Open the page against an endpoint that answers
        the state route with the staged domain document
        (GR #1860): the routes stand as _open_prepared's
        do, and the wait stands on the surface under test —
        the Triggers widget stating the staged table's
        extent — rather than on the Work panel's lines,
        whose first-render binding in the domain life is a
        separate standing matter (the prepared tests' wait
        stands on those lines, and in this life they bind
        only on a later render)."""
        page = self._browser.new_page(
            viewport={"width": 360, "height": 800},
            device_scale_factor=2)
        page.route("**/*", lambda r: r.abort())

        def state_route(route):
            route.fulfill(status=200,
                          content_type="application/json",
                          headers=CORS,
                          body=json.dumps(holder["prepared"]))

        def feed_route(route):
            route.fulfill(status=200,
                          content_type="application/json",
                          headers=CORS,
                          body=json.dumps(holder["feed"]))

        page.route("**/state**", state_route)
        page.route("**/feed**", feed_route)
        page.route("https://api.github.com/**", lambda r: r.fulfill(
            status=200, content_type="application/json",
            body="{}"))
        page.set_content(self._html)
        page.wait_for_function(
            """(n) => {
              const w = document.querySelector(
                '#monitorwidgets .mwidget'
                + '[data-panel="triggers"] .mwcount');
              return w && w.textContent === n;
            }""", arg=str(count), timeout=15000)
        return page

    def test_the_triggers_bind_the_prepared_state(self):
        # The triggers read the standing table (GR #1860):
        # a staged document whose triggers member holds one
        # row — size-sweep, its last firing failed, one
        # failed firing on its record — and the page states
        # that row: the widget's count is the table's
        # extent, the panel carries the row with its state
        # folded from its own marks, and no census name or
        # census prose stands anywhere in the panel (the
        # baked census's 31 journal-era entries stated 31
        # against the table's rows before the cure).
        from datetime import datetime, timezone

        def iso(seconds_ago):
            return datetime.fromtimestamp(
                time.time() - seconds_ago,
                timezone.utc).isoformat()

        doc = self._staged_document([
            {"config": {}, "failed_fires": 1, "id": 1,
             "last_fire_at": iso(120), "last_success_at": None,
             "name": "size-sweep"},
        ])
        holder = {"feed": live_shaped_feed(), "prepared": doc}
        page = self._open_staged_document(holder, 1)
        try:
            page.click(
              '#monitorwidgets .mwidget[data-panel="triggers"]')
            page.wait_for_selector("#triggerslot .trigger",
                                   state="attached",
                                   timeout=10000)
            facts = page.evaluate("""() => {
              const slot = document.getElementById('triggerslot');
              return {
                text: slot.textContent,
                rows: [...slot.querySelectorAll('.trigger')]
                  .map(sec => ({
                    name: sec.querySelector('.tname')
                      .textContent,
                    state: sec.querySelector('.tstate')
                      .textContent,
                    last: sec.querySelector('.tlast')
                      .textContent,
                    detail: sec.querySelector('.tdetail')
                      ? sec.querySelector('.tdetail')
                          .textContent
                      : ''
                  }))
              };
            }""")
            self.assertEqual(len(facts["rows"]), 1)
            row = facts["rows"][0]
            self.assertEqual(row["name"], "size-sweep")
            self.assertEqual(row["state"], "failed")
            self.assertIn("last firing", row["last"])
            self.assertEqual(row["detail"], "1 failed firing")
            self.assertNotIn("Queue poller", facts["text"])
            self.assertNotIn("reads the journal", facts["text"])
            fit = self._fit_facts(page)
            self.assertLessEqual(fit["scrollW"], fit["clientW"])
            self.assertLessEqual(fit["scrollH"], fit["clientH"])
        finally:
            page.close()

    def test_the_triggers_follow_the_tables_extent(self):
        # The second count (GR #1860's acceptance form): a
        # staged document whose table holds three rows — a
        # failed trigger, a standing one (a success after
        # its last failed firing), and one that has never
        # fired — renders the counter and the panel agreeing
        # with the table at three, each row's state folded
        # from its own marks, and the scene's trigger
        # points are the table's rows, no census point
        # standing beside them.
        from datetime import datetime, timezone

        def iso(seconds_ago):
            return datetime.fromtimestamp(
                time.time() - seconds_ago,
                timezone.utc).isoformat()

        doc = self._staged_document([
            {"config": {}, "failed_fires": 2, "id": 1,
             "last_fire_at": iso(120), "last_success_at": None,
             "name": "size-sweep"},
            {"config": {}, "failed_fires": 1, "id": 2,
             "last_fire_at": iso(600),
             "last_success_at": iso(300),
             "name": "board-reconciler"},
            {"config": {}, "failed_fires": 0, "id": 3,
             "last_fire_at": None, "last_success_at": None,
             "name": "wake-delivery"},
        ])
        holder = {"feed": live_shaped_feed(), "prepared": doc}
        page = self._open_staged_document(holder, 3)
        try:
            page.click(
              '#monitorwidgets .mwidget[data-panel="triggers"]')
            page.wait_for_selector("#triggerslot .trigger",
                                   state="attached",
                                   timeout=10000)
            rows = page.evaluate("""() => {
              return [...document.querySelectorAll(
                  '#triggerslot .trigger')].map(sec => ({
                name: sec.querySelector('.tname').textContent,
                state: sec.querySelector('.tstate').textContent,
                last: sec.querySelector('.tlast').textContent,
                detail: sec.querySelector('.tdetail')
                  ? sec.querySelector('.tdetail').textContent
                  : ''
              }));
            }""")
            self.assertEqual(
                [r["name"] for r in rows],
                ["size-sweep", "board-reconciler",
                 "wake-delivery"])
            self.assertEqual(rows[0]["state"], "failed")
            self.assertEqual(rows[0]["detail"],
                             "2 failed firings")
            self.assertEqual(rows[1]["state"], "standing")
            self.assertIn("last firing", rows[1]["last"])
            self.assertEqual(rows[1]["detail"],
                             "1 failed firing")
            self.assertEqual(rows[2]["state"], "never fired")
            self.assertEqual(rows[2]["last"],
                             "no firing recorded")
            self._stand_full_set(page)
            points = page.evaluate("""() => {
              const out = {};
              for (const g of document.querySelectorAll(
                  '#tree [data-node^="trigger:"]')) {
                out[g.getAttribute('data-node')] =
                  g.getAttribute('aria-label');
              }
              return out;
            }""")
            # A point's aria is its name and its state, in
            # the scene's word; a point with no firing
            # stands quiet by the scene's standing rule, and
            # its aria says so.
            self.assertEqual(points, {
                "trigger:size-sweep": "size-sweep — failed",
                "trigger:board-reconciler":
                    "board-reconciler — firing",
                "trigger:wake-delivery":
                    "wake-delivery — never fired — quiet",
            })
            fit = self._fit_facts(page)
            self.assertLessEqual(fit["scrollW"], fit["clientW"])
            self.assertLessEqual(fit["scrollH"], fit["clientH"])
        finally:
            page.close()

    def _scene_facts(self, page, flyouts=()) -> dict:
        facts = page.evaluate("""() => {
          const nodes = [...document.querySelectorAll(
            '#tree [data-node]')].map(g => ({
            id: g.getAttribute('data-node'),
            aria: g.getAttribute('aria-label'),
            phase: g.getAttribute('data-phase'),
            phaseSource: g.getAttribute('data-phase-source'),
            door: g.getAttribute('data-door'),
            cls: g.getAttribute('class'),
            texts: [...g.querySelectorAll('text')]
              .map(t => t.textContent)
          }));
          nodes.sort((a, b) => a.id < b.id ? -1 : 1);
          const monitors = [...document.querySelectorAll(
            '#monitorsrow .mstat')].map(s => ({
            name: s.querySelector('.mname').textContent,
            count: s.querySelector('.mcount').textContent }));
          const figures = [...document.querySelectorAll(
            '#figstrip .widget')].map(w =>
              w.querySelector('span').textContent + '=' +
              w.querySelector('b').textContent);
          const triggers = [...document.querySelectorAll(
            '#triggerslot .trigger')].map(s => ({
            name: s.querySelector('.tname').textContent,
            state: s.querySelector('.tstate').textContent,
            last: s.querySelector('.tlast').textContent }));
          return { nodes, monitors, figures, triggers,
            feedline: document.getElementById('feedline')
              .textContent };
        }""")
        panels = {}
        for node_id in flyouts:
            panels[node_id] = page.evaluate("""(id) => {
              const g = document.querySelector(
                '[data-node="' + id + '"]');
              if (!g) return null;
              g.dispatchEvent(new MouseEvent('click',
                {bubbles: true}));
              const p = document.getElementById('nodepanel');
              return p.hidden ? null : p.textContent;
            }""", node_id)
        facts["panels"] = panels
        return facts

    def _norm_facts(self, facts) -> str:
        import re
        text = json.dumps(facts, sort_keys=True)
        text = re.sub(r"served .*? CST", "served T", text)
        text = re.sub(r"\d+h \d+m|\d+d \d+h|\d+m|under a minute"
                      r"|just now", "T", text)
        return text

    def _fold_projection(self, page, events) -> dict:
        return page.evaluate("""(events) => {
          const f = fold(events);
          const items = {};
          for (const [k, i] of f.items) items[k] = {
            repo: i.repo, number: i.number, kind: i.kind,
            title: i.title, prState: i.prState, desk: i.desk,
            worker: i.worker, line: i.line,
            lineSource: i.lineSource,
            latest: i.latest ? i.latest.type : null,
            latestAt: i.latest
              ? tsMs(i.latest.occurred_at) : null,
            workLatest: i.workLatest ? i.workLatest.type : null };
          const workers = {};
          for (const [k, w] of f.workers) {
            const face = workerFace(w);
            workers[k] = {
              open: w.open, jobHolder: w.jobHolder,
              readonly: w.readonly,
              stale: w.stale, staleSince: w.staleSince,
              statedPhase: w.statedPhase,
              statedDoor: w.statedDoor, shade: w.shade,
              openItem: w.openItem ? w.openItem.key : null,
              last: w.last,
              lifecycles: Object.fromEntries(
                [...w.lifecycles].map(([lk, lc]) => [lk, {
                  last: lc.last, at: lc.at,
                  startedAt: lc.startedAt,
                  segmentAt: lc.segmentAt, phase: lc.phase,
                  door: lc.door, readonly: lc.readonly }])),
              items: w.items.map(i => i.key),
              face: { label: face.label, line: face.line,
                activity: face.activity, screen: face.screen,
                screenStatus: face.screenStatus,
                lastMove: face.lastMove },
              ref: workerRef(w), sortStart: workerSortStart(w),
              phase: workerPhase(w, f.items) };
          }
          const desks = {};
          for (const [k, d] of f.desks) desks[k] = {
            workers: d.workers.map(w => w.key), last: d.last };
          const jobs = {};
          for (const [k, j] of f.gpu.jobs) jobs[k] = {
            id: j.id, title: j.title, cls: j.cls,
            issue: j.issue, status: j.status,
            queuedAt: j.queuedAt, startedAt: j.startedAt,
            endedAt: j.endedAt, stagedNext: j.stagedNext,
            feederEntry: j.feederEntry };
          return { items, workers, desks, jobs,
            tenant: f.gpu.tenant ? f.gpu.tenant.id : null,
            staged: f.gpu.staged.map(j => j.id),
            rest: f.gpu.rest, held: f.gpu.held };
        }""", events)

    def test_the_first_paint_is_staged_and_the_window_backfills(self):
        holder = {"feed": staged_feed()}
        page = self._open_staged(holder)
        try:
            # The first paint stands from the newest slice: the
            # worker whose start stands in it is on the scene
            # while the backfill is still walking — the worker
            # whose start stands at the window's far end is
            # not yet there.
            page.wait_for_selector(
                '#tree [data-node="worker:GameRight|w-new"]',
                timeout=15000)
            self.assertIsNone(page.query_selector(
                '#tree [data-node="worker:GameRight|w-old"]'))
            # The backfill completes the window behind the
            # paint: the far worker stands without any
            # whole-window fetch ever being asked.
            page.wait_for_selector(
                '#tree [data-node="worker:GameRight|w-old"]',
                timeout=15000)
            queries = holder["queries"]
            self.assertTrue(queries[0].startswith("limit="))
            self.assertTrue(any(
                q.startswith("before_seq=") for q in queries))
            self.assertTrue(all(queries),
                            "a bare whole-window fetch was asked")
        finally:
            page.close()

    def test_a_delta_applies_to_the_standing_scene(self):
        holder = {"feed": staged_feed(small=True)}
        page = self._open_staged(holder)
        try:
            page.wait_for_selector(
                '#tree [data-node="worker:GameRight|w-first"]',
                timeout=15000)
            now = int(time.time())
            holder["feed"]["events"].extend([
                dict(_seq_event(
                    7, "worker started", now - 5,
                    worker="w-late", sub_contact="GameRight",
                    summary="worker started",
                    refs={"issue_ref": "GameRight#1222"})),
                dict(_seq_event(
                    8, "worker activity", now - 4,
                    worker="w-late", sub_contact="GameRight",
                    summary="Reading the derivation record",
                    refs={})),
            ])
            # The delta gather wakes on the append and applies
            # only what moved: the new worker stands on the
            # scene, and no request after the first ever asked
            # for the window again.
            page.wait_for_selector(
                '#tree [data-node="worker:GameRight|w-late"]',
                timeout=20000)
            asked = holder["queries"]
            self.assertTrue(asked[0].startswith("limit="))
            for q in asked[1:]:
                self.assertTrue(
                    q.startswith("from_seq=") or
                    q.startswith("before_seq="),
                    f"a non-delta request stood: {q!r}")
        finally:
            page.close()

    def test_the_derivations_read_the_workers_own_record(self):
        holder = {"feed": derivations_feed()}
        page = self._open(holder)
        try:
            def flyout(worker):
                return page.evaluate("""(worker) => {
                  const g = document.querySelector(
                    '[data-node="worker:GameRight|' + worker + '"]');
                  if (!g) return null;
                  g.dispatchEvent(new MouseEvent('click',
                    {bubbles: true}));
                  return document.getElementById(
                    'nodepanel').textContent;
                }""", worker)

            # The scaffolding is not a name (#1222): the card
            # heads with the work's title, and the template's
            # slot line stands nowhere on it.
            text = flyout("w-scaffold")
            self.assertIn(
                "The triggers are not represented in the main area",
                text)
            self.assertNotIn("TASK (under 120 chars)", text)
            # A turn-state is not an act: the card's Now line
            # reads the worker's last real act, and the
            # turn-state's name stands nowhere on the card.
            text = flyout("w-quietend")
            self.assertIn("Now: Completed: the real act", text)
            self.assertNotIn("nothing_to_do", text)
            # The movement lines name their subjects: the
            # worker's own last movement on its counts line,
            # the work's on the item's line — the worker moved
            # a minute ago; the work's newest event (another
            # worker's finish) stands two minutes back.
            text = flyout("w-mover")
            self.assertIn("last movement 1m ago", text)
            self.assertIn("its last movement 2m ago", text)
            # A duplicate started is a segment, not a restart:
            # the clock runs from the first start, and the
            # segment stands named beside the total (§6.8).
            text = flyout("w-dupe")
            self.assertIn("at work for 1h 0m", text)
            self.assertIn("this segment 59m", text)
            # The split forms close (#1222): a started with no
            # item ref and a finished carrying one are one
            # lifecycle — the worker stands nowhere, and the
            # named pair of the 16:02 witness (both started
            # forms, then the finish) stands nowhere either.
            for gone in ("w-split", "w-pair"):
                self.assertIsNone(page.query_selector(
                    f'#tree [data-node="worker:GameRight|{gone}"]'),
                    f"{gone} stands open over its finished event")
        finally:
            page.close()

    def test_state_and_event_folds_agree_view_by_view(self):
        # The parity gate (GR #1260, the build's acceptance
        # spine): the same fixture journal, lived two ways —
        # the legacy whole-feed life, the page folding the
        # events itself; and the state life, the host's fold
        # serving the record — and every rendered fact and
        # every fold fact must agree, view by view, on both
        # corpora. A future divergence between the two folds
        # fails here, loudly, instead of drifting.
        flyouts = ("worker:GameRight|w-alpha",
                   "worker:GameRight|w-beta", "gpu",
                   "trigger:warden")
        for builder in (parity_feed, parity_day_feed):
            feed = builder()
            served = _served_corpus(feed["events"])
            holder = {"feed": {**feed, "events": served}}
            legacy = self._open(holder)
            try:
                legacy_facts = self._scene_facts(legacy, flyouts)
                legacy_fold = self._fold_projection(
                    legacy, served)
            finally:
                legacy.close()
            state_holder = {"events": feed["events"],
                            "served_at": feed["served_at"]}
            state = self._open_state(state_holder)
            try:
                state_facts = self._scene_facts(state, flyouts)
            finally:
                state.close()
            self.assertEqual(
                self._norm_facts(legacy_facts),
                self._norm_facts(state_facts),
                f"the two lives render differently over "
                f"{builder.__name__}")
            self.assertEqual(
                legacy_fold, _record_projection(feed["events"]),
                f"the two folds disagree over {builder.__name__}")
            self.assertEqual(state_holder["feed_queries"], [])

    def test_the_worker_count_is_the_live_desk_open_set(self):
        # GR #1365's acceptance on the page itself: three
        # standings stand open over the specimen feed — a
        # live desk worker, a desk worker silent three
        # hours behind the head, and a machinery identity
        # whose standing comes only from a running queue
        # job. The Workers monitor reads the live desk
        # worker alone, in both lives: the planted job
        # holder changes no count, and the stale worker
        # stands in the graph aged, not counted as running.
        feed = stale_shaped_feed()
        served = _served_corpus(feed["events"])
        holder = {"feed": {**feed, "events": served}}
        page = self._open(holder, width=720, height=1600)
        try:
            self._assert_the_live_desk_open_set(page)
        finally:
            page.close()
        state_holder = {"events": feed["events"],
                        "served_at": feed["served_at"]}
        page = self._open_state(state_holder)
        try:
            self._assert_the_live_desk_open_set(page)
        finally:
            page.close()

    def _assert_the_live_desk_open_set(self, page):
        # The holder stands in the graph aged out of the
        # count: its layer stands up first (GR #1464 —
        # holders are off by default, and this read is of
        # the standing graph, not of the defaults).
        self._stand_full_set(page)
        facts = page.evaluate("""() => {
          const node = id => document.querySelector(
            '[data-node="' + id + '"]');
          const read = g => g ? {
            cls: g.getAttribute('class'),
            stale: g.getAttribute('data-stale'),
            aria: g.getAttribute('aria-label')
          } : null;
          const monitors = {};
          for (const s of document.querySelectorAll(
              '#monitorsrow .mstat')) {
            monitors[s.querySelector('.mname').textContent] =
              s.querySelector('.mcount').textContent;
          }
          return { monitors,
            stale: read(node('worker:GameRight|w-stale')),
            live: read(node('worker:GameRight|w-live')),
            holder: read(node('worker:DepthDriver|gpu-feeder')) };
        }""")
        self.assertEqual(facts["monitors"]["Workers"], "1")
        # The desks figure is the population (GR #1436):
        # the house's nine stand in the count, not the
        # feed's two desks with work in hand.
        self.assertEqual(facts["monitors"]["Desks"], "9")
        self.assertIsNotNone(facts["holder"])
        self.assertIsNotNone(facts["stale"])
        self.assertIn(" stale", " " + facts["stale"]["cls"])
        self.assertEqual(facts["stale"]["stale"], "1")
        self.assertTrue(
            facts["stale"]["aria"].endswith("— stale"),
            facts["stale"]["aria"])
        self.assertIsNotNone(facts["live"])
        self.assertNotIn(" stale", " " + facts["live"]["cls"])
        self.assertIsNone(facts["live"]["stale"])

    def test_the_monitors_read_the_served_counts(self):
        # GR #1478: the headline figures are the served
        # record's own counts, read — not a re-count over
        # the page's reconstruction of the subjects. The
        # specimen's state counts three desk workers over
        # two desks; the record the page holds carries a
        # gap — two of the three stand in the counts but
        # not in the subjects (the holder's gap), the
        # reconstruction class the Author's "down to two
        # workers" read stood in. The drawing shows the
        # gap honestly — one worker node stands — and the
        # monitors still read the state's figures, in the
        # bar's widgets and in the panel alike (GR #1351:
        # the Agents widget's face reads the Desks figure,
        # the Work widget reads the Workers figure): the
        # count is the state's count, by construction.
        feed = gap_shaped_feed()
        holder = {"events": feed["events"],
                  "served_at": feed["served_at"],
                  "gap_workers": ["GameRight|w-two",
                                  "DepthDriver|w-three"]}
        page = self._open_state(holder)
        try:
            facts = page.evaluate("""() => {
              const read = root => {
                const mon = {};
                for (const s of document.querySelectorAll(
                    root + ' .mstat')) {
                  mon[s.querySelector('.mname').textContent] =
                    s.querySelector('.mcount').textContent;
                }
                return mon;
              };
              const face = document.querySelector(
                '#monitorwidgets .mwidget[data-panel="agents"]');
              const work = document.querySelector(
                '#monitorwidgets .mwidget[data-panel="work"]');
              return {
                bar: {
                  [face.querySelector('.mwname').textContent]:
                    face.querySelector('.mwcount').textContent,
                  Workers: work.querySelector(
                    '.mwcount').textContent
                },
                row: read('#monitorsrow'),
                drawn: document.querySelectorAll(
                  '#tree [data-node^="worker:"]').length };
            }""")
            self.assertEqual(facts["drawn"], 1)
            self.assertEqual(facts["bar"]["Workers"], "3")
            # The served record's desk figure is the
            # population (GR #1436): the house's nine stand
            # in the count, not the feed's two active desks.
            self.assertEqual(facts["bar"]["Desks"], "9")
            self.assertEqual(facts["row"]["Workers"], "3")
            self.assertEqual(facts["row"]["Desks"], "9")
        finally:
            page.close()

    def test_the_state_life_asks_once_and_never_the_feed(self):
        feed = parity_feed()
        holder = {"events": feed["events"],
                  "served_at": feed["served_at"]}
        page = self._open_state(holder)
        # The scene assertions read the full set — the
        # channel's tenant among it — which the Author's
        # defaults (GR #1464) stand down on a fresh
        # view; the set is stood first. The ask sequence
        # below is the state life's own and stands
        # unaffected by the layers.
        self._stand_full_set(page)
        try:
            # The ask sequence stands as the state life
            # runs it (GR #1354): the bounded initial ask
            # first, the whole record behind the paint as
            # the next ask, patch asks after — and no feed
            # request ever made. The scene stands complete
            # from the answers — the worker whose start
            # stands at the window's far end included.
            self.assertEqual(holder["queries"][0], "initial=1")
            self.assertEqual(holder["queries"][1], "")
            self.assertIsNotNone(page.query_selector(
                '#tree [data-node="worker:GameRight|w-old"]'))
            self.assertIsNotNone(page.query_selector(
                '#tree [data-node^="gpu:gpu-tenant"]'))
            self.assertEqual(holder["feed_queries"], [])
            for q in holder["queries"][2:]:
                self.assertTrue(q.startswith("from_seq="),
                                f"a non-patch state ask stood: {q!r}")
        finally:
            page.close()

    def test_the_monitors_default_to_ten_minutes_and_expand(self):
        feed = parity_feed()
        holder = {"events": feed["events"],
                  "served_at": feed["served_at"]}
        page = self._open_state(holder)
        try:
            series = page.evaluate(
                "() => monitorSeries(null, lastFeed)")
            self.assertEqual(series["t1"] - series["t0"], 600000)
            self.assertEqual(len(series["pts"]), 41)
            # The expansion act reaches the standing window:
            # one on-demand answer, points only, and the
            # chart's span becomes the day. The acts are the
            # panel system's (GR #1351): the Agents widget
            # opens its panel, and the selected monitor's
            # own tap — the Desks monitor stands selected —
            # expands it.
            page.click(
              '#monitorwidgets .mwidget[data-panel="agents"]')
            page.wait_for_timeout(300)
            page.click('.monitor[data-monitor="desks"]')
            page.wait_for_function(
                "stateLong && stateLong.latest === stateCursor",
                timeout=15000)
            page.wait_for_timeout(700)
            series = page.evaluate(
                "() => monitorSeries(null, lastFeed)")
            self.assertEqual(series["t1"] - series["t0"],
                             24 * 3600 * 1000)
            self.assertEqual(len(series["pts"]), 97)
            self.assertTrue(any(
                q.startswith("series=long")
                for q in holder["queries"]))
        finally:
            page.close()

    def test_a_state_patch_moves_the_standing_scene(self):
        now = int(time.time())

        def ev(seq, type_, ago, **fields):
            base = {
                "event_id": f"patch-{seq}", "type": type_,
                "occurred_at": now - ago, "observed_at": now - ago,
                "provenance": "reported", "source_key": f"patch:{seq}",
                "source_hash": "",
                "ingress": "script-reader", "sub_contact": None,
                "worker": None, "refs": {}, "summary": type_,
                "repo": None, "seq": seq,
            }
            base.update(fields)
            return base

        holder = {
            "events": [
                ev(1, "worker started", 300, worker="w-first",
                   sub_contact="GameRight",
                   refs={"issue_ref": "GameRight#1260"},
                   summary="worker started"),
            ],
            "served_at": now,
        }
        page = self._open_state(holder)
        try:
            page.wait_for_selector(
                '#tree [data-node="worker:GameRight|w-first"]',
                timeout=15000)
            holder["events"].extend([
                ev(2, "worker finished", 20, worker="w-first",
                   sub_contact="GameRight",
                   refs={"issue_ref": "GameRight#1260"},
                   summary="worker finished"),
                ev(3, "worker started", 10, worker="w-late",
                   sub_contact="GameRight",
                   refs={"issue_ref": "GameRight#1261"},
                   summary="worker started"),
            ])
            # The patch gather applies what moved: the new
            # worker stands, the finished one dissolves, and
            # every ask after the bounded initial and the
            # whole record behind the paint is a patch ask
            # (the standing sequence, GR #1354).
            page.wait_for_selector(
                '#tree [data-node="worker:GameRight|w-late"]',
                timeout=20000)
            page.wait_for_function(
                "!document.querySelector("
                "'#tree [data-node=\"worker:GameRight|w-first\"]')",
                timeout=20000)
            self.assertEqual(holder["queries"][0], "initial=1")
            self.assertEqual(holder["queries"][1], "")
            for q in holder["queries"][2:]:
                self.assertTrue(q.startswith("from_seq="),
                                f"a non-patch state ask stood: {q!r}")
            self.assertEqual(holder["feed_queries"], [])
        finally:
            page.close()

    def test_detail_follows_the_zoom(self):
        # The level of detail reads the view whole (GR
        # #1344): the fit's scale and the reader's zoom
        # together. The door specimen's fit deepens past
        # the labels' band, so at rest the door labels
        # stand thinned; zooming in carries the effective
        # scale back over the band and the labels return —
        # and no node's place moves at either crossing,
        # in either direction: within a standing layer set
        # a zoom changes only the dress.
        page = self._open({"feed": door_tall_feed()}, dsf=2)
        try:
            rest = page.evaluate("""() => ({
              s: treeFit.s,
              doorLabels: document.querySelectorAll(
                '#tree text.doorlabel').length,
              places: [...nodeById.values()]
                .map(n => n.id + '@' + n.x + ',' + n.y).sort()
            })""")
            self.assertLess(rest["s"], 0.62,
                            "the specimen's fit deepens past "
                            "the labels' band")
            self.assertEqual(rest["doorLabels"], 0,
                             "the door labels stand thinned "
                             "at the fit's own scale")
            page.mouse.move(180, 300)
            for _ in range(40):
                page.mouse.wheel(0, -120)
                page.wait_for_timeout(60)
                eff = page.evaluate(
                    "() => treeFit.s * viewNav.k")
                if eff >= 0.66:
                    break
            page.wait_for_timeout(400)
            zoomed = page.evaluate("""() => ({
              s: treeFit.s, k: viewNav.k,
              doorLabels: document.querySelectorAll(
                '#tree text.doorlabel').length,
              places: [...nodeById.values()]
                .map(n => n.id + '@' + n.x + ',' + n.y).sort()
            })""")
            self.assertGreaterEqual(zoomed["s"] * zoomed["k"],
                                    0.62)
            self.assertEqual(zoomed["s"], rest["s"],
                             "the fit itself never moved")
            self.assertGreater(zoomed["doorLabels"], 0,
                               "the door labels stand again "
                               "at reading size")
            self.assertEqual(zoomed["places"], rest["places"],
                             "no place moved across the "
                             "tier crossing")
            for _ in range(60):
                page.mouse.wheel(0, 120)
                page.wait_for_timeout(60)
                eff = page.evaluate(
                    "() => treeFit.s * viewNav.k")
                if eff < 0.58:
                    break
            page.wait_for_timeout(400)
            back = page.evaluate("""() => ({
              doorLabels: document.querySelectorAll(
                '#tree text.doorlabel').length,
              places: [...nodeById.values()]
                .map(n => n.id + '@' + n.x + ',' + n.y).sort()
            })""")
            self.assertEqual(back["doorLabels"], 0,
                             "zooming back out sheds the "
                             "labels again")
            self.assertEqual(back["places"], rest["places"],
                             "and still no place has moved")
        finally:
            page.close()

    def test_the_layer_switches_redeal_the_scene(self):
        # The layer switches and their defaults (GR
        # #1344, the defaults re-ruled by GR #1464): a
        # fresh view stands the Orchestrator and the
        # workers alone — triggers, boards, the GPU chain
        # and job holders all off by default, the lanes
        # alone standing on. Each switch stands its class
        # and takes it away whole: the boards switch the
        # desk nodes (their workers re-dealing to the
        # root while boards stand down, their homed
        # points standing down with their home), the
        # triggers switch every point in every home, the
        # GPU chain's own switch the GPU block in series
        # with the lanes switch, and each return restores
        # the set it left. The header's counts never move:
        # a hidden class is hidden, not finished.
        now = int(time.time())
        feed = live_shaped_feed()
        feed["events"].extend([
            {"type": "trigger.fired", "occurred_at": now - 120,
             "provenance": "reported", "ingress": "queue-poller",
             "refs": {"trigger": "queue-poller",
                      "outcome": "delivered"},
             "summary": "Queue poller: the queue read landed."},
            {"type": "trigger.fired", "occurred_at": now - 600,
             "provenance": "reported", "ingress": "orchestrator",
             "refs": {"trigger": "board-reconciler",
                      "outcome": "refused",
                      "detail": "a board read was refused"},
             "summary": "Board reconciler: a board read was "
                        "refused."},
        ])
        feed["events"].sort(key=lambda e: e["occurred_at"])
        page = self._open({"feed": feed}, dsf=2)
        try:
            def scene():
                return page.evaluate("""() => {
                  const ids = [...document.querySelectorAll(
                    '#tree [data-node]')]
                    .map(g => g.getAttribute('data-node'));
                  const mon = {};
                  for (const s of document.querySelectorAll(
                      '#monitorsrow .mstat')) {
                    mon[s.querySelector('.mname').textContent] =
                      s.querySelector('.mcount').textContent;
                  }
                  const sw = {};
                  for (const id of ['trigswitch', 'laneswitch',
                      'boardswitch', 'gpuswitch',
                      'holderswitch']) {
                    sw[id] = document.getElementById(id)
                      .checked;
                  }
                  return { ids, mon, sw };
                }""")

            def fits():
                return self._fit_facts(page)

            def steady(s):
                self.assertEqual(s["mon"], base["mon"],
                                 "the counts never moved")
                self.assertEqual(fits()["outside"], 0,
                                 "the re-dealt scene still fits")

            base = scene()
            self.assertEqual(base["sw"], {
                "trigswitch": False, "laneswitch": True,
                "boardswitch": False, "gpuswitch": False,
                "holderswitch": False},
                "the defaults: every layer off but the lanes")
            self.assertTrue(any(
                i.startswith("worker:") for i in base["ids"]),
                "the workers stand in the fresh view")
            self.assertFalse(any(
                i.startswith("desk:") for i in base["ids"]),
                "no board stands in the fresh view")
            self.assertFalse(any(
                i.startswith("trigger:") for i in base["ids"]),
                "no trigger point stands in the fresh view")
            self.assertNotIn("gpu", base["ids"],
                             "the GPU chain stands down in "
                             "the fresh view")
            self.assertEqual(fits()["outside"], 0)
            page.click("#settingsbtn")
            page.wait_for_selector("#trigswitch", state="visible")
            page.check("#boardswitch")
            page.wait_for_timeout(500)
            s = scene()
            self.assertTrue(any(
                i.startswith("desk:") for i in s["ids"]),
                "boards on: the desk nodes stand")
            self.assertTrue(any(
                i.startswith("worker:") for i in s["ids"]),
                "the workers stand under their boards")
            steady(s)
            page.check("#trigswitch")
            page.wait_for_timeout(500)
            s = scene()
            self.assertTrue(any(
                i.startswith("trigger:webhook")
                for i in s["ids"]),
                "triggers on: the desk-homed points stand")
            self.assertTrue(any(
                i.startswith("trigger:router-")
                for i in s["ids"]),
                "triggers on: the root's chains stand")
            self.assertNotIn("trigger:queue-poller", s["ids"],
                             "the lane's point waits on its "
                             "home: the chain stands down")
            steady(s)
            page.check("#gpuswitch")
            page.wait_for_timeout(500)
            s = scene()
            self.assertIn("gpu", s["ids"],
                          "the GPU chain stands under both "
                          "its switches")
            self.assertTrue(any(
                i.startswith("gpu:") for i in s["ids"]),
                "the lane's work stands under its head")
            self.assertIn("trigger:queue-poller", s["ids"],
                          "the lane's point stands with "
                          "its home")
            steady(s)
            full = s
            page.uncheck("#boardswitch")
            page.wait_for_timeout(500)
            s = scene()
            self.assertFalse(any(
                i.startswith("desk:") for i in s["ids"]),
                "boards off: no desk node stands")
            self.assertFalse(any(
                i.startswith("trigger:webhook")
                for i in s["ids"]),
                "the desk-homed points stand down with "
                "their home")
            self.assertTrue(any(
                i.startswith("trigger:router-")
                for i in s["ids"]),
                "the root's chains stand on")
            self.assertIn("gpu", s["ids"],
                          "the GPU chain stands on")
            self.assertTrue(any(
                i.startswith("worker:") for i in s["ids"]),
                "the workers stand at the root")
            steady(s)
            page.uncheck("#trigswitch")
            page.wait_for_timeout(500)
            s = scene()
            self.assertFalse(any(
                i.startswith("trigger:") for i in s["ids"]),
                "triggers off: no point stands in any home")
            self.assertIn("gpu", s["ids"],
                          "the lane stands without its point")
            steady(s)
            page.uncheck("#laneswitch")
            page.wait_for_timeout(500)
            s = scene()
            self.assertNotIn("gpu", s["ids"],
                             "lanes off takes the chain with "
                             "it, its own switch standing on")
            self.assertFalse(any(
                i.startswith("gpu") for i in s["ids"]))
            steady(s)
            page.check("#trigswitch")
            page.check("#laneswitch")
            page.check("#boardswitch")
            page.wait_for_timeout(500)
            restored = scene()
            self.assertEqual(sorted(restored["ids"]),
                             sorted(full["ids"]),
                             "every switch back: the whole "
                             "set stands again")
            page.uncheck("#trigswitch")
            page.uncheck("#boardswitch")
            page.uncheck("#gpuswitch")
            page.wait_for_timeout(500)
            s = scene()
            self.assertEqual(sorted(s["ids"]),
                             sorted(base["ids"]),
                             "the switches returned: the "
                             "Author's default set stands")
        finally:
            page.close()

    def test_the_lane_stands_congruent(self):
        # The GPU lane's congruence (GR #1344): its head
        # takes the place-head form — a square, desk-sized,
        # in its own colour, its name centred beneath it —
        # and its standing work is arranged by the stacking
        # law in its standing order: the tenant first, then
        # the staged work in queue order, in the law's rows
        # for their count, centred on the lane's axis, at
        # the lane points' own step. At the desks' depth
        # the head stands alone, as a desk stands without
        # its workers.
        page = self._open({"feed": live_shaped_feed()}, dsf=2)
        try:
            self._stand_full_set(page)
            facts = page.evaluate("""() => {
              const head = nodeById.get('gpu');
              const headG = document.querySelector(
                '#tree [data-node="gpu"]');
              const shape = headG.querySelector('.shape');
              const name = [...headG.querySelectorAll('text')]
                .map(t => t.textContent);
              const pts = [];
              for (const n of nodeById.values()) {
                if (n.kind.indexOf('gpu-') === 0) {
                  pts.push({ kind: n.kind, x: n.x, y: n.y,
                    cell: n.stackCell || null });
                }
              }
              return { hx: head.x, hy: head.y,
                tag: shape.tagName,
                w: shape.getAttribute('width'),
                name, pts };
            }""")
            self.assertEqual(facts["tag"], "rect",
                             "the lane's head is a square, "
                             "not the retired diamond")
            self.assertEqual(facts["w"], "28")
            self.assertIn("GPU pipeline", facts["name"])
            pts = facts["pts"]
            self.assertEqual(len(pts), 4,
                             "tenant and three staged stand")
            self.assertEqual(pts[0]["kind"], "gpu-tenant")
            rows = {}
            for p in pts:
                self.assertEqual(p["cell"], "seq:gpu",
                                 "the lane's work is dealt "
                                 "by the stacking law")
                rows.setdefault(p["y"], []).append(p["x"])
            self.assertEqual(len(rows), 2,
                             "four points stack in the law's "
                             "two rows of two")
            for y, xs in rows.items():
                self.assertEqual(len(xs), 2)
                self.assertAlmostEqual(
                    sum(xs) / 2, facts["hx"], places=6,
                    msg="each row centres on the lane's axis")
                self.assertAlmostEqual(
                    abs(xs[0] - xs[1]), 128, places=6,
                    msg="the lane's rows step by the "
                        "points' label measure")
            ys = sorted(rows)
            # The vertical fill stretches every y alike, so
            # the pitches read as their ratio: the rows
            # pitch by the shared pitch (46) under the
            # head's drop by the desks' drop (100).
            self.assertAlmostEqual(
                (ys[1] - ys[0]) / (ys[0] - facts["hy"]),
                46 / 100, delta=0.01,
                msg="the rows pitch by the shared pitch "
                    "under the head's desk drop")
            page.evaluate("setDepth(2, false)")
            page.wait_for_timeout(500)
            shallow = page.evaluate("""() => ({
              head: !!nodeById.get('gpu'),
              pts: [...nodeById.values()].filter(
                n => n.kind.indexOf('gpu-') === 0).length
            })""")
            self.assertTrue(shallow["head"],
                            "the lane's head stands at the "
                            "desks' depth")
            self.assertEqual(shallow["pts"], 0,
                             "its work waits for the "
                             "workers' depth, as a desk's does")
        finally:
            page.close()

    def test_job_holders_draw_as_machinery(self):
        # GR #1408's specimen, composed by GR #1344: a job
        # holder draws as a diamond in its desk's colour —
        # machinery, not a seat — so the drawing's
        # worker-triangle count is the header's worker
        # count by construction, and the holder is named
        # as machinery in the legend and in its own card.
        # The holders layer (GR #1464): the holder stands
        # only under its own switch — a fresh view draws
        # no holder at all.
        page = self._open({"feed": stale_shaped_feed()}, dsf=2)
        try:
            absent = page.evaluate("""() => [...document
              .querySelectorAll('#tree [data-holder="1"]')]
              .length""")
            self.assertEqual(absent, 0,
                             "no holder stands in the fresh "
                             "view: the layer is off by "
                             "default")
            page.click("#settingsbtn")
            page.wait_for_selector("#holderswitch",
                                   state="visible")
            page.check("#holderswitch")
            page.wait_for_timeout(500)
            page.click("#settingsbtn")
            facts = page.evaluate("""() => {
              const out = { triangles: 0, diamonds: 0,
                holder: null, workers: null };
              for (const g of document.querySelectorAll(
                  '#tree [data-node^="worker:"]')) {
                const shape = g.querySelector('.shape');
                const pts = (shape.getAttribute('points') || '')
                  .trim().split(/\\s+/).length;
                if (pts === 3) out.triangles += 1;
                if (pts === 4) out.diamonds += 1;
                if (g.getAttribute('data-holder') === '1') {
                  out.holder = g.getAttribute('data-node');
                }
              }
              for (const s of document.querySelectorAll(
                  '#monitorsrow .mstat')) {
                if (s.querySelector('.mname').textContent ===
                    'Workers') {
                  out.workers = s.querySelector('.mcount')
                    .textContent;
                }
              }
              return out;
            }""")
            self.assertEqual(facts["holder"],
                             "worker:DepthDriver|gpu-feeder")
            self.assertEqual(facts["diamonds"], 1,
                             "the holder stands as a diamond")
            self.assertEqual(facts["triangles"], 2,
                             "the live seat and the stale "
                             "standing draw as triangles")
            facts2 = page.evaluate("""() => {
              document.getElementById('legendbtn').click();
              const legend = document.getElementById(
                'legendpop').textContent;
              const g = document.querySelector(
                '[data-node="worker:DepthDriver|gpu-feeder"]');
              g.dispatchEvent(new MouseEvent('click',
                { bubbles: true }));
              const p = document.getElementById('nodepanel');
              return { legend,
                panel: p.hidden ? '' : p.textContent,
                fig: p.querySelector('.fig').className };
            }""")
            self.assertIn("Job holder", facts2["legend"],
                          "the legend names the form")
            self.assertIn("job holder", facts2["panel"],
                          "the holder's card names it "
                          "machinery")
            self.assertIn("diamond", facts2["fig"],
                          "the card's figure is the diamond")
            self.assertEqual(facts["workers"], "1",
                             "the header counts the live "
                             "seat alone — the stale standing "
                             "and the holder are not seats "
                             "at work")
        finally:
            page.close()

    def test_readonly_workers_draw_hollow(self):
        # GR #1455's acceptance on the page itself, in
        # both lives: a read-only worker and a write
        # worker stand side by side — the marked worker
        # hollow, marked on its node, named in the legend
        # and in its own card; the unmarked worker filled
        # as a write worker stands. The distinction holds
        # at the standing depth levels wherever the
        # worker forms themselves hold.
        feed = readonly_shaped_feed()
        served = _served_corpus(feed["events"])
        holder = {"feed": {**feed, "events": served}}
        page = self._open(holder)
        try:
            self._assert_the_readonly_pair(page)
        finally:
            page.close()
        state_holder = {"events": feed["events"],
                        "served_at": feed["served_at"]}
        page = self._open_state(state_holder)
        try:
            self._assert_the_readonly_pair(page)
        finally:
            page.close()

    def _assert_the_readonly_pair(self, page):
        def scene():
            return page.evaluate("""() => {
              const node = id => document.querySelector(
                '[data-node="' + id + '"]');
              const read = g => {
                if (!g) return null;
                const shape = g.querySelector('.shape');
                return {
                  cls: g.getAttribute('class'),
                  ro: g.getAttribute('data-readonly'),
                  aria: g.getAttribute('aria-label'),
                  fill: shape ? shape.getAttribute('fill')
                              : null,
                  stroke: shape ? shape.getAttribute('stroke')
                                : null };
              };
              return {
                audit: read(node('worker:GameRight|w-audit')),
                build: read(node('worker:GameRight|w-build')) };
            }""")

        facts = scene()
        self.assertIsNotNone(facts["audit"])
        self.assertIsNotNone(facts["build"])
        self.assertEqual(facts["audit"]["ro"], "1")
        self.assertIn(" readonly", " " + facts["audit"]["cls"])
        self.assertEqual(facts["audit"]["fill"], "none",
                         "the read-only worker fills in")
        self.assertTrue(facts["audit"]["stroke"],
                        "the hollow form carries no outline")
        self.assertTrue(
            facts["audit"]["aria"].endswith("— read-only"),
            facts["audit"]["aria"])
        self.assertIsNone(facts["build"]["ro"])
        self.assertNotEqual(facts["build"]["fill"], "none",
                            "the write worker draws hollow")
        named = page.evaluate("""() => {
          document.getElementById('legendbtn').click();
          const legend = document.getElementById(
            'legendpop').textContent;
          const g = document.querySelector(
            '[data-node="worker:GameRight|w-audit"]');
          g.dispatchEvent(new MouseEvent('click',
            { bubbles: true }));
          const p = document.getElementById('nodepanel');
          return { legend,
            panel: p.hidden ? '' : p.textContent,
            fig: p.querySelector('.fig').className };
        }""")
        self.assertIn("Read-only worker", named["legend"],
                      "the legend names the form")
        self.assertIn("read-only worker", named["panel"],
                      "the card names the standing")
        self.assertIn("hollow", named["fig"],
                      "the card's figure is the hollow form")
        # The standing depth levels: wherever the worker
        # forms themselves stand, the distinction stands
        # with them — the form rides the shape, which no
        # depth thins.
        for depth in ("2", "1"):
            page.evaluate(
                """d => {
                  const b = document.querySelector(
                    '#settingspanel [data-depth="' + d + '"]');
                  if (b) b.click();
                }""", depth)
            page.wait_for_timeout(400)
            facts = scene()
            if facts["audit"] is not None:
                self.assertEqual(facts["audit"]["ro"], "1")
                self.assertEqual(facts["audit"]["fill"], "none",
                                 f"depth {depth} fills the "
                                 "read-only form in")
            if facts["build"] is not None:
                self.assertIsNone(facts["build"]["ro"])
                self.assertNotEqual(facts["build"]["fill"],
                                    "none")

    def test_the_orchestrator_draws_as_a_circle(self):
        # The Orchestrator's own form (GR #1344): the
        # circle its table has always denominated — the
        # root's shape in the scene is a circle, and its
        # card's figure with it, distinct from every
        # desk's square at a glance.
        page = self._open({"feed": live_shaped_feed()}, dsf=2)
        try:
            self._stand_full_set(page)
            facts = page.evaluate("""() => {
              const root = document.querySelector(
                '#tree [data-node="root"] .shape');
              const desk = document.querySelector(
                '#tree [data-node^="desk:"] .shape');
              const g = document.querySelector(
                '#tree [data-node="root"]');
              g.dispatchEvent(new MouseEvent('click',
                { bubbles: true }));
              const p = document.getElementById('nodepanel');
              return { rootTag: root.tagName,
                deskTag: desk.tagName,
                fig: p.querySelector('.fig').className };
            }""")
            self.assertEqual(facts["rootTag"], "circle")
            self.assertEqual(facts["deskTag"], "rect")
            self.assertIn("circle", facts["fig"])
        finally:
            page.close()

    def test_the_view_scope_narrows_the_drawing(self):
        # GR #1323's scope, honored by GR #1344: the state
        # answers carry a view scope naming one desk, and
        # the drawing stands that desk alone — the other
        # desk does not stand in the scene, in the counts,
        # or in the tiles — while the frame stands whole:
        # the Orchestrator and the lane are the house's,
        # not a desk's.
        now = int(time.time())

        def ev(seq, type_, ago, **fields):
            base = {
                "event_id": f"scope-{seq}",
                "type": type_,
                "occurred_at": now - ago,
                "observed_at": now - ago,
                "provenance": "reported",
                "source_key": f"scope:{seq}",
                "source_hash": "",
                "ingress": "script-reader",
                "sub_contact": None,
                "worker": None,
                "refs": {},
                "summary": type_,
                "repo": None,
                "seq": seq,
            }
            base.update(fields)
            return base

        holder = {"events": [
            ev(1, "worker started", 900, worker="w-scope-gr",
               sub_contact="GameRight",
               refs={"issue_ref": "GameRight#1323"},
               summary="worker started"),
            ev(2, "worker started", 800, worker="w-scope-dd",
               sub_contact="DepthDriver",
               refs={"issue_ref": "DepthDriver#1323"},
               summary="worker started"),
            ev(3, "gpu.job_started", 700, worker="gpu-feeder",
               sub_contact="DepthDriver",
               refs={"job_id": "job-scope"},
               summary="gpu.job_started"),
        ], "served_at": now, "view_scope": ["GameRight"]}
        page = self._open_state(holder)
        try:
            self._stand_full_set(page)
            facts = page.evaluate("""() => {
              const ids = [...document.querySelectorAll(
                '#tree [data-node]')]
                .map(g => g.getAttribute('data-node'));
              const mon = {};
              for (const s of document.querySelectorAll(
                  '#monitorsrow .mstat')) {
                mon[s.querySelector('.mname').textContent] =
                  s.querySelector('.mcount').textContent;
              }
              return { ids, mon };
            }""")
            self.assertIn("desk:GameRight", facts["ids"])
            self.assertNotIn("desk:DepthDriver", facts["ids"],
                             "the unnamed desk does not stand")
            self.assertFalse(any(
                i.startswith("worker:DepthDriver")
                for i in facts["ids"]),
                "its workers go with it")
            self.assertTrue(any(
                i.startswith("worker:GameRight")
                for i in facts["ids"]))
            self.assertIn("root", facts["ids"],
                          "the frame is not desk-scoped")
            self.assertIn("gpu", facts["ids"],
                          "the house's lane stands as it "
                          "stands")
            self.assertEqual(facts["mon"]["Desks"], "1",
                             "the named desk alone stands "
                             "in the count")
            self.assertEqual(facts["mon"]["Workers"], "1",
                             "the named desk's worker alone")
        finally:
            page.close()

    def test_a_firing_travels_to_its_consumer(self):
        # The flow layer (GR #1345, stage 4 of #1336): a
        # trigger's firing travels from its point to the
        # point its routing names — a fresh Postgres notice
        # flies to the staffing listener point it wakes,
        # and the listener takes the flowed form as it
        # lands. The travel is the page's default state
        # since the split (GR #1494): a fresh load, no
        # switch touched, flows it. Stilled by the switch's
        # one act nothing travels, and the same firing
        # reads from the points' states alone: both ends
        # stand flowed. The first render flows nothing —
        # standing state is not an update.
        def firing_feed():
            return live_shaped_feed()

        def fresh_firing(now):
            return {
                "type": "trigger.fired", "event_id": "flow-fire-1",
                "occurred_at": now, "provenance": "reported",
                "ingress": "postgres",
                "refs": {"trigger": "postgres-notify",
                         "outcome": "delivered"},
                "summary": "Postgres notices: a journal entry "
                           "raised its notice."}

        def flow_facts(page) -> dict:
            return page.evaluate("""() => {
              const g = id => document.querySelector(
                '#tree [data-node="' + id + '"]');
              const pulses = [...document.querySelectorAll(
                '#tree .flowpulse')].map(d => d.className);
              const rings = document.querySelectorAll(
                '#tree .flowring').length;
              const flowed = id => {
                const n = g(id);
                return n ? n.classList.contains('flowed')
                  : null;
              };
              return { pulses, rings,
                notify: flowed('trigger:postgres-notify'),
                listener: flowed('trigger:staffing-listener') };
            }""")

        holder = {"feed": firing_feed()}
        page = self._open(holder)
        try:
            self._stand_full_set(page)
            facts = flow_facts(page)
            self.assertEqual(facts["pulses"], [],
                             "the first render flows nothing")
            self.assertFalse(facts["listener"])
            # The default load: the fresh firing travels,
            # no switch touched.
            now = int(time.time())
            feed = firing_feed()
            feed["events"].append(fresh_firing(now))
            feed["events"].sort(key=lambda e: e["occurred_at"])
            feed["served_at"] = now
            holder["feed"] = feed
            page.evaluate("load()")
            page.wait_for_function(
                "document.querySelectorAll("
                "'#tree .flowpulse').length === 1",
                timeout=15000)
            facts = flow_facts(page)
            self.assertEqual(facts["pulses"], ["flowpulse firing"])
            page.wait_for_function(
                "document.querySelector("
                "'#tree [data-node=\"trigger:staffing-listener\"]')"
                ".classList.contains('flowed')",
                timeout=15000)
            facts = flow_facts(page)
            self.assertTrue(facts["listener"],
                            "the consumer stands flowed as "
                            "the firing lands")
            # The mark is state the render re-applies: a
            # further render inside the hold does not wipe
            # it — the state life rebuilds the scene as
            # patches land, and the form must stand for its
            # hold there too.
            page.evaluate("load()")
            facts = flow_facts(page)
            self.assertTrue(facts["listener"],
                            "the flowed form survives a "
                            "re-render inside its hold")
        finally:
            page.close()

        # Stilled by the switch's one act: no pulse
        # stands, and the firing reads from the points'
        # states alone.
        holder = {"feed": firing_feed()}
        page = self._open(holder)
        try:
            self._stand_full_set(page)
            page.click("#settingsbtn")
            page.uncheck("#animswitch")
            now = int(time.time())
            feed = firing_feed()
            feed["events"].append(fresh_firing(now))
            feed["events"].sort(key=lambda e: e["occurred_at"])
            feed["served_at"] = now
            holder["feed"] = feed
            page.evaluate("load()")
            page.wait_for_function(
                "document.querySelector("
                "'#tree [data-node=\"trigger:staffing-listener\"]')"
                ".classList.contains('flowed')",
                timeout=15000)
            facts = flow_facts(page)
            self.assertEqual(facts["pulses"], [],
                             "stilled, nothing travels")
            self.assertTrue(facts["notify"],
                            "the firing point stands flowed")
            self.assertTrue(facts["listener"],
                            "the consumer stands flowed")
        finally:
            page.close()

    def test_a_merge_travels_from_the_webhook_to_its_worker(self):
        # The flow layer's merge act (GR #1345): a PR's
        # merge travels from the repo's webhook point to
        # the worker holding the PR, in the scene's merged
        # colour, and the worker takes the flowed-merge
        # form as it lands — the item closing in the scene.
        def merge_feed():
            now = int(time.time())
            events = [
                _worker("GameRight", "w-merge", "GameRight#1200",
                        now - 900),
                {"type": "pr opened", "occurred_at": now - 600,
                 "repo": "ViraXVespa/GameRight",
                 "worker": "w-merge",
                 "refs": {"pr": 1450},
                 "summary": "ViraXVespa/GameRight#1450 PR "
                            "opened: The flow specimen (#1200)"},
            ]
            events.sort(key=lambda e: e["occurred_at"])
            return {"events": events, "served_at": now,
                    "viewers": 1}

        holder = {"feed": merge_feed()}
        page = self._open(holder)
        try:
            page.click("#settingsbtn")
            page.check("#animswitch")
            now = int(time.time())
            feed = merge_feed()
            feed["events"].append({
                "type": "pr merged", "event_id": "flow-merge-1",
                "occurred_at": now,
                "repo": "ViraXVespa/GameRight",
                "refs": {"pr": 1450},
                "summary": "ViraXVespa/GameRight#1450 PR "
                           "merged: The flow specimen (#1200)"})
            feed["events"].sort(key=lambda e: e["occurred_at"])
            feed["served_at"] = now
            holder["feed"] = feed
            page.evaluate("load()")
            page.wait_for_function(
                "document.querySelectorAll("
                "'#tree .flowpulse.merge').length === 1",
                timeout=15000)
            page.wait_for_function(
                "document.querySelector("
                "'#tree [data-node=\"worker:GameRight|w-merge\"]')"
                ".classList.contains('flowed-merge')",
                timeout=15000)
            facts = page.evaluate("""() => {
              const g = document.querySelector(
                '#tree [data-node="worker:GameRight|w-merge"]');
              const halo = g.querySelector('.halo');
              return { stroke: getComputedStyle(halo).stroke,
                flowed: g.classList.contains('flowed') };
            }""")
            self.assertTrue(facts["flowed"],
                            "the worker stands flowed as the "
                            "merge lands")
        finally:
            page.close()

    def test_an_assignment_travels_from_the_assigner(self):
        # The flow layer's assignment act (GR #1345): the
        # shadow's computation travels from the assigner
        # point to the worker the freed seat stands as, in
        # the triggers' own hue, and the worker takes the
        # flowed-assignment form as it lands.
        def assign_feed():
            now = int(time.time())
            events = [
                _worker("GameRight", "w-seat", "GameRight#1201",
                        now - 900),
            ]
            return {"events": events, "served_at": now,
                    "viewers": 1}

        holder = {"feed": assign_feed()}
        page = self._open(holder)
        try:
            self._stand_full_set(page)
            page.click("#settingsbtn")
            page.check("#animswitch")
            now = int(time.time())
            feed = assign_feed()
            feed["events"].append({
                "type": "assignment.shadow",
                "event_id": "flow-assign-1",
                "occurred_at": now, "provenance": "derived",
                "ingress": "assigner",
                "sub_contact": "GameRight",
                "repo": "ViraXVespa/GameRight",
                "refs": {"form": "computed",
                         "landing_issue": 1199,
                         "landing_worker": "w-seat",
                         "assigned": 1202,
                         "desk": "GameRight"},
                "summary": "Shadow assignment for the landing "
                           "of GameRight#1199: the freed seat "
                           "would take GameRight#1202."})
            feed["events"].sort(key=lambda e: e["occurred_at"])
            feed["served_at"] = now
            holder["feed"] = feed
            page.evaluate("load()")
            page.wait_for_function(
                "document.querySelectorAll("
                "'#tree .flowpulse.assignment').length === 1",
                timeout=15000)
            page.wait_for_function(
                "document.querySelector("
                "'#tree [data-node=\"worker:GameRight|w-seat\"]')"
                ".classList.contains('flowed-assignment')",
                timeout=15000)
        finally:
            page.close()

    def test_an_unusable_patch_resyncs_from_a_first_slice(self):
        # GR #1511: a patch the cursor can no longer use
        # is not applied. The page asks for a fresh first
        # slice, and until that answer is current the face
        # says reconnecting — never quiet, never live.
        feed = parity_feed()
        holder = {"events": feed["events"],
                  "served_at": feed["served_at"]}
        page = self._open_state(holder)
        try:
            self.assertEqual(holder["queries"][0], "initial=1")
            holder["force_reset"] = True
            page.wait_for_function(
                """() => livenessLog.indexOf('Reconnecting') >= 0
                   && document.getElementById('feedline')
                        .textContent.indexOf('Quiet') === 0
                   && document.getElementById('feedline')
                        .textContent.indexOf('gap 0') >= 0""",
                timeout=20000)
            self.assertGreaterEqual(
                holder["queries"].count("initial=1"), 2)
            self.assertEqual(holder["feed_queries"], [])
            text = page.evaluate(
                "() => document.getElementById('feedline')"
                ".textContent")
            self.assertNotIn("Behind", text)
            self.assertNotIn("live from the journal", text)
            cls = page.evaluate(
                "() => document.getElementById('statusdot')"
                ".className")
            self.assertIn("live", cls)
            self.assertNotIn("stale", cls)
        finally:
            page.close()

    def test_a_feed_hole_resyncs_from_a_first_slice(self):
        # The feed life's hole (GR #1511): an empty delta
        # past the cursor is not a cursor advance. The
        # page takes a fresh first slice.
        holder = {"feed": staged_feed(small=True), "hole": True}
        page = self._open_staged(holder)
        try:
            page.wait_for_function(
                """() => livenessLog.indexOf('Reconnecting') >= 0
                   && document.getElementById('feedline')
                        .textContent.indexOf('gap 0') >= 0""",
                timeout=20000)
            limits = [q for q in holder["queries"]
                      if q.startswith("limit=")]
            self.assertGreaterEqual(len(limits), 2)
            text = page.evaluate(
                "() => document.getElementById('feedline')"
                ".textContent")
            self.assertTrue(text.startswith("Quiet"), text)
            self.assertNotIn("Behind", text)
        finally:
            page.close()

    def test_a_background_tab_reestablishes_its_pull(self):
        # Returning to the foreground (GR #1511) starts a
        # pull again. No manual reload.
        feed = parity_feed()
        holder = {"events": feed["events"],
                  "served_at": feed["served_at"]}
        page = self._open_state(holder)
        try:
            before = len(holder["queries"])
            page.evaluate("""() => {
              Object.defineProperty(document, 'hidden', {
                configurable: true,
                get() { return window.__tabHidden === true; }
              });
              window.__tabHidden = true;
              document.dispatchEvent(new Event('visibilitychange'));
              window.__tabHidden = false;
              document.dispatchEvent(new Event('visibilitychange'));
            }""")
            page.wait_for_function(
                "() => livenessLog.indexOf('Reconnecting') >= 0",
                timeout=15000)
            self.assertGreater(len(holder["queries"]), before)
            page.wait_for_function(
                """() => document.getElementById('feedline')
                     .textContent.indexOf('Quiet') === 0""",
                timeout=15000)
        finally:
            page.close()

    def test_the_face_names_the_quiet_and_the_gap(self):
        # GR #1493: a consumed journal reads quiet with the
        # last firing's time and a zero gap. A gap is a
        # fault and never reads as quiet. The dot stays
        # one circle; colour carries the state (GR #1513).
        feed = parity_feed()
        holder = {"events": feed["events"],
                  "served_at": feed["served_at"]}
        page = self._open_state(holder, )
        try:
            behind = page.evaluate("""() => {
              journalMark = consumedSeq + 4;
              render(lastFeed);
              const dot = document.getElementById('statusdot');
              return {
                text: document.getElementById('feedline').textContent,
                cls: dot.className
              };
            }""")
            self.assertIn("Behind", behind["text"])
            self.assertIn("gap 4", behind["text"])
            self.assertIn("last firing", behind["text"])
            self.assertNotIn("Quiet", behind["text"])
            self.assertIn("behind", behind["cls"])
            quiet = page.evaluate("""() => {
              journalMark = consumedSeq;
              render(lastFeed);
              const dot = document.getElementById('statusdot');
              const shapes = {};
              for (const state of ['live', 'stale', 'down', 'behind']) {
                dot.className = 'statusdot ' + state;
                const s = getComputedStyle(dot);
                shapes[state] = { w: s.width, h: s.height,
                  r: s.borderRadius };
              }
              dot.className = 'statusdot live';
              return {
                text: document.getElementById('feedline').textContent,
                shapes
              };
            }""")
            self.assertTrue(quiet["text"].startswith("Quiet"),
                            quiet["text"])
            self.assertIn("gap 0", quiet["text"])
            self.assertIn("last firing", quiet["text"])
            self.assertNotIn("Behind", quiet["text"])
            live = quiet["shapes"]["live"]
            self.assertEqual(live["w"], live["h"])
            for state, box in quiet["shapes"].items():
                self.assertEqual(box["w"], live["w"], state)
                self.assertEqual(box["h"], live["h"], state)
                self.assertEqual(box["r"], live["r"], state)
        finally:
            page.close()

    def test_the_status_dot_holds_one_shape(self):
        # GR #1513 at the phone size (720x1600 device px):
        # live, stale, down, and behind are one circle.
        holder = {"feed": directed_feed()}
        page = self._open(holder, width=360, height=800, dsf=2)
        try:
            shapes = page.evaluate("""() => {
              const dot = document.getElementById('statusdot');
              const out = {};
              for (const state of ['', 'live', 'stale', 'down', 'behind']) {
                dot.className = 'statusdot' + (state ? ' ' + state : '');
                const s = getComputedStyle(dot);
                out[state || 'empty'] = { w: s.width, h: s.height,
                  r: s.borderRadius };
              }
              return out;
            }""")
            base = shapes["live"]
            self.assertEqual(base["w"], base["h"])
            for state, box in shapes.items():
                self.assertEqual(box["w"], base["w"], state)
                self.assertEqual(box["h"], base["h"], state)
                self.assertEqual(box["r"], base["r"], state)
        finally:
            page.close()

    def test_the_settings_glyph_is_a_gear(self):
        # GR #1352 at 720x1600 device px: the control reads
        # as settings — a gear, teeth and a ring — and
        # still opens the settings surface.
        holder = {"feed": directed_feed()}
        page = self._open(holder, width=360, height=800, dsf=2)
        try:
            glyph = page.evaluate("""() => {
              const b = document.getElementById('settingsbtn');
              const path = b.querySelector('path');
              return {
                circles: b.querySelectorAll('circle').length,
                rule: path.getAttribute('fill-rule'),
                d: path.getAttribute('d'),
                label: b.getAttribute('aria-label')
              };
            }""")
            self.assertEqual(glyph["circles"], 0)
            self.assertEqual(glyph["rule"], "evenodd")
            self.assertNotIn("M12 3.2", glyph["d"])
            self.assertEqual(glyph["label"], "Settings")
            page.click("#settingsbtn")
            self.assertFalse(page.evaluate(
                "() => document.getElementById('settingspanel').hidden"))
        finally:
            page.close()

    def test_settings_keep_the_authors_choice(self):
        # GR #1495 at 720x1600 device px. A first view
        # writes nothing and stands the shipped defaults.
        # A later view stands the choices, and no control
        # appears, disappears, or changes form.
        holder = {"feed": directed_feed()}
        page = self._open(holder, width=360, height=800, dsf=2,
                          url="http://signaling.test/")
        try:
            def census():
                return page.evaluate("""() => {
                  const ids = ['animswitch', 'trigswitch',
                    'laneswitch', 'boardswitch', 'gpuswitch',
                    'holderswitch', 'resetview'];
                  const depth = [...document.querySelectorAll(
                    '.depthbar button')].filter(b =>
                      b.classList.contains('on'))
                      .map(b => b.dataset.depth);
                  return {
                    stored: localStorage.getItem(
                      'signal-page-settings'),
                    animChecked: document.getElementById(
                      'animswitch').checked,
                    animOn, flowOn,
                    depth,
                    triggers: document.getElementById(
                      'trigswitch').checked,
                    lanes: document.getElementById(
                      'laneswitch').checked,
                    boards: document.getElementById(
                      'boardswitch').checked,
                    gpu: document.getElementById(
                      'gpuswitch').checked,
                    holders: document.getElementById(
                      'holderswitch').checked,
                    ids: ids.map(id => !!document.getElementById(id)),
                    rows: document.querySelectorAll(
                      '#settingspanel .setrow').length
                  };
                }""")

            first = census()
            self.assertIsNone(first["stored"])
            self.assertTrue(first["animChecked"])
            self.assertTrue(first["flowOn"])
            self.assertFalse(first["animOn"])
            self.assertEqual(first["depth"], ["3"])
            self.assertFalse(first["triggers"])
            self.assertTrue(first["lanes"])
            self.assertFalse(first["boards"])
            self.assertFalse(first["gpu"])
            self.assertFalse(first["holders"])
            self.assertEqual(first["ids"], [True] * 7)
            page.click("#settingsbtn")
            page.uncheck("#animswitch")
            page.uncheck("#laneswitch")
            page.check("#boardswitch")
            page.click('.depthbar button[data-depth="1"]')
            page.reload()
            page.wait_for_selector("#tree [data-node]", timeout=15000)
            page.wait_for_timeout(700)
            again = census()
            self.assertIsNotNone(again["stored"])
            stored = json.loads(again["stored"])
            self.assertEqual(set(stored), {
                "anim", "depth", "triggers", "lanes",
                "boards", "gpu", "holders"})
            self.assertFalse(again["animChecked"])
            self.assertFalse(again["animOn"])
            self.assertFalse(again["flowOn"])
            self.assertEqual(again["depth"], ["1"])
            self.assertFalse(again["lanes"])
            self.assertTrue(again["boards"])
            self.assertFalse(again["triggers"])
            self.assertFalse(again["gpu"])
            self.assertFalse(again["holders"])
            self.assertEqual(again["ids"], first["ids"])
            self.assertEqual(again["rows"], first["rows"])
        finally:
            page.close()

    def test_quiet_boards_and_triggers_dim_and_return(self):
        # GR #1470 at 720x1600 device px. An inactive board
        # and a quiet trigger take the stale desk's dim
        # form. A staged work item and a staged firing
        # stand the node full and redraw its connection.
        now = int(time.time())
        holder = {"feed": {"events": [
            _worker("GameRight", "w-busy", "GameRight#1470",
                    now - 30),
            {"type": "trigger.fired", "event_id": "warden-old",
             "occurred_at": now - 8000, "ingress": "warden",
             "refs": {"trigger": "warden", "outcome": "delivered"},
             "summary": "warden fired"}],
            "served_at": now, "viewers": 1}}
        page = self._open(holder, width=360, height=800, dsf=2)
        try:
            self._stand_full_set(page)

            def quiet_facts():
                return page.evaluate("""() => {
                  const read = id => {
                    const g = document.querySelector(
                      '[data-node="' + id + '"]');
                    if (!g) return null;
                    return { quiet: g.getAttribute('data-quiet'),
                      stale: g.classList.contains('stale') };
                  };
                  const edge = id => {
                    const e = document.getElementById(id);
                    return e ? e.getAttribute('class') : null;
                  };
                  return {
                    marketing: read('desk:Marketing'),
                    game: read('desk:GameRight'),
                    warden: read('trigger:warden'),
                    marketingEdge: edge('edge-desk-Marketing'),
                    wardenEdge: edge('edge-trigger-warden')
                  };
                }""")

            before = quiet_facts()
            self.assertEqual(before["marketing"]["quiet"], "1")
            self.assertTrue(before["marketing"]["stale"])
            self.assertIsNone(before["game"]["quiet"])
            self.assertFalse(before["game"]["stale"])
            self.assertEqual(before["warden"]["quiet"], "1")
            self.assertIn("quiet", before["marketingEdge"])
            self.assertIn("quiet", before["wardenEdge"])
            holder["feed"] = {"events": [
                _worker("GameRight", "w-busy", "GameRight#1470",
                        now - 30),
                _worker("Marketing", "w-back", "GameRight#1470",
                        now),
                {"type": "trigger.fired", "event_id": "warden-old",
                 "occurred_at": now - 8000, "ingress": "warden",
                 "refs": {"trigger": "warden",
                          "outcome": "delivered"},
                 "summary": "warden fired"},
                {"type": "trigger.fired", "event_id": "warden-new",
                 "occurred_at": now, "ingress": "warden",
                 "refs": {"trigger": "warden",
                          "outcome": "delivered"},
                 "summary": "warden fired again"}],
                "served_at": now, "viewers": 1}
            page.evaluate("load()")
            page.wait_for_function(
                """() => {
                  const g = document.querySelector(
                    '[data-node="desk:Marketing"]');
                  return g && !g.getAttribute('data-quiet');
                }""",
                timeout=15000)
            after = quiet_facts()
            self.assertIsNone(after["marketing"]["quiet"])
            self.assertFalse(after["marketing"]["stale"])
            self.assertIsNone(after["warden"]["quiet"])
            self.assertNotIn("quiet", after["marketingEdge"])
            self.assertNotIn("quiet", after["wardenEdge"])
            self.assertIsNotNone(page.query_selector(
                '#tree [data-node="desk:Marketing"]'))
            self.assertIsNotNone(page.query_selector(
                '#tree [data-node="trigger:warden"]'))
        finally:
            page.close()

    def test_a_facepalm_renders_only_while_livestream_is_on(self):
        # GR #1488: livestream mode carries the marker as
        # part of that mode. No trigger node stands for it.
        now = int(time.time())
        feed = directed_feed()
        feed["events"] = [
            e for e in feed["events"]
            if e["type"] != "principal.directed"]
        feed["events"].append({
            "type": "principal.facepalm", "event_id": "fp-old",
            "occurred_at": now - 120, "sub_contact": "GameRight",
            "refs": {"chat": "chat-gr", "message": "msg-old",
                     "form": "reaction"},
            "summary": "The Author facepalm in GameRight"})
        holder = {"feed": feed}
        page = self._open(holder, url="http://signaling.test/")
        try:
            page.evaluate("() => { liveOn = true; liveSince = 0; }")
            fresh = {
                "type": "principal.facepalm", "event_id": "fp-fresh",
                "occurred_at": now, "sub_contact": "GameRight",
                "refs": {"chat": "chat-gr", "message": "msg-fresh",
                         "form": "reaction"},
                "summary": "The Author facepalm in GameRight"}
            feed["events"].append(fresh)
            feed["served_at"] = now
            holder["feed"] = feed
            page.evaluate("load()")
            page.wait_for_selector("#tree .traveler.facepalm",
                                   timeout=15000)
            facts = page.evaluate("""() => ({
              facepalms: document.querySelectorAll(
                '#tree .traveler.facepalm').length,
              trigger: document.querySelector(
                '[data-node="trigger:author-facepalm"]')
            })""")
            self.assertEqual(facts["facepalms"], 1)
            self.assertIsNone(facts["trigger"])
        finally:
            page.close()


if __name__ == "__main__":
    unittest.main()
