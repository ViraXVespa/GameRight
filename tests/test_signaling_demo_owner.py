"""The signaling demo suite (its notes stand in tests/signalingdemonotes_a.py and tests/signalingdemonotes_b.py)."""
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


if __name__ == "__main__":
    import unittest

    unittest.main()
