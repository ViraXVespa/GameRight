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


class SignalingFit13Tests(SignalingFitFixture):
    def test_the_widgets_open_different_panels(self):
        holder = {"feed": figures_hour_feed()}
        page = self._open(holder)
        try:
            # GR #1351: each widget opens its own panel —
            # different surfaces, one standing at a time.
            # The Work widget opens the panel carrying the
            # work in hand; the Triggers widget switches
            # the standing panel to the trigger rows; the
            # Agents widget returns to the monitors.
            page.click(
              '#monitorwidgets .mwidget[data-panel="work"]')
            page.wait_for_timeout(700)
            facts = self._panel_facts(page)
            self.assertEqual(facts["openPanel"], "work")
            self.assertTrue(page.evaluate(
                "document.getElementById('panel-agents')"
                ".hidden"))
            self.assertFalse(page.evaluate(
                "document.getElementById('panel-work')"
                ".hidden"))
            page.click(
              '#monitorwidgets .mwidget[data-panel="triggers"]')
            page.wait_for_timeout(700)
            facts = self._panel_facts(page)
            self.assertEqual(facts["openPanel"], "triggers")
            self.assertTrue(page.evaluate(
                "document.getElementById('panel-work')"
                ".hidden"))
            self.assertGreater(page.evaluate(
                "document.querySelectorAll("
                "'#triggerslot .trigger').length"), 0)
            page.click(
              '#monitorwidgets .mwidget[data-panel="agents"]')
            page.wait_for_timeout(700)
            facts = self._panel_facts(page)
            self.assertEqual(facts["openPanel"], "agents")
            fit = self._fit_facts(page)
            self.assertLessEqual(fit["scrollW"], fit["clientW"])
            self.assertLessEqual(fit["scrollH"], fit["clientH"])
            self.assertEqual(fit["outside"], 0)
        finally:
            page.close()

    def test_the_board_panel_carries_the_restored_views(self):
        holder = {"feed": board_shaped_feed()}
        page = self._open(holder)
        try:
            # GR #1351, the missing-75% term: the Board
            # widget's count is the open issues standing,
            # and its panel carries the four restored
            # views as monitors — Open issues 2, Recently
            # closed 2 (the closed issue and the merged
            # PR, both terminal inside the hour), Waiting
            # 1 (the unheld opening alone), Latest 4.
            self.assertEqual(page.evaluate(
                "document.querySelector("
                "'#monitorwidgets .mwidget[data-panel=\"board\"]"
                " .mwcount').textContent"), "2")
            page.click(
              '#monitorwidgets .mwidget[data-panel="board"]')
            page.wait_for_timeout(700)
            counts = page.evaluate("""() => {
              const out = {};
              for (const s of document.querySelectorAll(
                  '#boardrow .mstat')) {
                out[s.dataset.monitor] =
                  s.querySelector('.mcount').textContent;
              }
              return out;
            }""")
            self.assertEqual(counts, {
                "open": "2", "closed": "2",
                "waiting": "1", "latest": "4"})
            # The selected view's lines stand under the
            # row: Open issues stands selected first,
            # carrying both open issues, newest work
            # movement first — the waiting specimen's
            # opening stands newer than the held one's
            # start.
            lines = page.evaluate("""() => [...document
              .querySelectorAll('#boardslot .bline .bref')]
              .map(s => s.textContent)""")
            self.assertEqual(lines, ["#2402", "#2401"])
            titles = page.evaluate("""() => [...document
              .querySelectorAll('#boardslot .bline .btitle')]
              .map(s => s.textContent)""")
            self.assertEqual(titles, ["The waiting specimen",
                                      "The held specimen"])
            # Recently closed carries the hour's terminal
            # items, newest first.
            page.click('.monitor[data-monitor="closed"]')
            page.wait_for_timeout(300)
            lines = page.evaluate("""() => [...document
              .querySelectorAll('#boardslot .bline .bref')]
              .map(s => s.textContent)""")
            self.assertEqual(lines, ["#2404", "#2403"])
            # Waiting carries the unheld opening alone.
            page.click('.monitor[data-monitor="waiting"]')
            page.wait_for_timeout(300)
            lines = page.evaluate("""() => [...document
              .querySelectorAll('#boardslot .bline .bref')]
              .map(s => s.textContent)""")
            self.assertEqual(lines, ["#2402"])
            # Latest carries every item's newest movement,
            # the merge first.
            page.click('.monitor[data-monitor="latest"]')
            page.wait_for_timeout(300)
            lines = page.evaluate("""() => [...document
              .querySelectorAll('#boardslot .bline .bref')]
              .map(s => s.textContent)""")
            self.assertEqual(lines[0], "#2404")
            self.assertEqual(sorted(lines),
                             ["#2401", "#2402", "#2403", "#2404"])
            fit = self._fit_facts(page)
            self.assertLessEqual(fit["scrollW"], fit["clientW"])
            self.assertLessEqual(fit["scrollH"], fit["clientH"])
            self.assertEqual(fit["outside"], 0)
        finally:
            page.close()

    def test_no_ghost_stands_in_the_count_the_list_or_the_board(self):
        holder = {"feed": ghost_feed()}
        page = self._open(holder)
        try:
            # GR #1697: the canary's finish named another
            # item than its start (the mis-keyed form the
            # journal flags as an orphan finish), and the
            # standing projection closed the worker whole —
            # so the fold's count is the one worker genuinely
            # standing, the work panel lists exactly that
            # worker, and neither ghost item stands on the
            # board: not the canary's item (its start's
            # standing follows its worker's finish), not the
            # finish's item, and not the item whose latest
            # work event is the orphan flag itself (the flag
            # is terminal vocabulary, not movement).
            page.wait_for_function(
                "() => document.querySelector("
                "'#monitorwidgets .mwidget[data-panel=\"work\"]"
                " .mwcount').textContent === '1'",
                timeout=15000)
            self.assertEqual(page.evaluate(
                "document.querySelector("
                "'#monitorwidgets .mwidget[data-panel=\"board\"]"
                " .mwcount').textContent"), "1")
            page.click(
              '#monitorwidgets .mwidget[data-panel="work"]')
            page.wait_for_timeout(700)
            tiles = page.evaluate("""() => [...document
              .querySelectorAll('#tilesslot .tile')]
              .map(t => t.textContent)""")
            self.assertEqual(len(tiles), 1)
            self.assertIn("w-standing", tiles[0])
            page.click(
              '#monitorwidgets .mwidget[data-panel="board"]')
            page.wait_for_timeout(700)
            lines = page.evaluate("""() => [...document
              .querySelectorAll('#boardslot .bline .bref')]
              .map(s => s.textContent)""")
            self.assertEqual(lines, ["#1701"])
        finally:
            page.close()
