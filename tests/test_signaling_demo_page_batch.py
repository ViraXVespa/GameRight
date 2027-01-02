"""The signaling demo suite (its notes stand in tests/signalingdemonotes_a.py and tests/signalingdemonotes_b.py)."""
from signalingdemokit import *  # noqa: F401,F403
from signalingdemokit import SignalingPageFixture


class SignalingDemoRecordTests(SignalingPageFixture):
    def test_roots_stand_placed_by_their_desk(self):
        # GR #2008's species, in the rebuilt form: a
        # worker whose row names no parent still stands —
        # placed under the desk its own row names, in the
        # scene and in the counts. No skip on parentage
        # stands anywhere in the page.
        page = self._page()
        self.assertNotIn("parent_id == null) continue", page)
        self.assertNotIn("parent_id", page)
        self.assertIn("byDesk.get(key)", page)
        self.assertIn("w.desk_name || \"\"", page)

    def test_the_worker_record_states_its_door(self):
        # GR #2011's species: the door a worker's flyout
        # names is the door its served row states —
        # read from the row, never a hardcoded blank.
        page = self._page()
        self.assertIn('["door", r.door || null]', page)
        self.assertNotIn('door: ""', page)

    def test_a_quiet_seat_reads_quiet_never_working(self):
        # GR #1950's species: a stale row's standing is
        # stated as quiet — on its desk's face, in its
        # flyout with the quiet's ground (the last
        # movement's moment) — and never painted as
        # working: the breathing mark stands only on a
        # working glance.
        page = self._page()
        self.assertIn('d.row.stale ? "quiet — " : ""', page)
        self.assertIn('"quiet — no movement inside the record\'s own window',
                      page)
        self.assertIn('d.glance === "working" ? "mark-working" : ""', page)

    def test_the_counts_admit_every_standing_worker(self):
        # The floor's counts read the layer's extents —
        # every standing desk and worker the record
        # carries, roots included — never a fold the
        # page recomputes from a subset.
        page = self._page()
        self.assertIn("const ext = s.extents || { workers: 0, desks: 0, stopped: 0 };",
                      page)
        self.assertIn("[ext.desks,", page)
        self.assertIn("[ext.workers,", page)

    def test_the_boot_failure_states_what_is_wrong(self):
        # GR #2015's species: a boot that cannot stand
        # the page states the failure on its face in
        # plain words — the reach failure and the shape
        # failure named apart — and keeps trying; no
        # standing loading line swallows either.
        page = self._page()
        self.assertIn("This page could not reach the house's record.", page)
        self.assertIn("The record answered in a shape this page does not read.",
                      page)
        self.assertIn("setTimeout(gather, 5000);", page)
