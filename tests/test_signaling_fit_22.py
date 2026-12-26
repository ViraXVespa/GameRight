from signalingfitkit import *  # noqa: F401,F403
from signalingfitkit import SignalingFitFixture
from signalingfitfeeds_a import *  # noqa: F401,F403
from signalingfitfeeds_b import *  # noqa: F401,F403
from signalingfitfeeds_c import *  # noqa: F401,F403
from signalingfitfeeds_d import *  # noqa: F401,F403
from signalingfitfeeds_e import *  # noqa: F401,F403
from signalingfitfeeds_f import *  # noqa: F401,F403
from signalingfitfeeds_g import *  # noqa: F401,F403
from signalingfitfeeds_h import *  # noqa: F401,F403
from signalingfitfeeds_i import *  # noqa: F401,F403


class SignalingFit22Tests(SignalingFitFixture):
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
