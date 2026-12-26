"""Shared helpers for the signaling fit suite, part 6 (issue #1942)."""


class SignalingFitKitF:
    def _assert_monitor_scrub_and_tiles(self, page):
        """The scrub and tile stages of the monitor panel, split out of
        test_the_monitor_panel_stages_by_tap_and_back."""
        # The scrub: a thumb-drag on the expanded
        # monitor's chart reads that monitor's count at
        # the dragged moment — the tooltip follows the
        # thumb and names the monitor's value, its own
        # reading alone (GR #1351: the monitors scrub
        # separately, as they stand separately).
        chart = page.query_selector(
            '.monitor.expanded .mchart')
        box = chart.bounding_box()
        page.mouse.move(box["x"] + box["width"] * 0.25,
                        box["y"] + box["height"] / 2)
        page.mouse.down()
        page.mouse.move(box["x"] + box["width"] * 0.75,
                        box["y"] + box["height"] / 2,
                        steps=5)
        tip = page.evaluate(
            "document.querySelector('.monitor.expanded "
            ".mtooltip')?.textContent || ''")
        self.assertIn("Desks", tip)
        self.assertNotIn("Workers", tip)
        page.mouse.up()
        # Back unwinds in stages: the first Back shrinks
        # the expanded monitor, the panel standing open
        # still. Its landing state is recorded — the
        # strip walk below reads its own landings
        # against it.
        page.go_back()
        page.wait_for_timeout(700)
        facts = self._panel_facts(page)
        self.assertEqual(facts["expanded"], None)
        self.assertFalse(facts["panelHidden"])
        self.assertEqual(facts["openPanel"], "agents")
        back_stage1 = {k: facts[k] for k in
                       ("expanded", "panelHidden", "openPanel")}
        # The second Back collapses the panel into the
        # selected monitor's widget, which becomes the
        # resting bar's identity.
        page.go_back()
        page.wait_for_timeout(700)
        facts = self._panel_facts(page)
        self.assertTrue(facts["panelHidden"])
        self.assertEqual(facts["identity"], "agents:desks")
        back_stage0 = {k: facts[k] for k in
                       ("panelHidden", "identity")}
        # The strip tap is Back (the Author's witness
        # finding, item 10 on #1219, with her
        # clarification: "The tap should do the same
        # thing as back, btw."). The panel re-opens by
        # the Agents widget's tap and re-expands by its
        # selected monitor's, and then the widget's own
        # tap unwinds it — one act with two surfaces:
        # each strip landing reads exactly as the Back
        # landing from the same stage read above.
        page.click(
          '#monitorwidgets .mwidget[data-panel="agents"]')
        page.wait_for_timeout(300)
        page.click('.monitor[data-monitor="desks"]')
        page.wait_for_timeout(700)
        facts = self._panel_facts(page)
        self.assertEqual(facts["expanded"], "desks")
        page.click(
          '#monitorwidgets .mwidget[data-panel="agents"]')
        page.wait_for_timeout(700)
        facts = self._panel_facts(page)
        self.assertEqual(
            {k: facts[k] for k in back_stage1}, back_stage1)
        page.click(
          '#monitorwidgets .mwidget[data-panel="agents"]')
        page.wait_for_timeout(700)
        facts = self._panel_facts(page)
        self.assertEqual(
            {k: facts[k] for k in back_stage0}, back_stage0)
        # The work-in-hand tiles (item 11 on #1219)
        # stand in the Work panel, their own surface:
        # the Work widget opens it — one tile per open
        # worker over this feed, each carrying its
        # item's number and its PR state in words (no
        # PR ties to either worker here, and the tile
        # says so plainly) — and a tile's tap opens the
        # worker's flyout, the detail reached without
        # returning to the scene. Each slot stands in
        # its own panel: the figures in the Agents
        # panel, the tiles in the Work panel, the
        # triggers in the Triggers panel.
        page.click(
          '#monitorwidgets .mwidget[data-panel="work"]')
        page.wait_for_timeout(700)
        facts = self._panel_facts(page)
        self.assertEqual(facts["openPanel"], "work")
        tiles = page.evaluate("""() => {
          const slot = document.getElementById('tilesslot');
          const home = id => document.getElementById(id)
            .closest('.panelpage').id;
          return {
            homes: { fig: home('figstrip'),
              tiles: home('tilesslot'),
              triggers: home('triggerslot') },
            tiles: [...slot.querySelectorAll('.tile')]
              .map(t => t.textContent)
          };
        }""")
        self.assertEqual(tiles["homes"], {
            "fig": "panel-agents", "tiles": "panel-work",
            "triggers": "panel-triggers"})
        self.assertEqual(len(tiles["tiles"]), 2)
        self.assertTrue(any("#2201" in t
                            for t in tiles["tiles"]))
        self.assertTrue(any("#2202" in t
                            for t in tiles["tiles"]))
        self.assertTrue(all("No PR yet" in t
                            for t in tiles["tiles"]))
        page.click('#tilesslot .tile')
        page.wait_for_timeout(300)
        flyout = page.evaluate("""() => {
          const p = document.getElementById('nodepanel');
          return { hidden: p.hidden, text: p.textContent };
        }""")
        self.assertFalse(flyout["hidden"])
        self.assertIn("2201", flyout["text"])
        fit = self._fit_facts(page)
        self.assertLessEqual(fit["scrollW"], fit["clientW"])
        self.assertLessEqual(fit["scrollH"], fit["clientH"])
        self.assertEqual(fit["outside"], 0)
