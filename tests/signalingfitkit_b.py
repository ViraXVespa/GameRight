"""Shared helpers for the signaling fit suite, part 2 (issue #1942)."""
from signalingfitkit_a import *  # noqa: F401,F403


class SignalingFitKitB:
    def _assert_trigger_scatter(self, page, points):
        """The scatter and the per-state readings of the trigger
        points, split out of
        test_the_triggers_stand_as_points_in_the_graph."""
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
