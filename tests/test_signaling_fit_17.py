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


class SignalingFit17Tests(SignalingFitFixture):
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
