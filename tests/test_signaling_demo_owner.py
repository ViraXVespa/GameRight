"""The signaling demo suite (its notes stand in tests/signalingdemonotes_a.py and tests/signalingdemonotes_b.py)."""
from signalingdemokit import *  # noqa: F401,F403
from signalingdemokit import SignalingPageFixture


class SignalingDemoOwnerTests(SignalingPageFixture):
    def test_the_door_stands_in_the_page(self):
        # The owner door stands at the floor's head, and
        # its card names what it is: the owner's alone,
        # carrying no desk and no worker.
        page = self._page()
        self.assertIn('<button type="button" id="doorbtn">Owner door</button>',
                      page)
        self.assertIn("The door is the owner's alone: it names no desk ",
                      page)
        self.assertIn("A reader who is not the owner reads ", page)

    def test_the_door_names_the_standing_routes(self):
        # The one App's flows, in the serve's own route
        # names: authorize, callback's session, the
        # device pair, logout.
        page = self._page()
        self.assertIn('AUTH_URL + "/authorize"', page)
        self.assertIn('AUTH_URL + "/session"', page)
        self.assertIn('AUTH_URL + "/device/start"', page)
        self.assertIn('AUTH_URL + "/device/poll"', page)
        self.assertIn('AUTH_URL + "/logout"', page)

    def test_the_boot_reads_the_session(self):
        # The session read stands at the boot beside the
        # gather — the door's standing is the serve's
        # answer, presented by credential, never stored
        # on the page.
        page = self._page()
        boot = page.rsplit("the boot */", 1)[1]
        self.assertIn("readSession();", boot)
        self.assertIn('credentials: "include"', page)
        self.assertNotIn("localStorage", page)
        self.assertNotIn("sessionStorage", page)

    def test_the_web_flow_watches_for_the_session(self):
        # The web flow rides the browser's GitHub
        # session: a new tab where one opens, this tab
        # where none does, and the card polls the
        # session read until the session stands.
        page = self._page()
        self.assertIn('window.open(AUTH_URL + "/authorize", "_blank")', page)
        self.assertIn('window.location = AUTH_URL + "/authorize"', page)
        self.assertIn("GitHub holds the approval", page)

    def test_the_device_flow_shows_the_code_and_polls_at_its_interval(self):
        # Where no redirect completes: the grant's code
        # and its address on the card, the poll at the
        # grant's own interval, and each end named —
        # signed in, expired, refused.
        page = self._page()
        self.assertIn("answer.data.user_code", page)
        self.assertIn("answer.data.verification_uri", page)
        self.assertIn("Math.max(1, answer.data.interval || 5) * 1000", page)
        self.assertIn("The grant expired unapproved — begin again.", page)
        self.assertIn("The grant stands refused.", page)

    def test_the_sign_out_stands_alone_at_the_door(self):
        # Signed in, the card carries the owner's name
        # and one act: sign out. Nothing else stands in
        # the signed-in card — no second control, no
        # settings, no desk's business.
        page = self._page()
        card = page.split("if (ownerName) {")[1].split("} else {")[0]
        self.assertIn("Signed in as ", card)
        self.assertIn('id="doorlogout">Sign out</button>', card)
        self.assertEqual(card.count("<button"), 2)  # close + sign out
        self.assertNotIn("textarea", card)
        self.assertNotIn("select", card)

    def test_the_notes_box_stands_in_the_work_panel(self):
        # The intake stands at the Work panel's head,
        # under the session it rides: the box, the drop
        # act, and the read-back with each note's home
        # and standing.
        page = self._page()
        self.assertIn('<section id="notesslot"><h3>Owner notes</h3>', page)
        self.assertIn("INTAKE_URL", page)
        self.assertIn("The note stands in the record.", page)
        self.assertIn("n.homed_ref", page)
        work = page.split("function panelWork()")[1].split("function wireWork")[0]
        self.assertLess(work.index("notesslot"), work.index("The session"))
