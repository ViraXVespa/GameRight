"""The signaling demo suite: the owner's door."""
from __future__ import annotations

from signalingdemokit import SignalingPageFixture


class SignalingOwnerDoorTests(SignalingPageFixture):
    """The owner's door (GR #2797, on GR #2338's gate):
    the page carries its side of the serve's owner
    gate — the sign-in pill at the top right, its card
    with the gate's two flows, and the note intake
    behind the session. The serve's routes stand as
    they landed; these specimens pin the page's half:
    the door stands in the generated page, its acts
    name the standing routes on the state route's own
    origin, and the session cookie is the page's to
    present by credential — the page itself never
    touches a token or the cookie's value."""

    def test_the_door_stands_in_the_page(self):
        page = self._page()
        self.assertIn('id="ownerbtn"', page)
        self.assertIn('id="ownerpop"', page)
        # The pill names its act while no session
        # stands; the card carries both of the gate's
        # flows and, behind the session, the intake.
        self.assertIn('aria-label="Owner sign-in"', page)
        self.assertIn('id="ownerweb"', page)
        self.assertIn('id="ownerdevice"', page)
        self.assertIn('id="ownerdevicebox"', page)
        self.assertIn('id="notetext"', page)
        self.assertIn('id="notedrop"', page)
        self.assertIn('id="noteslist"', page)
        self.assertIn('id="ownerlogout"', page)

    def test_the_door_names_the_standing_routes(self):
        page = self._page()
        # The door's addresses derive from the state
        # route's constant, on its origin — the same
        # derivation the wake route stands on.
        self.assertIn(
            'STATE_URL.replace(/\\/state$/, "/auth")', page)
        self.assertIn(
            'STATE_URL.replace(/\\/state$/, "/intake/notes")', page)
        for route in (
            '"/authorize"', '"/device/start"', '"/device/poll"',
            '"/session"', '"/logout"',
        ):
            self.assertIn(route, page)

    def test_the_session_is_presented_by_credential(self):
        page = self._page()
        # Every door act carries the session cookie by
        # credential; the cookie is the serve's,
        # HttpOnly — the page never reads, writes, or
        # names its value, and no token stands in the
        # page in any form.
        self.assertIn('credentials: "include"', page)
        self.assertNotIn("gameright_owner_session", page)
        self.assertNotIn("gameright_owner_pending", page)
        self.assertNotIn("access_token", page)

    def test_the_boot_reads_the_session(self):
        page = self._page()
        # A session already standing shows itself
        # without a tap: the door reads the session
        # read once as the page stands up.
        self.assertIn("ownerReadSession();", page)
        self.assertIn('AUTH_URL + "/session"', page)

    def test_the_controls_stand_in_the_work_panel(self):
        page = self._page()
        # The controls the session unlocks stand in
        # the Work panel (GR #2817), at its head,
        # outside the slot the gather re-renders — a
        # half-typed note survives the panel's own
        # re-rendering. The door's card carries none
        # of them: between the popover's open and the
        # scene, only the owner's name and the
        # sign-out stand.
        panel = page.index('id="panel-work"')
        board = page.index('id="panel-board"')
        for ident in ('id="ownerpanel"', 'id="notetext"',
                      'id="notedrop"', 'id="noteslist"',
                      'id="noteline"'):
            at = page.index(ident)
            self.assertLess(panel, at)
            self.assertLess(at, board)
        self.assertLess(page.index('id="ownerpanel"'),
                        page.index('id="tilesslot"'))
        card = page[page.index('id="ownerpop"'):
                    page.index("<main")]
        self.assertIn('id="ownerlogout"', card)
        self.assertNotIn('id="notetext"', card)
        self.assertNotIn('id="notedrop"', card)
        self.assertNotIn('id="noteslist"', card)

    def test_the_sign_out_stands_alone_at_the_door(self):
        page = self._page()
        # The sign-out and the drop act stand in
        # different surfaces of the page — the card
        # and the panel — so no row, and no glance,
        # holds both: an accidental logout beside the
        # button she presses to send a note cannot
        # stand (GR #2817, her note's own words).
        card = page[page.index('id="ownerin"'):
                    page.index('id="ownerpanel"')]
        self.assertIn('id="ownerlogout"', card)
        self.assertNotIn('id="notedrop"', card)
        # The session's showing works both surfaces:
        # the card's two blocks and the panel's two
        # blocks follow the one standing.
        self.assertIn("ownerPanelOut.hidden = !!ownerName;",
                      page)
        self.assertIn("ownerPanelIn.hidden = !ownerName;",
                      page)


if __name__ == "__main__":
    import unittest

    unittest.main()
