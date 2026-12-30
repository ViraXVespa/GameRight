from signalingdemokit import *  # noqa: F401,F403
from signalingdemokit import SignalingPageFixture

class SignalingDemoDirectionTests(SignalingPageFixture):
    def test_direction_events_fold_into_nothing(self):
        # A direction event (#1082) is the principal's word,
        # not movement of any item: it moves no item's
        # state, names no desk into standing, and holds no
        # worker in hand. While the page read the feed, its
        # fold skipped the kind whole; in the standing form
        # (GR #2894) the page's items and workers are the
        # served record's rows, and the direction stands
        # only in the travelers' traffic, separated from
        # the movements by the principal read — it travels
        # under the mode, or it stands nowhere on the page.
        page = self._page()
        self.assertIn("const isPrincipal = e =>", page)
        self.assertIn(
            'normType(e.type) === "principal directed" ||', page)
        self.assertIn("function recordFromState(", page)
        self.assertIn("function stateToFold(", page)

    def test_facepalm_events_fold_into_nothing(self):
        # A facepalm event (#1377, retired whole by #1566 —
        # its kind, its reader, and its carriage on the page
        # are gone) is the principal's act in the
        # direction's sense: it moves no item's state, names
        # no desk into standing, and holds no worker in
        # hand. The skip stood in the page's fold while the
        # page read the feed; in the standing form
        # (GR #2894) the kind stands only in the travelers'
        # principal read, beside the direction — it travels
        # under the mode as part of its rendering, and
        # folds into no item's state anywhere on the page.
        # The separation is the record's reading rule, not
        # a standing part of the chain.
        page = self._page()
        self.assertIn(
            'normType(e.type) === "principal facepalm";', page)
        self.assertIn("const isPrincipal = e =>", page)
        self.assertIn("function recordFromState(", page)

    def test_direction_is_never_collected_into_a_list(self):
        # Direction stands nowhere as a list (§6.3, #1207):
        # the moves section that carried it is retired, and
        # with it the list's own machinery — no direction
        # rows, no direction tag, no meta built for a list.
        # What survives is the traveller alone, under the
        # mode's live gate (test_a_direction_travels_only_
        # under_the_mode carries its pins): a direction
        # travels to its recipient as it arrives, or it
        # stands nowhere on the page at all.
        page = self._page()
        self.assertNotIn('id="moves"', page)
        self.assertNotIn("dirtag", page)
        self.assertNotIn("function directionMeta", page)
        self.assertNotIn("The Author directed ", page)
        self.assertIn('t.classList.add("direction")', page)
        self.assertIn(
            ".traveler.direction { border-left-color: var(--live); }",
            page)
        self.assertIn("--live: #e88bb0;", page)

    def test_a_direction_travels_only_under_the_mode(self):
        # A fresh direction (#1082) travels to its recipient
        # on the tree as it arrives — from the root, in the
        # direction's own mark, its meta naming the Author as
        # its source — under the same live gate the moves
        # carry it under. With the mode off it does not
        # travel: off means absent, everywhere on the page.
        page = self._page()
        self.assertIn(
            "if (principalLive && (!liveOn || "
            "tsMs(e.occurred_at) < liveSince))", page)
        self.assertIn('t.classList.add("direction")', page)
        self.assertIn('principalLive ? "The Author"', page)
        self.assertIn(".traveler.direction { border-left-color: var(--live); }",
                      page)

    def test_the_triggers_view_stands_on_the_census(self):
        # The triggers view (§6.6; #1173): the census table
        # stands in the page in census order — every named
        # trigger in the chain, the three webhook rows
        # first — and the firing read takes the served
        # triggers member's fired rows beside the webhook
        # and reported evidence the census names, as the
        # layer states them (GR #2894: the page derives no
        # evidence from events). The census itself stands
        # in design/signal.md and on #1173's face.
        page = self._page()
        self.assertIn("const TRIGGERS = [", page)
        keys = ["webhook", "queue-poller", "runtime-poller",
                "script-reader", "safety-pass",
                "activity-poller",
                "staffing-runner",
                "staffing-listener", "emit-route",
                "board-reconciler", "warden", "boot-recovery",
                "router-timers", "postgres-notify",
                "router-listen"]
        positions = []
        for key in keys:
            needle = f'key: "{key}"'
            self.assertIn(needle, page)
            positions.append(page.index(needle))
        self.assertEqual(positions, sorted(positions),
                         "the census table stands in census order")
        for repo in ("GameRight", "DepthDriver",
                     "WhatDwellsBelow"):
            self.assertIn(f'repo: "{repo}"', page)
            self.assertIn(f"GitHub webhook — {repo}", page)
        self.assertIn("for (const f of ev.fired) {", page)
        self.assertIn("ev.webhooks.has(row.repo)", page)
        self.assertIn('row.key === "emit-route" && ev.reported != null',
                      page)
        self.assertIn("function triggerFiring(", page)
        self.assertIn("function triggerSection(", page)
        self.assertNotIn("still being built", page)
        self.assertNotIn("is being built", page)
        self.assertNotIn(
            "no consumer carries it onward yet", page)
        self.assertIn(
            "Delivered to the seat holding the work through "
            "the board-event router.", page)
        self.assertIn("in the last hour", page)
        self.assertIn("function linePastLabel(", page)
        for key in (
                "domain-store", "signal-serve",
                "github-access-token", "github-webhook",
                "emit-door", "publish-door",
                "staffing-evaluation", "board-router",
                "wiring-consumer", "deployment-updater",
                "wake-delivery", "signal-page"):
            self.assertIn(f'key: "{key}"', page)
