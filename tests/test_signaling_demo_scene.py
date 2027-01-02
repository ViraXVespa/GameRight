"""The signaling demo suite (its notes stand in tests/signalingdemonotes_a.py and tests/signalingdemonotes_b.py)."""
from signalingdemokit import *  # noqa: F401,F403
from signalingdemokit import SignalingPageFixture


class SignalingDemoSceneTests(SignalingPageFixture):
    def test_the_scene_is_rooted_at_the_author(self):
        # GR #3214: the scene's root is the Author, her
        # picture served from the record's own assets
        # (GR #3074's page leg) — never a drawn likeness.
        page = self._page()
        self.assertIn('kind: "author", name: "Vira"', page)
        self.assertIn('assetUrl("owner", "github-avatar")', page)
        self.assertIn("Vira — the Author", page)

    def test_surfaces_stand_from_their_enrolments(self):
        # A surface stands where its enrolment stands:
        # an expired or revoked enrolment does not stand,
        # and a persona hangs from the surface the record
        # names as its host.
        page = self._page()
        self.assertIn('e.standing === "enrolled" || e.standing === "renewed"',
                      page)
        self.assertIn('e.kind === "persona"', page)
        self.assertIn("p.host === e.surface", page)

    def test_desks_hang_from_muse_and_workers_from_desks(self):
        # The desks stand beneath Muse, the surface their
        # enrolment stands under; a worker stands beneath
        # the desk its own row names, parented or not — a
        # root worker is placed by its desk's name, never
        # skipped (the GR #2008 species, in the new form).
        page = self._page()
        self.assertIn('e.surface === "muse"', page)
        self.assertIn("byDesk.get(d.name)", page)
        self.assertIn("w.desk_name || \"\"", page)

    def test_inactive_desks_are_hidden_and_dead_workers_absent(self):
        # A desk quiet in the record's own window with no
        # worker standing is hidden unless the reader asks
        # to see it; the view the page binds carries only
        # standing workers, so a dead worker stands nowhere.
        page = self._page()
        self.assertIn("d.stale && mine.length === 0 && !showInactiveDesks",
                      page)
        self.assertIn("let showInactiveDesks = false;", page)

    def test_workers_carry_their_protocol_letters(self):
        # A worker's assignment steps stand under its mark
        # as letters — the steps of its protocol it stands
        # on — read from the row the layer states.
        page = self._page()
        self.assertIn("w.assignment_steps", page)
        self.assertIn('r.assignment_steps', page)
        self.assertIn("the steps of its protocol it stands on", page)

    def test_the_desk_palette_stands_named(self):
        # Desks by their stated colours, workers in shades
        # of their desk's colour; a desk the table does not
        # know takes a spare hue by hash.
        page = self._page()
        self.assertIn("const DESK_TABLE = [", page)
        self.assertIn("const SPARE_HUES", page)
        self.assertIn("SHADE_STEPS", page)

    def test_the_key_stands_in_the_open(self):
        # The cold-visitor cure (GR #3030): the symbols'
        # key stands on the floor, in the open — no toggle
        # hides it, and no legend button stands anywhere.
        page = self._page()
        self.assertIn('aria-label="The key to the scene"', page)
        self.assertNotIn("legendbtn", page)
        self.assertNotIn("legendpop", page)
        self.assertIn("pulsing", page)
        self.assertIn("a red bar", page)

    def test_the_glance_is_derived_from_standing_fields(self):
        # Working / blocked / done, from the record's own
        # fields at the asking: blocked where an open flag
        # stop names the worker or a standing condition's
        # key names the worker or its work; done stands in
        # Completed. No stored glance column is read and
        # no state is invented.
        page = self._page()
        self.assertIn("function workerGlance(state, w, blocked)", page)
        self.assertIn('blocked.has("w:" + w.name)', page)
        self.assertIn('blocked.has("k:" + w.current_item)', page)
        self.assertIn('return "working";', page)

    def test_the_scene_fits_by_its_own_frame(self):
        # The tree is laid out by the vendored tidy tree
        # and scaled by its viewBox: the whole scene
        # stands in the tree's area at once, and no scroll
        # stands in either direction.
        page = self._page()
        self.assertIn("d3.tree().nodeSize([108, 120])", page)
        self.assertIn('viewBox: "0 0 " + width + " " + height', page)
        self.assertIn('svgEl("svg"', page)
