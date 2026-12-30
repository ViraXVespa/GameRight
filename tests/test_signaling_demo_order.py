from signalingdemokit import *  # noqa: F401,F403
from signalingdemokit import SignalingPageFixture

class SignalingDemoOrderTests(SignalingPageFixture):
    def test_lines_travel_with_their_workers_not_into_a_feed(self):
        # The plain-words section is retired whole (§6.3,
        # #1207): no diary of lines stands on the page, so
        # no plainness bar stands over a list — a worker's
        # line travels with the worker in the scene and
        # stands in its flyout, down the pop-up supply's
        # own order (the authored line first, never the
        # bare reference), its provenance carried in the
        # record's rows. Her witness finding (#951, 2026-12-17) was
        # against the section; the section is gone, and the
        # machinery that filtered for it goes with it.
        page = self._page()
        self.assertNotIn("Latest, in plain words", page)
        self.assertNotIn('id="moves"', page)
        self.assertNotIn("const PLAIN_BAR_TERMS", page)
        self.assertNotIn("function plainEnough", page)
        self.assertNotIn("function lineKey", page)
        self.assertIn("function showTravelers", page)
        self.assertIn("function popupTextFor", page)
        self.assertIn('let text = e.line || "";', page)
        self.assertIn('line: r.line || "", lineSource: r.lineSource || ""',
                      page)

    def test_the_legend_stands_behind_its_toggle(self):
        # GR #1342 (stage 1 of #1336), the Author's words on
        # #1336's face: "The legend at the top of the page
        # should be managed by a ? toggle in the top left of
        # the screen and should present in a way that makes
        # sense in that flow." The standing legend strip is
        # gone from the scene; the ? control stands at the
        # top left and the legend presents from it as a
        # card, hidden while closed — nothing of the legend
        # occupies the scene at rest.
        page = self._page()
        self.assertIn('id="legendbtn"', page)
        self.assertIn(
            '<div id="legendpop" class="legendpop" hidden>', page)
        self.assertIn("function toggleLegend", page)
        tree = page.split('<div id="tree"', 1)[1].split(
            '<div id="nodepanel"', 1)[0]
        self.assertNotIn('class="legend"', tree)

    def test_the_page_order_is_the_rederived_order(self):
        # The re-derived order (§6, #1207, as corrected by
        # the Author's witness findings, #1219): no header
        # stands on the page at all — the feed's status is
        # a tiny, tappable status indicator in the top
        # right of the screen, its card carrying the feed
        # line and the stale warning; then the scene — the
        # house at work, drawn, the graph key standing in
        # the scene's own area; then the dock along the
        # bottom: the monitor panel, the settings surface,
        # and the bottom UI's exactly one row — the one
        # monitor widget and the gear. No list sections
        # stand in the page's order at all — the diary form
        # the interim page carried (the moves, the
        # current-work list, Waiting, Landed) is retired
        # whole: movement is shown in the scene, and what a
        # thing is doing is read in its flyout.
        page = self._page()
        self.assertNotIn("<header", page)
        self.assertNotIn('class="titleline"', page)
        self.assertNotIn("<h1>", page)
        self.assertNotIn("sig-foot", page)
        self.assertNotIn('id="pulse"', page)
        self.assertIn('id="statusbtn"', page)
        self.assertIn('id="statusdot"', page)
        pop = page.split('id="statuspop"', 1)[1].split(
            "</div>", 1)[0]
        self.assertIn('id="feedline"', pop)
        self.assertIn('id="stale"', pop)
        self.assertLess(page.index('id="statusbtn"'),
                        page.index('id="tree"'))
        self.assertLess(page.index('id="tree"'),
                        page.index('class="stripdock"'))
        self.assertNotIn('id="moves-wrap"', page)
        self.assertNotIn('id="working-wrap"', page)
        self.assertNotIn('id="waiting-wrap"', page)
        self.assertNotIn('id="landed-wrap"', page)
        self.assertNotIn("Latest, in plain words", page)

    def test_the_controls_stand_in_the_bottom_strip(self):
        # The controls in their cured form (§6.2/§6.5,
        # #1207, as corrected by the Author's witness
        # findings, #1219): everything on the page except
        # the scene fits inside the bottom UI controls, and
        # the bottom UI is exactly ONE row — the one
        # monitor widget and the settings gear; the graph
        # key does not go there (it stands in the scene).
        # The dock carries, in order, the monitor panel
        # (collapsed), the settings surface, and the one
        # row. The gear houses the animations AND depth
        # settings: both stand in its surface — and no
        # livestream control stands there or anywhere on
        # the page (#1449: the settings switch the #1400
        # cure housed here was the control's third form;
        # her correction took the control off the page
        # whole, and no standing chrome carries it). Every
        # control stands under the form rule: a button
        # names its act (the gear, by its icon), and state
        # shows in the control's own form — no
        # state-sentence stands on any button, no Monitors
        # toggle exists (the widget is the control). No
        # header stands on the page: the status indicator
        # floats at the top right.
        page = self._page()
        self.assertNotIn("<header", page)
        self.assertIn('id="statusbtn"', page)
        dock = page.split('<div class="stripdock">', 1)[1].split(
            "<script>", 1)[0]
        self.assertIn('id="monitorpanel"', dock)
        self.assertNotIn('class="legend"', dock)
        self.assertNotIn('class="controlbar"', dock)
        self.assertLess(dock.index('id="monitorpanel"'),
                        dock.index('id="settingspanel"'))
        self.assertLess(dock.index('id="settingspanel"'),
                        dock.index('id="monitorbar"'))
        bar = dock.split('id="monitorbar"', 1)[1]
        self.assertIn('id="monitorwidgets"', bar)
        self.assertIn('id="settingsbtn"', bar)
        self.assertLess(bar.index('id="monitorwidgets"'),
                        bar.index('id="settingsbtn"'))
        settings = dock.split('id="settingspanel"', 1)[1].split(
            'id="monitorbar"', 1)[0]
        self.assertIn('id="animswitch"', settings)
        self.assertNotIn('id="liveswitch"', settings)
        self.assertNotIn('id="liveswitch"', page)
        self.assertIn('id="depthslider"', settings)
        self.assertIn('aria-label="Settings"', dock)
        self.assertNotIn('id="animtoggle"', dock)
        self.assertNotIn('id="monitorstoggle"', dock)
        self.assertNotIn('id="livetoggle"', dock)
        self.assertNotIn("Monitors: ", page)
        self.assertNotIn("Animations: ", page)
