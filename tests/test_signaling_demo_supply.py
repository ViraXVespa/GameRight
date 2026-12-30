from signalingdemokit import *  # noqa: F401,F403
from signalingdemokit import SignalingPageFixture

class SignalingDemoSupplyTests(SignalingPageFixture):
    def test_the_supply_cures_stand_in_the_page(self):
        # The supply batch (#1178, #1179), in the page's own
        # forms: the derived phase's implement read takes
        # its evidence from the worker's own direct record,
        # not the current item's event list (a worker's
        # movements never carry its item's ref, so the
        # item-scoped read stood every worker at gather);
        # a job item's key is its feeder entry where a
        # movement carries one, so one work on two of the
        # queue's surfaces folds once; and a job item
        # carries the number its refs state outright.
        page = self._page()
        self.assertIn("for (const e of w.direct) {", page)
        self.assertIn('key: "job:" + (r.feeder_entry || r.job_id)',
                      page)
        # The GPU tenant resolves through the record's
        # jobs map (GR #2894: the fold's alias read stands
        # as the record read in the standing form).
        self.assertIn("jobs.get(record.gpu.tenant)", page)
        self.assertIn("inum || null", page)
        # The prove tie's pattern reaches the page with
        # its non-digit class intact (the #1178 cure):
        # halved once more in the template, the class
        # read as a letter and no titled PR ever tied.
        self.assertIn("(\\\\D|$)", page)

    def test_tap_opens_a_flyout_at_the_node(self):
        # Her direction (#951, 2026-12-17: "When tapping a
        # node, can the info open in a flyout/popout window
        # so the user doesn't have to scroll to see it?"): the
        # panel is a fixed popout anchored at the tapped node
        # (anchorPanel clamps it inside the screen), never a
        # scroll away; it dismisses by its close button, a
        # second tap, a background tap, Escape, or a scroll —
        # and a re-render re-anchors it to its node.
        page = self._page()
        self.assertIn("function anchorPanel", page)
        self.assertIn("function closePanel", page)
        self.assertIn("position: fixed; z-index: 60;", page)
        self.assertIn("getBoundingClientRect()", page)
        self.assertNotIn("panel.scrollIntoView", page)
        self.assertIn('ev.key === "Escape"', page)

    def test_workers_carry_their_pr_ci_indicator(self):
        # Her direction (#951, 2026-12-17: "The PR and CI
        # indicators shouldn't need expansion at all."): the
        # state stands on the node — a small disc on the
        # triangle's shoulder: green with a white tick for a
        # merged PR or green CI, amber with pause bars while
        # CI runs (its standing read until the live read
        # repaints it through data-ci-mark-for, in pr-verify's
        # semantics), red with an exclamation for red CI or a
        # PR closed unmerged — the red naming itself by glyph
        # as well as colour — and a hollow ring for no PR yet,
        # a plain mark of its own, never a blank.
        page = self._page()
        self.assertIn("function ciMark", page)
        self.assertIn("function prMarkClass", page)
        self.assertIn('"cimark " + prMarkClass(pr)', page)
        self.assertIn("data-ci-mark-for", page)
        self.assertIn(".cimark.ci-green", page)
        self.assertIn(".cimark.ci-red", page)
        self.assertIn(".cimark.ci-running", page)
        self.assertIn(".cimark.ci-none", page)
        self.assertIn("g-tick", page)
        self.assertIn("g-bang", page)
        self.assertIn("g-bars", page)

    def test_no_livestream_control_stands_on_the_page(self):
        # Her ask (#1082, 2026-12-17 12:10 CST): livestream
        # mode is off by default, hers alone. The control
        # stood three times on the public page, and she
        # took it off three times: the dock switch (her
        # finding, #1168, 2026-12-18: "And a visible
        # livestream button... Meaning other people can
        # turn on livestream mode instead of just me"); the
        # `livestream` query parameter that cure set the
        # mode by (her ruling, #1400, 2026-12-19: "Did you
        # make the livestream mode enableable to anyone
        # (instead of a local toggle) again?"); and the
        # settings surface's switch that cure built in its
        # turn (her correction, #1449, 2026-12-19: "Bro. I
        # specifically told you twice not to make that
        # accessible through the page at all."). The
        # control stands removed whole (#1449): no button,
        # no parameter, no switch, and no stored state —
        # the storage key the switch's form read stands
        # nowhere in the page, so a value a browser still
        # holds under it is inert, read by nothing. The
        # mode's state stands in the page as off and
        # unmoved — liveOn false, liveSince zero — and its
        # activation is by her route alone, in whatever
        # form she states when she states it; no third
        # form is invented here. The display discipline
        # the mode carries where it stands on is #1082's
        # unchanged — live only, never retro-shown — and
        # the naming stands on the page for exactly
        # what the mode is: a viewing state, not a lock —
        # it gates this page's carrying, never the
        # journal's record.
        page = self._page()
        self.assertNotIn('id="livetoggle"', page)
        self.assertNotIn('id="liveswitch"', page)
        self.assertNotIn("Livestream:", page)
        self.assertNotIn("<span>Livestream</span>", page)
        self.assertNotIn('.get("livestream")', page)
        self.assertNotIn("signal-livestream", page)
        self.assertNotIn("liveStored", page)
        self.assertIn("let liveOn = false;", page)
        self.assertIn("let liveSince = 0;", page)
        self.assertIn("No control on this page sets it", page)
        self.assertIn("a viewing state, not a lock", page)
        self.assertIn("never the record itself", page)

    def test_the_screen_text_joins_the_popup_supply(self):
        # The activity poller (#1169): the app screen's text
        # joins the board's workers at the pop-up's supply.
        # The face reads the newest worker screen event — its
        # summary as the screen text, its refs' status title
        # beside it — and ages it out as stated: within
        # fifteen minutes of the page's render clock (three
        # poll cycles at the poller's five-minute cadence) it
        # stands; past that it no longer stands as current.
        # In the pop-up chain it takes the place of the
        # fallback supplies only — the label, the journal's
        # activity — never of an authored line, the movement's
        # or the worker's; the flyout carries it as its own
        # line beside the authored line and the activity.
        page = self._page()
        self.assertIn(
            'if (normType(e.type) === "worker screen") {', page)
        self.assertIn(
            "screenStatus = (e.refs && e.refs.screen_status) || \"\";",
            page)
        self.assertIn("SCREEN_FRESH_MS = 15 * 60 * 1000", page)
        self.assertIn(
            "Date.now() - screenAt > SCREEN_FRESH_MS", page)
        self.assertIn(
            "text = face.line || face.screen || face.label ||", page)
        self.assertIn('"Screen: " + face.screen', page)
        self.assertIn(
            "place of an authored line, which is the worker's "
            "own word", page)
        self.assertIn("the activity poller's", page)
