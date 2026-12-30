from signalingdemokit import *  # noqa: F401,F403
from signalingdemokit import SignalingPageFixture

class SignalingDemoMonitorsTests(SignalingPageFixture):
    def test_page_reads_the_envelopes_epoch_timestamps(self):
        # The §3.6 envelope carries epoch seconds; the page must
        # convert them through its one boundary helper. A bare
        # Date.parse on an epoch number is NaN, and formatting
        # NaN throws — the page rendered its ISO fixtures and
        # choked on the real journal (#996).
        page = self._page()
        self.assertIn("function tsMs(v)", page)
        self.assertEqual(
            page.count("Date.parse("), 1,
            "the one Date.parse in the page is the helper's own "
            "(an ISO string inside tsMs); a second one anywhere "
            "is the #996 defect returning")
        self.assertIn("const ms = Date.parse(v);", page)

    def test_the_monitors_stand_in_the_bar_and_the_panel(self):
        # The monitors in their panel-system form (§6.2,
        # GR #1351, the Author's correction of 2026-12-19:
        # the three monitors were merged into one monitor
        # by #1234 instead of standing as three independent
        # monitors inside one Agents panel, and the panel
        # system around them was lost with the merge): the
        # monitor bar carries several monitor widgets, each
        # differentiated by its colour styling, and each
        # opens its own panel — the Agents panel carries
        # the three monitors standing independent, each
        # with its own counter and its own chart; the Work
        # panel carries the work in hand; the Board panel
        # carries the restored board views; the Triggers
        # panel carries the trigger detail, last in the
        # panel family (§6.6). The movement figures stand
        # housed in the Agents panel under the monitors
        # (#1165's housing, carried into the derivation).
        # The empty state stands as ever.
        page = self._page()
        dock = page.split('<div class="stripdock">', 1)[1].split(
            "<script>", 1)[0]
        self.assertIn('<div id="monitorpanel" hidden>', dock)
        panel = dock.split('<div id="monitorpanel" hidden>', 1)[1].split(
            '<div id="settingspanel"', 1)[0]
        self.assertIn('id="panel-agents"', panel)
        self.assertIn('id="panel-work"', panel)
        self.assertIn('id="panel-board"', panel)
        self.assertIn('id="panel-triggers"', panel)
        self.assertIn('id="monitorsrow"', panel)
        self.assertIn('id="figstrip"', panel)
        self.assertIn('id="boardrow"', panel)
        self.assertIn('id="boardslot"', panel)
        self.assertIn('id="triggerslot"', panel)
        # The work-in-hand tiles (item 11 on #1219) stand
        # in the Work panel, their own surface: after the
        # Agents panel's figures, before the Triggers
        # panel, whose last place §6.6 fixes. A tile
        # carries its worker's item and its head PR's
        # state in the node's own mark class, and its tap
        # opens the worker's flyout — the detail reachable
        # without returning to the scene.
        self.assertIn('id="tilesslot"', panel)
        self.assertLess(panel.index('id="figstrip"'),
                        panel.index('id="tilesslot"'))
        self.assertLess(panel.index('id="tilesslot"'),
                        panel.index('id="triggerslot"'))
        self.assertIn("function renderTiles(now)", page)
        tiles = page.split("function renderTiles(now)", 1)[1]
        tiles = tiles.split("\n}\n", 1)[0]
        self.assertIn('"The work in hand"', tiles)
        self.assertIn("prMarkClass(pr)", tiles)
        self.assertIn("showPanel(n, now)", tiles)
        self.assertIn('id="monitorbar"', dock)
        self.assertIn('id="monitorwidgets"', dock)
        self.assertLess(dock.index('id="monitorpanel"'),
                        dock.index('id="settingspanel"'))
        self.assertLess(dock.index('id="settingspanel"'),
                        dock.index('id="monitorbar"'))
        self.assertLess(dock.index('id="monitorwidgets"'),
                        dock.index('id="settingsbtn"'))
        self.assertIn("function renderMonitors(", page)
        self.assertIn("function renderTriggers(", page)
        self.assertIn("function renderBoard(", page)
        self.assertIn(".mwidget {", page)
        self.assertIn(".mwidgets {", page)
        # The Agents widget's face is the selected
        # monitor's widget: its counter in its head over
        # its own chart, in its colour — and each panel
        # monitor stands as its own card the same way.
        self.assertIn('stat.appendChild(el("span", "mname", mon.name))',
                      page)
        self.assertIn('stat.appendChild(el("b", "mcount",',
                      page)
        self.assertIn('mini.appendChild(chartSvg(series,',
                      page)
        self.assertIn('chart.appendChild(chartSvg(series, mon))',
                      page)
        self.assertNotIn("chartSvgMulti", page)
        self.assertNotIn('id="tilepanel"', page)
        self.assertNotIn('id="monitorstoggle"', page)
        self.assertIn("No one&rsquo;s here!", page)
        self.assertIn("Connect your", page)

    def test_a_quiet_receipt_is_not_a_delivery_in_the_pages_evidence(self):
        # GR #1514: the page's evidence reads a repo's
        # latest webhook delivery. The intake's receipts
        # carry the webhook ingress too; counted as
        # deliveries, a no-movement delivery stood as a
        # movement. The exclusion stood in the page's fold
        # while the page read events; in the standing form
        # (GR #2894) the page derives no evidence from
        # events at all — the served triggers member states
        # the webhooks and the reported moment as the layer
        # derived them, receipts never among them, so the
        # page and the layer cannot disagree.
        page = self._page()
        evidence = page.split("function stateEvidence", 1)[1]
        evidence = evidence.split("\n}\n", 1)[0]
        self.assertIn("(trig && trig.webhooks) || {}", evidence)
        self.assertIn("reported: trig ? trig.reported : null",
                      evidence)

    def test_the_orphan_finish_closes_what_it_names(self):
        # GR #1697: the journal's orphan-finish flag (GR
        # #1419) stands in the page's terminal vocabulary
        # with its own state word — an item whose latest
        # work event is the flag stands closed, never
        # working — and a finish that names another item
        # closes the worker it names whole (the mis-keyed
        # finish: the standing projection closes the worker
        # whole, its rows keyed by desk and name, never by
        # item). The closing stood in the page's fold while
        # the page read events; in the standing form
        # (GR #2894) the layer's record carries each
        # worker's standing as it derived it, and the page
        # reads the worker rows as served — the vocabulary
        # above is the page's half of the same rule.
        # Before this, the flag classed as movement by
        # default and its item stood open forever, and a
        # mis-keyed finish left its worker standing in the
        # count with no panel listing it — the WORK tile
        # counting a ghost.
        page = self._page()
        terminal = page.split("const TERMINAL = new Set([", 1)[1]
        terminal = terminal.split("]);", 1)[0]
        self.assertIn('"worker orphan finish"', terminal)
        self.assertIn(
            '"worker orphan finish": "finished — no start stood"',
            page)
        self.assertIn("open: !!r.open, jobHolder: !!r.jobHolder,",
                      page)
        self.assertIn("for (const key of Object.keys(record.workers || {})) {",
                      page)

    def test_the_flag_stop_stands_on_the_page_as_a_state(self):
        # GR #1693: the flag stop stands in the page's own
        # vocabulary as a named state — the stop classes its
        # item blocked with its own state word, the record
        # carries the stop on the worker it interrupted
        # (the served flag_stops bound onto the worker rows
        # the state fold reads), the worker's card names
        # the stop in words, and the scene node stands
        # dimmed under its own mark, never breathing as
        # working. Before this, a stopped seat stood on the
        # page as working until its silence aged it stale —
        # the stop itself was nowhere.
        page = self._page()
        blocked = page.split("const BLOCKED = new Set([", 1)[1]
        blocked = blocked.split("]);", 1)[0]
        self.assertIn('"worker flag stopped"', blocked)
        self.assertIn(
            '"worker flag stopped": "stopped on a flag"', page)
        self.assertIn("for (const f of state.flag_stops || []) {",
                      page)
        self.assertIn("flagStop: r.flagStop || null,", page)
        self.assertIn("Stopped on a flag — ", page)
        self.assertIn('g.setAttribute("data-flag-stop"', page)
        self.assertIn("!w.flagStop", page)
