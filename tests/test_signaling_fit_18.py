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


class SignalingFit18Tests(SignalingFitFixture):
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
            self._assert_trigger_scatter(page, points)
            self._assert_trigger_depth(page)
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
