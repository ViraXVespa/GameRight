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


class SignalingFit24Tests(SignalingFitFixture):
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
