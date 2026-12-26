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


class SignalingFit12Tests(SignalingFitFixture):
    def test_the_monitor_panel_stages_by_tap_and_back(self):
        holder = {"feed": figures_hour_feed()}
        page = self._open(holder)
        try:
            # The panel system (§6.2, GR #1351) in a real
            # browser over a feed with movement in it: the
            # panel stands collapsed on load — the bar's
            # widgets stand with their panels shut, the
            # Agents widget's face the Desks monitor's
            # widget; the counters stand exact over this
            # feed (the desk population standing — the
            # house's nine, GR #1436 — two workers open of
            # the three who started, the feed's one
            # viewer), read here from the Agents panel's
            # own stats — and the fit holds with the panel
            # collapsed.
            facts = self._panel_facts(page)
            self.assertTrue(facts["panelHidden"])
            self.assertFalse(facts["panelVisible"])
            self.assertEqual(facts["counts"],
                             {"users": "1", "desks": "9",
                              "workers": "2"})
            self.assertEqual(facts["selected"], "desks")
            self.assertEqual(facts["identity"], None)
            fit = self._fit_facts(page)
            self.assertLessEqual(fit["scrollW"], fit["clientW"])
            self.assertLessEqual(fit["scrollH"], fit["clientH"])
            self.assertEqual(fit["outside"], 0)
            # The widget is the control: tapping the Agents
            # widget opens the Agents panel on its face
            # monitor — the Desks monitor standing selected
            # — with the movement figures housed under the
            # monitors, and the tree re-fits to the area the
            # open panel leaves.
            page.click(
              '#monitorwidgets .mwidget[data-panel="agents"]')
            page.wait_for_timeout(700)
            facts = self._panel_facts(page)
            self.assertFalse(facts["panelHidden"])
            self.assertTrue(facts["panelVisible"])
            self.assertEqual(facts["openPanel"], "agents")
            self.assertEqual(facts["selected"], "desks")
            self.assertEqual(facts["figures"], 5)
            self.assertTrue(facts["figuresVisible"])
            fit = self._fit_facts(page)
            self.assertLessEqual(fit["scrollW"], fit["clientW"])
            self.assertLessEqual(fit["scrollH"], fit["clientH"])
            self.assertEqual(fit["outside"], 0)
            # A tap on another monitor swaps the selection —
            # no stage is pushed, the backgrounds swap — and
            # a tap on the selected monitor expands it: the
            # expansion tap lives on the panel's own card,
            # the bar widget's tap on the open panel being
            # Back (item 10), so the staged discipline's
            # taps are read where §6.2 puts them, on the
            # monitors themselves in the panel.
            page.click('.monitor[data-monitor="workers"]')
            page.wait_for_timeout(300)
            facts = self._panel_facts(page)
            self.assertEqual(facts["selected"], "workers")
            self.assertEqual(facts["expanded"], None)
            page.click('.monitor[data-monitor="desks"]')
            page.wait_for_timeout(300)
            facts = self._panel_facts(page)
            self.assertEqual(facts["selected"], "desks")
            page.click('.monitor[data-monitor="desks"]')
            page.wait_for_timeout(700)
            facts = self._panel_facts(page)
            self.assertEqual(facts["expanded"], "desks")
            fit = self._fit_facts(page)
            self.assertLessEqual(fit["scrollW"], fit["clientW"])
            self.assertLessEqual(fit["scrollH"], fit["clientH"])
            self.assertEqual(fit["outside"], 0)
            self._assert_monitor_scrub_and_tiles(page)
        finally:
            page.close()
