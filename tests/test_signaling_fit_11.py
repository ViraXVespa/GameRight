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


class SignalingFit11Tests(SignalingFitFixture):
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
