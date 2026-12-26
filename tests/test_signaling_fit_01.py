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

    def test_phase_bands_order_the_sequence(self):
        holder = {"feed": phase_shaped_feed()}
        page = self._open(holder)
        try:
            facts = page.evaluate("""() => {
              const out = {};
              for (const id of ["w-silent", "w-gather", "w-prove"]) {
                const g = document.querySelector(
                  '[data-node="worker:GameRight|' + id + '"]');
                const r = g.getBoundingClientRect();
                out[id] = {
                  top: r.top, cx: r.left + r.width / 2,
                  phase: g.getAttribute("data-phase"),
                  source: g.getAttribute("data-phase-source")
                };
              }
              return out;
            }""")
            # The bands stand in the loop's order through
            # the desk's sequence: both gather workers (one
            # stated, one derived) before the prove worker,
            # though the prove worker started first and the
            # gather worker last — and the stacking law
            # arranges the whole sequence (#1219), so the
            # two gathers stand side by side in the head
            # row, start order holding left to right within
            # the band, the prove worker in the row below.
            self.assertAlmostEqual(facts["w-silent"]["top"],
                                   facts["w-gather"]["top"],
                                   delta=2)
            self.assertLess(facts["w-silent"]["cx"],
                            facts["w-gather"]["cx"])
            self.assertLess(facts["w-gather"]["top"],
                            facts["w-prove"]["top"])
            self.assertEqual(facts["w-prove"]["phase"], "prove")
            self.assertEqual(facts["w-prove"]["source"], "stated")
            self.assertEqual(facts["w-gather"]["phase"], "gather")
            self.assertEqual(facts["w-gather"]["source"], "stated")
            # The silent worker's phase is the page's derived
            # read, named as its own kind — never a statement,
            # and never Understand.
            self.assertEqual(facts["w-silent"]["phase"], "gather")
            self.assertEqual(facts["w-silent"]["source"], "derived")
        finally:
            page.close()

    def test_the_flyout_names_the_phase_and_its_kind(self):
        holder = {"feed": phase_shaped_feed()}
        page = self._open(holder)
        try:
            text = page.evaluate("""() => {
              const g = document.querySelector(
                '[data-node="worker:GameRight|w-prove"]');
              g.dispatchEvent(new MouseEvent('click', {bubbles: true}));
              return document.getElementById('nodepanel').textContent;
            }""")
            self.assertIn("Phase: Prove — stated by the worker", text)
            text = page.evaluate("""() => {
              const g = document.querySelector(
                '[data-node="worker:GameRight|w-silent"]');
              g.dispatchEvent(new MouseEvent('click', {bubbles: true}));
              return document.getElementById('nodepanel').textContent;
            }""")
            self.assertIn(
                "Phase: Gather — the page's read of its standing work",
                text)
        finally:
            page.close()

    def test_the_derived_phase_reads_the_workers_own_movement(self):
        holder = {"feed": supply_shaped_feed()}
        page = self._open(holder)
        try:
            facts = page.evaluate("""() => {
              const out = {};
              for (const id of ["w-moved", "w-fresh", "w-proving"]) {
                const g = document.querySelector(
                  '[data-node="worker:GameRight|' + id + '"]');
                out[id] = {
                  phase: g.getAttribute("data-phase"),
                  source: g.getAttribute("data-phase-source")
                };
              }
              return out;
            }""")
            # The derivation's evidence is the worker's own
            # record (#1178): a worker whose own movements
            # stand past its start reads implement — though
            # its movements never carry its item's ref — a
            # worker that has only started reads gather, and
            # a standing PR naming the work reads prove. All
            # three are the page's derived read, none stated,
            # and none is Understand.
            self.assertEqual(facts["w-moved"],
                             {"phase": "implement",
                              "source": "derived"})
            self.assertEqual(facts["w-fresh"],
                             {"phase": "gather",
                              "source": "derived"})
            self.assertEqual(facts["w-proving"],
                             {"phase": "prove",
                              "source": "derived"})
        finally:
            page.close()
