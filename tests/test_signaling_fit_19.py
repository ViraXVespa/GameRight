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


class SignalingFit19Tests(SignalingFitFixture):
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
