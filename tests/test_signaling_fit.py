"""The signaling page's fit, proven by a script (#951).

The Author's finding of 2026-12-17 — "You had to scroll to
see this but somehow didn't figure out that's unacceptable."
— is answered by the fit: the whole tree (the Orchestrator,
the desks in a row, each desk's workers stacked down its own
column, the GPU branch) stands on the screen at once, scaled
by a view transform, and the tree region never scrolls in
either direction. That promise is proven here by rendering
the generated page in a real browser at a phone's size
(360x740) against a live-shaped set — several desks, a tall
column, the GPU branch standing — and asserting the
rendered facts:

- the tree region's scroll size does not exceed its client
  size in either axis (test_tree_region_never_scrolls_at_
  phone_size) — a future form that quietly reintroduces
  scrolling fails this suite instead of reaching the Author;
- every node's rendered box stands inside the tree region;
- the fit engages on the tall set (its scale is below 1)
  and recomputes smaller when the set grows, and again when
  the viewport changes — the places never move, the view
  transform does;
- the moves stand above the tree (the re-derived order);
- the flyout opens at its node under the fitted coordinates
  and stays inside the viewport;
- the GUIP phase bands order a desk's column in the loop's
  order — a stated phase and a derived one standing in the
  same band, a later band below an earlier whatever the
  start order was — and the flyout names each worker's
  phase with the kind of read it is, stated or derived
  (issue #1079);
- the controls stand in the bottom strip's dock, under the
  monitors, and work from there — the depth bar changes
  the depth, the toggle stills the motion — while the
  header carries neither and the fit still holds (issue
  #1080: everything except the main panel inside the
  bottom UI controls, the Author's spec);
- the current-work panel lists the open set in its plain
  lines — a lined worker by its own line, a line-less
  worker by the reference its record carries, a finished
  worker nowhere — each entry naming its desk and phase
  (issue #1081);
- the movement figures state the journal's own rates
  exactly, over the stated window: the last hour's
  counts where the hour moved, the last day's rates where
  it did not, and no figures at all over an empty journal
  (issue #1081);
- the door bands group a desk's workers by their standing
  door — composing with the phase bands (door first, phase
  distance within the door's band), a door-less worker
  ungrouped after the named doors, each desk's doors its
  own — under a label standing at the band's head, and the
  flyout names a grouped worker's door; under a deep fit
  the labels thin in the fit's order while the banding and
  every place stand (issue #1162).
- livestream mode stands off by default, and a direction
  recorded before the switch is thrown is never
  retro-shown; a direction recorded after it stands in
  the moves in its own mark, its meta naming who was
  directed and at what — and the fit still holds with the
  mode on (issue #1082).
- the derived phase reads the worker's own movement: a
  silent worker with its own movements past its start
  stands implement, one that has only started stands
  gather, and one whose issue carries a standing PR
  stands prove — all derived, none stated, none
  Understand (issue #1178);
- a worker's tag is the bare #NNNN or stands empty: a
  labelled worker's tag is its number alone, and a
  worker whose record carries no reference shows the
  gap as a gap, never a title fragment in the tag's
  place; and one feeder entry standing on two of the
  queue's surfaces folds into one job — one tenant, no
  staged twin, one entry in the current-work list
  (issue #1179).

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
            door: str | None = None) -> dict:
    e = {"type": "worker started", "occurred_at": at,
         "sub_contact": desk, "worker": wid, "refs": {"issue_ref": ref}}
    if line:
        e["line"] = line
        e["line_source"] = "authored"
    if phase:
        e["phase"] = phase
    if door:
        e["door"] = door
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


def directed_feed() -> dict:
    """One standing worker, and one direction already in
    the journal (#1082): the Author directed the GameRight
    desk at this very work two minutes ago — recorded
    before any viewing, while the mode stands off, so it
    stands nowhere on the page, and throwing the switch
    does not retro-show it."""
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
    """Hand-counted movement inside the last hour (#1081):
    2 issues opened, 1 PR opened, 1 PR merged, 3 workers
    started, 1 worker finished — the figures read the hour,
    exactly."""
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

    def _open(self, feed_holder: dict, width: int = 360, height: int = 740):
        page = self._browser.new_page(viewport={"width": width,
                                                 "height": height})
        page.route("**/*", lambda r: r.abort())

        def feed_route(route):
            route.fulfill(status=200, content_type="application/json",
                          headers=CORS,
                          body=json.dumps(feed_holder["feed"]))

        def github_route(route):
            route.fulfill(status=200, content_type="application/json",
                          headers=CORS, body="{}")

        page.route("**/feed", feed_route)
        page.route("https://api.github.com/**", github_route)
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
          const moves = document.getElementById('moves-wrap');
          return {
            scrollW: box.scrollWidth, clientW: box.clientWidth,
            scrollH: box.scrollHeight, clientH: box.clientHeight,
            scale: treeFit.s, nodes: nodes.length, outside,
            movesAboveTree: moves.hidden ||
              moves.getBoundingClientRect().bottom <= br.top + 1.5
          };
        }""")

    def test_tree_region_never_scrolls_at_phone_size(self):
        holder = {"feed": live_shaped_feed()}
        page = self._open(holder)
        try:
            facts = self._fit_facts(page)
            self.assertGreaterEqual(facts["nodes"], 25)
            self.assertLessEqual(facts["scrollW"], facts["clientW"])
            self.assertLessEqual(facts["scrollH"], facts["clientH"])
            self.assertEqual(facts["outside"], 0)
            self.assertLess(facts["scale"], 1)
            self.assertTrue(facts["movesAboveTree"])
        finally:
            page.close()

    def test_fit_recomputes_on_a_set_change(self):
        holder = {"feed": live_shaped_feed(tall=14)}
        page = self._open(holder)
        try:
            first = self._fit_facts(page)
            holder["feed"] = live_shaped_feed(tall=24)
            page.set_content(self._html)
            page.wait_for_function(
                "document.querySelectorAll('#tree [data-node]')"
                ".length >= 38", timeout=15000)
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

    def test_phase_bands_order_the_column(self):
        holder = {"feed": phase_shaped_feed()}
        page = self._open(holder)
        try:
            facts = page.evaluate("""() => {
              const out = {};
              for (const id of ["w-silent", "w-gather", "w-prove"]) {
                const g = document.querySelector(
                  '[data-node="worker:GameRight|' + id + '"]');
                out[id] = {
                  top: g.getBoundingClientRect().top,
                  phase: g.getAttribute("data-phase"),
                  source: g.getAttribute("data-phase-source")
                };
              }
              return out;
            }""")
            # The bands stand in the loop's order down the
            # column: both gather workers (one stated, one
            # derived) above the prove worker, though the
            # prove worker started first and the gather worker
            # last — within the band, start order holds.
            self.assertLess(facts["w-silent"]["top"], facts["w-gather"]["top"])
            self.assertLess(facts["w-gather"]["top"], facts["w-prove"]["top"])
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

    def test_a_feeder_pair_stands_once(self):
        holder = {"feed": feeder_pair_feed()}
        page = self._open(holder)
        try:
            facts = page.evaluate("""() => {
              const title = "DD #2340 corpus v2 re-standing";
              const rows = [...document.querySelectorAll(
                '#working li')].map(li => li.textContent);
              const titled = [...document.querySelectorAll(
                '#tree [data-node]')].filter(n =>
                  n.textContent.includes(title));
              return {
                rows,
                refRows: rows.filter(r =>
                  r.includes("DepthDriver #2340")),
                titleRows: rows.filter(r => r.includes(title)),
                titled: titled.map(n =>
                  n.getAttribute('data-node')),
                tenants: document.querySelectorAll(
                  '[data-node^="gpu:gpu-tenant"]').length,
                staged: document.querySelectorAll(
                  '[data-node^="gpu:gpu-staged"]').length,
                jobWorker: !!document.querySelector(
                  '[data-node="worker:DepthDriver HQ|gpu-feeder"]'),
                seatWorker: !!document.querySelector(
                  '[data-node="worker:DepthDriver HQ|hq-seat"]')
              };
            }""")
            # One feeder entry is one work (#1179): the
            # feeder's read and the poller's catch-up fold
            # into a single job — the lane's tenant, with no
            # staged twin of itself behind it — and the
            # current-work list carries the work once, in
            # its standing form (the reference its record
            # carries), under the one worker the merged
            # record names; the work's full title stands
            # only on the tenant's node.
            self.assertEqual(len(facts["rows"]), 1)
            self.assertEqual(len(facts["refRows"]), 1)
            self.assertEqual(facts["titleRows"], [])
            self.assertEqual(facts["tenants"], 1)
            self.assertEqual(facts["staged"], 0)
            self.assertEqual(len(facts["titled"]), 1)
            self.assertTrue(facts["jobWorker"])
            self.assertFalse(facts["seatWorker"])
        finally:
            page.close()

    def test_door_bands_group_the_column_door_first(self):
        holder = {"feed": door_shaped_feed()}
        page = self._open(holder)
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
            # together at the column's head — its gather
            # above its prove, the phase composing inside
            # the door's band — then the family's worker,
            # then the door-less worker, though it started
            # last and reads gather: no door, no band.
            self.assertLess(w["GameRight|w-chain-b"]["top"],
                            w["GameRight|w-chain-a"]["top"])
            self.assertLess(w["GameRight|w-chain-a"]["top"],
                            w["GameRight|w-signal-a"]["top"])
            self.assertLess(w["GameRight|w-signal-a"]["top"],
                            w["GameRight|w-loose"]["top"])
            self.assertEqual(w["GameRight|w-chain-a"]["door"],
                             "the rename chain")
            self.assertEqual(w["GameRight|w-chain-a"]["phase"], "prove")
            self.assertEqual(w["GameRight|w-signal-a"]["door"],
                             "the signal family")
            self.assertIsNone(w["GameRight|w-loose"]["door"])
            # One label per door, each centred over the
            # column and standing above its band's first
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
            facts = page.evaluate("""() => {
              const facts = { workers: {} };
              for (const id of ["GameRight|w-chain-b",
                                "GameRight|w-chain-a",
                                "GameRight|w-signal-a",
                                "DepthDriver HQ|w-dd-chain"]) {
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
            # desk's column, its centre a column away from
            # GameRight's workers, while GameRight's column
            # keeps its door-first order around it.
            self.assertEqual(w["DepthDriver HQ|w-dd-chain"]["door"],
                             "the rename chain")
            self.assertGreater(
                abs(w["DepthDriver HQ|w-dd-chain"]["cx"] -
                    w["GameRight|w-chain-b"]["cx"]), 30)
            self.assertLess(w["GameRight|w-chain-b"]["top"],
                            w["GameRight|w-chain-a"]["top"])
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
              const head = document.querySelector('.sig-head');
              const dock = document.querySelector('.stripdock');
              const strip = document.getElementById('strip');
              const bar = dock.querySelector('.controlbar');
              const before = {
                inHeader: !!head.querySelector('.controlbar'),
                inDock: !!bar,
                underStrip: !!bar &&
                  strip.getBoundingClientRect().bottom <=
                    bar.getBoundingClientRect().bottom + 1.5 &&
                  bar.getBoundingClientRect().top >=
                    strip.getBoundingClientRect().top - 1.5,
                dockBottom: dock.getBoundingClientRect().bottom,
                depth: document.getElementById('main').className
              };
              dock.querySelector('[data-depth="1"]').click();
              const afterDepth =
                document.getElementById('main').className;
              const anim = document.getElementById('animtoggle');
              anim.click();
              return { ...before, afterDepth,
                noanim: document.body.classList.contains('noanim'),
                animText: anim.textContent };
            }""")
            # The controls stand in the dock, not the header,
            # under the monitors row, with the dock standing
            # at the viewport's bottom — and they work from
            # there: the depth bar re-depths the scene, the
            # toggle stills it.
            self.assertFalse(facts["inHeader"])
            self.assertTrue(facts["inDock"])
            self.assertTrue(facts["underStrip"])
            self.assertLessEqual(facts["dockBottom"], 740 + 1.5)
            self.assertIn("depth-3", facts["depth"])
            self.assertIn("depth-1", facts["afterDepth"])
            self.assertTrue(facts["noanim"])
            self.assertEqual(facts["animText"], "Animations: off")
            # And the fit still holds with the controls in
            # the dock: the tree region does not scroll and
            # every node stands inside it.
            fit = self._fit_facts(page)
            self.assertLessEqual(fit["scrollW"], fit["clientW"])
            self.assertLessEqual(fit["scrollH"], fit["clientH"])
            self.assertEqual(fit["outside"], 0)
        finally:
            page.close()

    def test_livestream_mode_carries_direction_live_only(self):
        holder = {"feed": directed_feed()}
        page = self._open(holder)
        try:
            def moves_facts() -> dict:
                return page.evaluate("""() => {
                  const items = [...document.querySelectorAll('#moves li')];
                  const live = document.getElementById('livetoggle');
                  return {
                    texts: items.map(li => li.textContent),
                    directions: items.filter(li =>
                      li.classList.contains('direction')).length,
                    liveText: live.textContent,
                    livePressed: live.getAttribute('aria-pressed')
                  };
                }""")

            # Off by default, her switch alone: the switch
            # stands off, and the direction the journal
            # already carries stands nowhere — though the
            # worker's own line stands in the moves as ever.
            facts = moves_facts()
            self.assertEqual(facts["liveText"], "Livestream: off")
            self.assertEqual(facts["livePressed"], "false")
            self.assertEqual(facts["directions"], 0)
            self.assertFalse(
                any("rename chain" in t for t in facts["texts"]))
            # Throwing the switch turns the mode on — and
            # the direction recorded before the throw is not
            # retro-shown: the mode is a livestream, not an
            # archive.
            page.evaluate(
                "document.getElementById('livetoggle').click()")
            facts = moves_facts()
            self.assertEqual(facts["liveText"], "Livestream: on")
            self.assertEqual(facts["livePressed"], "true")
            self.assertEqual(facts["directions"], 0)
            # A direction recorded after the throw stands in
            # the moves on the next read: its own mark, its
            # authored summary as its line, its meta naming
            # who was directed and at what. (The beat between
            # the throw and the record is the record's own:
            # the journal stamps whole seconds, the switch
            # stamps its moment finer, and a direction is
            # live only from the throw onward.)
            page.wait_for_timeout(1200)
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
            page.wait_for_function(
                "document.querySelectorAll('#moves li.direction')"
                ".length === 1", timeout=15000)
            facts = moves_facts()
            self.assertEqual(facts["directions"], 1)
            carried = [t for t in facts["texts"]
                       if "Pause the sweep work" in t]
            self.assertEqual(len(carried), 1)
            self.assertIn("Author's direction", carried[0])
            self.assertIn(
                "The Author directed GameRight desk at GameRight#1082",
                carried[0])
            # And the fit still holds with the mode on: the
            # tree region does not scroll and every node
            # stands inside it.
            fit = self._fit_facts(page)
            self.assertLessEqual(fit["scrollW"], fit["clientW"])
            self.assertLessEqual(fit["scrollH"], fit["clientH"])
            self.assertEqual(fit["outside"], 0)
        finally:
            page.close()

    def test_the_flyout_anchors_under_the_fit(self):
        holder = {"feed": live_shaped_feed()}
        page = self._open(holder)
        try:
            facts = page.evaluate("""() => {
              const g = document.querySelector(
                '[data-node="worker:DepthDriver HQ|dd-w14"]');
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
            self.assertLessEqual(facts["panelBottom"], 740)
            # The panel stands beside the node it was tapped
            # on, under the fitted coordinates — not at the
            # page's origin or its unfitted place.
            self.assertLess(
                abs(facts["panelLeft"] - facts["nodeCx"]), 200)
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

    def test_the_current_work_panel_lists_the_open_set(self):
        holder = {"feed": working_shaped_feed()}
        page = self._open(holder)
        try:
            facts = page.evaluate("""() => {
              const rows = [...document.querySelectorAll(
                '#working li')].map(li => li.textContent);
              return {
                hidden: document.getElementById('working-wrap')
                  .hidden,
                rows,
                doneNode: !!document.querySelector(
                  '[data-node="worker:GameRight|w-done"]')
              };
            }""")
            # The panel stands, listing the open set only:
            # the lined worker by its own line, the line-less
            # worker by the reference its record carries, each
            # entry naming its desk and phase — and the
            # finished worker nowhere, neither in the list
            # nor on the tree.
            self.assertFalse(facts["hidden"])
            self.assertEqual(len(facts["rows"]), 2)
            lined = [r for r in facts["rows"]
                     if "Building the current-work view" in r]
            self.assertEqual(len(lined), 1)
            self.assertIn("GameRight desk", lined[0])
            self.assertIn("Prove", lined[0])
            plain = [r for r in facts["rows"]
                     if "DepthDriver #2401" in r]
            self.assertEqual(len(plain), 1)
            self.assertIn("DepthDriver HQ", plain[0])
            self.assertIn("Gather", plain[0])
            self.assertFalse(any("#1079" in r for r in facts["rows"]))
            self.assertFalse(facts["doneNode"])
            # And the fit still holds with the panel standing:
            # the tree region does not scroll and every node
            # stands inside it.
            fit = self._fit_facts(page)
            self.assertLessEqual(fit["scrollW"], fit["clientW"])
            self.assertLessEqual(fit["scrollH"], fit["clientH"])
            self.assertEqual(fit["outside"], 0)
        finally:
            page.close()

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
            viewport={"width": 360, "height": 740})
        page.route("**/*", lambda r: r.abort())

        def feed_route(route):
            route.fulfill(status=200, content_type="application/json",
                          headers=CORS,
                          body=json.dumps(holder["feed"]))

        page.route("**/feed", feed_route)
        page.set_content(self._html)
        try:
            page.wait_for_function(
                "document.getElementById('feedline').textContent"
                ".indexOf('empty') >= 0", timeout=15000)
            facts = page.evaluate("""() => ({
              figHidden: document.getElementById('figstrip').hidden,
              figCount: document.querySelectorAll(
                '#figstrip .widget').length,
              workHidden: document.getElementById('working-wrap')
                .hidden
            })""")
            # An empty journal states no figures and lists no
            # current work: the rows stand hidden rather than
            # reading a stillness into silence.
            self.assertTrue(facts["figHidden"])
            self.assertEqual(facts["figCount"], 0)
            self.assertTrue(facts["workHidden"])
        finally:
            page.close()


if __name__ == "__main__":
    unittest.main()
