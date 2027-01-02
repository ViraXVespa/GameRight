"""The signaling demo suite (its notes stand in tests/signalingdemonotes_a.py and tests/signalingdemonotes_b.py)."""
from signalingdemokit import *  # noqa: F401,F403
from signalingdemokit import SignalingPageFixture


class SignalingDemoSupplyTests(SignalingPageFixture):
    def test_the_page_reads_the_state_route_and_no_other_record(self):
        # The one read: the serve's state route, the
        # bindings document. The retired feed route is
        # never asked — the serve refuses it with 410,
        # and the page carries no leg that could ask.
        page = self._page()
        self.assertIn(
            'const STATE_URL =\n'
            '  "https://vincentv-laptop.tail34b98c.ts.net/state";', page)
        self.assertNotIn("/feed", page)
        self.assertNotIn("movements.json", page)

    def test_the_routes_derive_from_the_state_route(self):
        # The wake, the door, the intake and the assets
        # all derive from the state route's own address —
        # one serve, named once.
        page = self._page()
        self.assertIn('STATE_URL.replace(/\\/state$/, "/wake")', page)
        self.assertIn('STATE_URL.replace(/\\/state$/, "/auth")', page)
        self.assertIn('STATE_URL.replace(/\\/state$/, "/intake/notes")',
                      page)
        self.assertIn('STATE_URL.replace(/\\/state$/, "/assets")', page)

    def test_the_gather_is_conditional_on_the_generation(self):
        # The conditional form (GR #2420): the held
        # generation travels as the validator; a 304 is
        # an unmoved record, not a re-render.
        page = self._page()
        self.assertIn('headers["If-None-Match"] = \'W/"\' + generation + \'"\';',
                      page)
        self.assertIn('resp.status === 304', page)

    def test_the_wake_wakes_the_gather_and_the_poll_is_its_fallback(self):
        # GR #2894's form: the EventSource on the wake
        # route wakes the re-read; the 15-second
        # conditional poll runs only where the channel
        # cannot stand or does not stand.
        page = self._page()
        self.assertIn("new EventSource(WAKE_URL)", page)
        self.assertIn('addEventListener("wake"', page)
        self.assertIn("setInterval(gather, 15000)", page)
        self.assertIn("wakeChannel.onerror = () => startFallback();", page)

    def test_the_shape_gate_reads_the_document_as_the_layer_states_it(self):
        # An answer that is not the bindings document —
        # the members as row lists, the generation a
        # moment in ISO text — is refused by shape, and
        # the boot states the refusal on its face.
        page = self._page()
        self.assertIn("Array.isArray(data.state.workers)", page)
        self.assertIn('typeof data.presentation.generation === "string"',
                      page)
        self.assertIn('bootFail("shape")', page)
        self.assertIn("The record answered in a shape this page does not read.",
                      page)

    def test_the_boot_states_its_shell_and_its_failure(self):
        # The first paint is a stated shell, never a
        # blank dark: the shell says what the page is
        # doing, and a record that cannot be reached is
        # stated on the face with nothing shown as
        # current.
        page = self._page()
        self.assertIn("Reading the house's record…", page)
        self.assertIn("This page could not reach the house's record.",
                      page)
        self.assertIn("Nothing here is current, and nothing below is ",
                      page)
        self.assertIn("shown as if it were. The page keeps trying",
                      page)

    def test_no_panel_binds_before_the_document_stands(self):
        # The dock and the panels render from the applied
        # document alone: applyDocument is the road that
        # stands them, and the boot's own acts are the
        # gather, the wake, and the session read — no
        # render stands among them.
        page = self._page()
        applied = page.split("function applyDocument()")[1] \
            .split("function findNode")[0]
        self.assertIn("renderDock();", applied)
        self.assertIn("renderScene();", applied)
        boot = page.rsplit("/* ------------------------------------------------ the boot */", 1)[1]
        self.assertIn("gather();", boot)
        self.assertNotIn("renderDock", boot)
        self.assertNotIn("renderPanel", boot)
