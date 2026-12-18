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
  bottom UI controls, the Author's spec).

The suite runs wherever a browser stands — this machine
included. Where none stands it skips, with the reason on
its face, never silently passing: board CI carries no
browser today, so on the board this file stands as the
denomination and the string suite (test_signaling_demo.py)
carries the fit's form; the assertion itself runs on the
seat's machine at every landing. That gap is denominated
on #951 with the fit's other denominations.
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
            line: str | None = None, phase: str | None = None) -> dict:
    e = {"type": "worker started", "occurred_at": at,
         "sub_contact": desk, "worker": wid, "refs": {"issue_ref": ref}}
    if line:
        e["line"] = line
        e["line_source"] = "authored"
    if phase:
        e["phase"] = phase
    return e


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


if __name__ == "__main__":
    unittest.main()
