from signalingdemokit import *  # noqa: F401,F403
from signalingdemokit import SignalingPageFixture


class SignalingDemoPageBatchTests(SignalingPageFixture):
    def test_roots_stand_placed_as_roots_in_the_fold_and_the_counts(self):
        # GR #2008: the domain fold, the prepared counts,
        # and the Work panel admit every open worker — a
        # parented seat under the parent the record names,
        # a root at the desk its own row names. The skips
        # that hid the roots stand nowhere in the page.
        page = self._page()
        self.assertNotIn('w.parent_id == null) continue', page)
        self.assertNotIn('parent_id != null) workers += 1', page)
        self.assertIn(
            'if (w.standing !== "open") continue;', page)

    def test_the_domain_adapter_states_the_rows_door(self):
        # GR #2011: the domain worker record's stated
        # door is the door the served row states — the
        # fold the journal life takes from its
        # lifecycles — never the hardcoded empty string
        # that starved the scene's banding. The phase
        # stays unstated: no phase stands in the domain
        # supply.
        page = self._page()
        self.assertIn('statedDoor: w.door || ""', page)
        self.assertNotIn('statedPhase: "", statedDoor: ""', page)

    def test_a_stale_seats_state_word_is_its_stale_standing(self):
        # GR #1950: the state word the card's head prints
        # and the desk's state derives from is the stale
        # standing the row states — never "working" over
        # a quiet seat.
        page = self._page()
        self.assertIn(
            'if (w.stale) return { cls: "wait", word: "stale", item: cur };',
            page)

    def test_the_worker_card_states_the_stale_standing_and_its_ground(self):
        # GR #1950: the card's own lines state the stale
        # standing, the quiet's duration, and the quiet's
        # ground — or the ground's absence, plainly, where
        # the row states none (GR #1947's ground test).
        page = self._page()
        self.assertIn('"Stale" + quietSuffix(w.staleSince)', page)
        self.assertIn(
            '", and no ground for the quiet stands on its record"',
            page)

    def test_the_work_panel_states_the_stale_standing_beside_the_name(self):
        # GR #1950: the standing list names a stale seat
        # as stale, in the flag stop's form, beside its
        # name — not indistinguishable from a working one.
        page = self._page()
        self.assertIn(
            '"stale" + quietSuffix(w.stale_since)', page)
        self.assertIn(
            '", no ground for the quiet on its record"', page)

    def test_the_boot_retries_end_at_a_stated_limit_with_an_honest_face(self):
        # GR #2015: the boot's passes are counted and end
        # at the stated limit; the face at the end states
        # what is wrong in the domain answer's own terms.
        # The domain try's failure falls to the state
        # form's try once — it never re-enters itself.
        page = self._page()
        self.assertIn('const BOOT_PASS_LIMIT = 3;', page)
        self.assertIn('function bootDown()', page)
        self.assertIn(
            '"The signal serve could not be reached'
            ' — nothing on this page is current."', page)
        self.assertIn(
            '"The serve answered in a shape this page does'
            ' not read — nothing here is current."', page)
        self.assertIn('feedMode = "statefall";', page)
        self.assertNotIn(
            'if (feedMode !== "domain-try") return;\n'
            '        feedMode = "start";', page)

    def test_no_panel_bind_stands_before_a_life_stands(self):
        # GR #2015: the prepared poll holds the panels'
        # first bind while the boot is still trying its
        # lives; the bind follows the standing supply when
        # a life engages.
        page = self._page()
        self.assertIn('No bind before a life stands (GR #2015)',
                      page)
        self.assertIn('feedMode === "statefall"', page)
