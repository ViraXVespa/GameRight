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


class SignalingFit07Tests(SignalingFitFixture):
    def test_the_controls_stand_in_the_bottom_strip(self):
        holder = {"feed": live_shaped_feed()}
        page = self._open(holder)
        try:
            facts = page.evaluate("""() => {
              const dock = document.querySelector('.stripdock');
              const status = document.getElementById('statusbtn');
              const sr = status.getBoundingClientRect();
              const legendBtn = document.getElementById('legendbtn');
              const lr = legendBtn.getBoundingClientRect();
              const before = {
                header: !!document.querySelector('header'),
                statusTopRight: sr.top < 40 &&
                  sr.right > window.innerWidth - 40,
                legendBtnTopLeft: lr.top < 40 && lr.left < 40,
                legendClosedAtRest:
                  document.getElementById('legendpop').hidden,
                legendInDock: !!dock.querySelector('.legend'),
                legendInScene: !!document.querySelector(
                  '#tree .legend'),
                dockChildren: [...dock.children].map(
                  c => c.id || c.className),
                dockBottom: dock.getBoundingClientRect().bottom,
                depth: document.getElementById('main').className,
                stilledOnLoad:
                  document.body.classList.contains('noanim'),
                switchOnLoad:
                  document.getElementById('animswitch').checked
              };
              document.getElementById('legendbtn').click();
              const legendOpened =
                !document.getElementById('legendpop').hidden;
              document.getElementById('settingsbtn').click();
              const settingsOpen =
                !document.getElementById('settingspanel').hidden;
              document.querySelector(
                '#settingspanel [data-depth="1"]').click();
              const afterDepth =
                document.getElementById('main').className;
              const sw = document.getElementById('animswitch');
              sw.click();
              return { ...before, afterDepth, settingsOpen,
                legendOpened,
                noanim: document.body.classList.contains('noanim'),
                switchOn: sw.checked };
            }""")
            # No header stands on the page (the Author's
            # witness finding, item 6 on #1219): a tiny,
            # tappable status indicator stands in the top
            # right instead. The controls stand in the dock
            # — and the dock carries nothing else (the
            # re-derived §6.2/§6.5, #1207, as cured): the
            # monitor panel (collapsed), the settings
            # surface, and the one-row monitor bar carrying
            # the monitors' widget and the gear; the graph
            # key stands behind its ? toggle at the top
            # left (GR #1342), closed at rest and out of
            # the scene, not in the dock. The dock stands at the
            # viewport's bottom. The controls work from
            # there: the gear opens the settings surface,
            # its depth bar re-depths the scene, and its
            # switch is the scene's master — the page loads
            # with its ground stilled, animations-off the
            # working state for the decorative class
            # (§6.7), and its flow live (the split, GR
            # #1494), the switch standing on for the flow,
            # its own form showing its state; one click
            # stills the scene whole.
            self.assertFalse(facts["header"])
            self.assertTrue(facts["statusTopRight"])
            self.assertTrue(facts["legendBtnTopLeft"])
            self.assertTrue(facts["legendClosedAtRest"])
            self.assertTrue(facts["legendOpened"])
            self.assertFalse(facts["legendInDock"])
            self.assertFalse(facts["legendInScene"])
            self.assertEqual(facts["dockChildren"],
                             ["monitorpanel", "settingspanel",
                              "monitorbar"])
            self.assertLessEqual(facts["dockBottom"], 800 + 1.5)
            self.assertIn("depth-3", facts["depth"])
            self.assertIn("depth-1", facts["afterDepth"])
            self.assertTrue(facts["stilledOnLoad"])
            self.assertTrue(facts["switchOnLoad"])
            self.assertTrue(facts["settingsOpen"])
            self.assertTrue(facts["noanim"])
            self.assertFalse(facts["switchOn"])
            # And the fit still holds with the controls in
            # the dock: the tree region does not scroll and
            # every node stands inside it.
            fit = self._fit_facts(page)
            self.assertLessEqual(fit["scrollW"], fit["clientW"])
            self.assertLessEqual(fit["scrollH"], fit["clientH"])
            self.assertEqual(fit["outside"], 0)
        finally:
            page.close()

    def test_the_legend_opens_from_its_toggle_and_back_closes_it(self):
        # GR #1342 (stage 1 of #1336), read at the Author's
        # screen target against her sentence: "The legend
        # at the top of the page should be managed by a ?
        # toggle in the top left of the screen and should
        # present in a way that makes sense in that flow."
        # At rest the scene stands whole with no legend in
        # it; one tap on the ? presents the legend; Back
        # closes it and the scene is as it was; a second
        # tap closes it the same way. The page stands at
        # its own URL so the history stack is real.
        holder = {"feed": live_shaped_feed()}
        page = self._open(holder, url="http://signaling.test/")
        try:
            def pop_hidden():
                return page.evaluate(
                    "() => document.getElementById("
                    "'legendpop').hidden")

            self.assertTrue(pop_hidden())
            page.click("#legendbtn")
            page.wait_for_timeout(250)
            self.assertFalse(pop_hidden())
            entries = page.evaluate(
                "() => document.querySelector("
                "'#legendpop .legend').textContent")
            for name in ("Muse", "Desk", "Worker"):
                self.assertIn(name, entries)
            self.assertNotIn("Verifier", entries)
            page.evaluate("() => history.back()")
            page.wait_for_timeout(350)
            self.assertTrue(pop_hidden())
            page.click("#legendbtn")
            page.wait_for_timeout(250)
            self.assertFalse(pop_hidden())
            page.click("#legendbtn")
            page.wait_for_timeout(350)
            self.assertTrue(pop_hidden())
        finally:
            page.close()
