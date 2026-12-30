from signalingfitkit import *  # noqa: F401,F403
from signalingfitkit import SignalingFitFixture
from signalingfitfeeds_a import *  # noqa: F401,F403
from signalingfitfeeds_b import *  # noqa: F401,F403
from signalingfitfeeds_c import *  # noqa: F401,F403
from signalingfitfeeds_d import *  # noqa: F401,F403
from signalingfitfeeds_e import *  # noqa: F401,F403
from signalingfitfeeds_f import *  # noqa: F401,F403
from signalingfitfeeds_g import *  # noqa: F401,F403
from signalingfitfeeds_h import *  # noqa: F401,F403
from signalingfitfeeds_i import *  # noqa: F401,F403


class SignalingFit01Tests(SignalingFitFixture):
    def test_tree_region_never_scrolls_at_phone_size(self):
        holder = {"feed": live_shaped_feed()}
        page = self._open(holder)
        try:
            # The full-set scene is the specimen: the fit
            # carries the whole graph at phone size (the
            # fresh view's default set is the layer test's
            # specimen, GR #1464).
            self._stand_full_set(page)
            facts = self._fit_facts(page)
            self.assertGreaterEqual(facts["nodes"], 25)
            self.assertLessEqual(facts["scrollW"], facts["clientW"])
            self.assertLessEqual(facts["scrollH"], facts["clientH"])
            self.assertEqual(facts["outside"], 0)
            self.assertLess(facts["scale"], 1)
            self.assertLessEqual(facts["docW"], facts["winW"] + 1.5)
        finally:
            page.close()

    def test_fit_recomputes_on_a_set_change(self):
        holder = {"feed": live_shaped_feed(tall=14)}
        page = self._open(holder)
        try:
            # The full-set scene is the specimen, on both
            # sides of the change (GR #1464: the fresh
            # view's defaults stand the layers down, and
            # the reload resets them, so the set is stood
            # again after it).
            self._stand_full_set(page)
            first = self._fit_facts(page)
            holder["feed"] = live_shaped_feed(tall=24)
            page.set_content(self._html)
            # The wait judges the new set itself, not a
            # count the standing content can already
            # satisfy: the tall set's last worker stands
            # only in the new feed, so the wait cannot
            # fire on pre-reload content (GR #1432).
            page.wait_for_selector("#tree [data-node]",
                                   timeout=15000)
            page.wait_for_timeout(700)
            self._stand_full_set(page)
            page.wait_for_function(
                "document.querySelector("
                "'#tree [data-node=\"worker:DepthDriver|dd-w24\"]')",
                timeout=15000)
            page.wait_for_timeout(700)
            grown = self._fit_facts(page)
            self.assertLess(grown["scale"], first["scale"])
            self.assertLessEqual(grown["scrollW"], grown["clientW"])
            self.assertLessEqual(grown["scrollH"], grown["clientH"])
            self.assertEqual(grown["outside"], 0)
        finally:
            page.close()

    def test_fit_recomputes_on_a_viewport_change(self):
        holder = {"feed": wide_shaped_feed()}
        page = self._open(holder)
        try:
            first = self._fit_facts(page)
            page.set_viewport_size({"width": 740, "height": 360})
            page.wait_for_timeout(900)
            turned = self._fit_facts(page)
            self.assertNotEqual(turned["scale"], first["scale"])
            self.assertLessEqual(turned["scrollW"], turned["clientW"])
            self.assertLessEqual(turned["scrollH"], turned["clientH"])
            self.assertEqual(turned["outside"], 0)
        finally:
            page.close()

    # Retired with the system it judged (GR #2894): the
    # phase bands ordered the sequence by a worker's
    # STATED phase, a carriage of the page's fold over the
    # feed's movements. The read layer's worker rows state
    # no phase — the standing page derives a phase from
    # the record's own evidence alone — so the banding by
    # statement stands nowhere in the standing lives. Its
    # specimen (test_phase_bands_order_the_sequence)
    # retired in the same act; the gap is named on
    # GR #2894's record.

    # Retired with the system it judged (GR #2894): the
    # flyout's "stated by the worker" phase line stood on
    # the fold's stated-phase carriage, which the read
    # layer's rows do not carry. Its specimen
    # (test_the_flyout_names_the_phase_and_its_kind)
    # retired in the same act; the derived half of its
    # subject stands covered by the page's own derived
    # read wherever a worker's record carries the
    # evidence for it.

    # Retired with the system it judged (GR #2894): the
    # derived phase's evidence rules were the fold's — a
    # worker's own movements past its start read as
    # implement, a standing PR tied by its title read as
    # prove. The domain record carries neither the direct
    # movements nor the title tie, and the read layer
    # states no phase on its worker rows. Its specimen
    # (test_the_derived_phase_reads_the_workers_own_
    # movement) retired in the same act; the gap is
    # named on GR #2894's record.
