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


class SignalingFit20Tests(SignalingFitFixture):
    def test_the_graph_repositions_and_zooms(self):
        # The graph's navigation (GR #1239; the Author's
        # direction of 2026-12-18: "the ability to
        # reposition and zoom the graph area of the signal
        # page like can be done on the Theoviralogy
        # graph"): in a real browser at the Author's
        # target, the settled view stands as the fit deals
        # it; a drag repositions the scene by the drag's
        # own measure; the wheel zooms it about the
        # pointer; a tap — a press with no travel — leaves
        # the view exactly where it stood, so taps never
        # drift the scene; and the settings surface's
        # reset returns the settled view whole.
        import re
        holder = {"feed": live_shaped_feed()}
        page = self._open(holder, dsf=2)
        try:
            def view():
                raw = page.evaluate(
                    "document.getElementById('treefit')"
                    ".style.transform")
                m = re.match(
                    r"translate\((-?[\d.]+)px, (-?[\d.]+)px\) "
                    r"scale\(([\d.]+)\)", raw)
                return (float(m.group(1)), float(m.group(2)),
                        float(m.group(3)))
            settled = view()
            self.assertEqual(settled, (0.0, 0.0, 1.0))
            # A drag repositions by its own measure.
            page.mouse.move(180, 400)
            page.mouse.down()
            page.mouse.move(230, 445, steps=5)
            page.mouse.up()
            page.wait_for_timeout(300)
            moved = view()
            self.assertAlmostEqual(moved[0], 50.0, delta=1.0)
            self.assertAlmostEqual(moved[1], 45.0, delta=1.0)
            self.assertEqual(moved[2], 1.0)
            # The wheel zooms about the pointer.
            page.mouse.move(180, 400)
            page.mouse.wheel(0, -300)
            page.wait_for_timeout(300)
            zoomed = view()
            self.assertGreater(zoomed[2], 1.0)
            # A tap leaves the view exactly where it stood.
            before = view()
            page.mouse.move(60, 120)
            page.mouse.down()
            page.mouse.up()
            page.wait_for_timeout(300)
            self.assertEqual(view(), before)
            # The reset returns the settled view.
            page.click("#settingsbtn")
            page.wait_for_timeout(300)
            page.click("#resetview")
            page.wait_for_timeout(300)
            self.assertEqual(view(), settled)
        finally:
            page.close()

    def test_the_work_panel_binds_the_prepared_state(self):
        holder = {"feed": live_shaped_feed(),
                  "prepared": PREPARED_DOCUMENT}
        page = self._open_prepared(holder)
        try:
            # The widgets' counts are the prepared state's
            # own extents — three workers standing, six
            # issues open — never the fold's: the feed's
            # fold stands many more workers than three (the
            # GR #1704 specimen's form, on the prepared
            # path).
            self.assertEqual(page.evaluate(
                "document.querySelector("
                "'#monitorwidgets .mwidget[data-panel=\"work\"]"
                " .mwcount').textContent"), "3")
            self.assertEqual(page.evaluate(
                "document.querySelector("
                "'#monitorwidgets .mwidget[data-panel=\"board\"]"
                " .mwcount').textContent"), "6")
            page.click(
              '#monitorwidgets .mwidget[data-panel="work"]')
            page.wait_for_timeout(300)
            facts = page.evaluate("""() => {
              const slot = document.getElementById('tilesslot');
              return {
                text: slot.textContent,
                tiles: slot.querySelectorAll('.tile').length,
                desks: [...slot.querySelectorAll('.pdesk')]
                  .map(d => d.textContent),
                lines: [...slot.querySelectorAll('.pwork li')]
                  .map(li => li.textContent)
              };
            }""")
            # The fold-derived tiles do not stand; the
            # prepared form does, with its metrics in plain
            # words off the document's own extents.
            self.assertEqual(facts["tiles"], 0)
            for words in ("3 workers standing", "3 items claimed",
                          "6 open issues", "1 open pull request",
                          "1 on the channel", "1 queued",
                          "1 flag stop open"):
                self.assertIn(words, facts["text"])
            self.assertEqual(facts["desks"],
                             ["DepthDriver", "GameRight"])
            self.assertEqual(len(facts["lines"]), 3)
            joined = " ".join(facts["lines"])
            self.assertIn("gr-alpha-seat", joined)
            self.assertIn(
                "GameRight#9001 — The prepared page binds the state",
                joined)
            self.assertIn("gr-beta-seat", joined)
            self.assertIn("stopped on a flag (approval)", joined)
            self.assertIn("dd-alpha-seat", joined)
            self.assertIn(
                "DepthDriver#9001 — The acceptance leg's tenth run",
                joined)
            # The finished worker stands nowhere.
            self.assertNotIn("gr-done-seat", facts["text"])
            fit = self._fit_facts(page)
            self.assertLessEqual(fit["scrollW"], fit["clientW"])
            self.assertLessEqual(fit["scrollH"], fit["clientH"])
        finally:
            page.close()
