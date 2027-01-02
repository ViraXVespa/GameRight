"""The signaling fit suite: the scene's fit and grammar,
rendered (its notes stand in tests/signalingfitnotes_a.py)."""
from signalingfitkit import SignalingFitFixture
import signalingfitdocs as docs


class SignalingFitSceneTests(SignalingFitFixture):
    def test_tree_region_never_scrolls_at_phone_size(self):
        holder = {"document": docs.house_document()}
        page = self._open(holder)
        try:
            facts = self._fit_facts(page)
            self.assertGreaterEqual(facts["nodes"], 11)
            self.assertLessEqual(facts["scrollW"], facts["clientW"])
            self.assertLessEqual(facts["scrollH"], facts["clientH"])
            self.assertEqual(facts["outside"], 0)
            self.assertLessEqual(facts["docW"], facts["winW"] + 1.5)
        finally:
            page.close()

    def test_a_tall_set_fits_the_same_way(self):
        holder = {"document": docs.tall_document(24)}
        page = self._open(holder)
        try:
            facts = self._fit_facts(page)
            self.assertGreaterEqual(facts["nodes"], 26)
            self.assertLessEqual(facts["scrollW"], facts["clientW"])
            self.assertLessEqual(facts["scrollH"], facts["clientH"])
            self.assertEqual(facts["outside"], 0)
        finally:
            page.close()

    def test_the_fit_recomputes_on_a_set_change(self):
        holder = {"document": docs.house_document()}
        page = self._open(holder)
        try:
            holder["document"] = docs.tall_document(24)
            # The wake channel is aborted in the kit, so
            # the page's named fallback poll re-reads —
            # the wait judges the new set itself.
            page.wait_for_selector(
                '[data-node="worker:dd-w23"]', timeout=25000)
            page.wait_for_timeout(500)
            facts = self._fit_facts(page)
            self.assertGreaterEqual(facts["nodes"], 26)
            self.assertEqual(facts["outside"], 0)
            self.assertLessEqual(facts["scrollW"], facts["clientW"])
        finally:
            page.close()

    def test_the_scene_stands_in_its_grammar(self):
        holder = {"document": docs.house_document()}
        page = self._open(holder)
        try:
            kinds = page.evaluate("""() => {
              const out = {};
              for (const n of document.querySelectorAll(
                  '#tree [data-node]')) {
                out[n.dataset.node] = n.dataset.kind;
              }
              return out;
            }""")
            self.assertEqual(kinds["author:Vira"], "author")
            self.assertEqual(kinds["surface:muse"], "surface")
            self.assertEqual(kinds["surface:grok-bot"], "surface")
            self.assertNotIn("surface:grok-cli", kinds)
            self.assertEqual(kinds["persona:bottie-boop"], "persona")
            self.assertEqual(kinds["desk:GameRight"], "desk")
            self.assertEqual(kinds["worker:gr-100-page"], "worker")
            self.assertEqual(kinds["job:a GPU job"], "job")
            # The quiet desk stands hidden by the reveal.
            self.assertNotIn("desk:WhatDwellsBelow", kinds)
            # The finished worker stands nowhere in the scene.
            self.assertNotIn("worker:gr-99-done", kinds)
        finally:
            page.close()

    def test_the_glance_stands_on_the_marks(self):
        holder = {"document": docs.house_document()}
        page = self._open(holder)
        try:
            marks = page.evaluate("""() => {
              const read = (id) => {
                const n = document.querySelector(
                  '#tree [data-node="' + id + '"]');
                return {
                  working: !!n.querySelector('.mark-working'),
                  bar: !!n.querySelector('.blockedbar')
                };
              };
              return { open: read('worker:gr-100-page'),
                       blocked: read('worker:dd-50-art') };
            }""")
            self.assertTrue(marks["open"]["working"])
            self.assertFalse(marks["open"]["bar"])
            self.assertTrue(marks["blocked"]["bar"])
            self.assertFalse(marks["blocked"]["working"])
        finally:
            page.close()

    def test_the_letters_stand_under_the_worker(self):
        holder = {"document": docs.house_document()}
        page = self._open(holder)
        try:
            letters = page.evaluate("""() => {
              const n = document.querySelector(
                '#tree [data-node="worker:gr-100-page"]');
              const t = n.querySelector('.letters');
              return t ? t.textContent : null;
            }""")
            self.assertEqual(letters, "D U")
        finally:
            page.close()

    def test_inactive_desks_stand_when_the_reader_asks(self):
        holder = {"document": docs.house_document()}
        page = self._open(holder)
        try:
            self._open_panel(page, "settings")
            page.check("#set-inactive")
            page.wait_for_selector(
                '[data-node="desk:WhatDwellsBelow"]',
                timeout=5000)
        finally:
            page.close()

    def test_depth_trims_the_scene(self):
        holder = {"document": docs.house_document()}
        page = self._open(holder)
        try:
            self._open_panel(page, "settings")
            page.click('[data-depth="2"]')
            page.wait_for_timeout(300)
            kinds = page.evaluate("""() => [...document.querySelectorAll(
              '#tree [data-node]')].map(n => n.dataset.kind)""")
            self.assertIn("desk", kinds)
            self.assertNotIn("worker", kinds)
            page.click('[data-depth="0"]')
            page.wait_for_timeout(300)
            kinds = page.evaluate("""() => [...document.querySelectorAll(
              '#tree [data-node]')].map(n => n.dataset.kind)""")
            self.assertEqual(kinds, ["author"])
        finally:
            page.close()

    def test_the_floor_reads_as_the_findings_require(self):
        holder = {"document": docs.house_document()}
        page = self._open(holder)
        try:
            floor = page.inner_text("#floor")
            self.assertIn("This page watches a team of AI workers",
                          floor)
            self.assertIn("desks standing", floor)
            self.assertIn("workers standing", floor)
            self.assertIn("open issues", floor)
            self.assertIn("job queued", floor)
            self.assertIn("a worker", floor)  # the key, in the open
            self.assertIn("pulsing", floor)
            clock = page.inner_text("#clock")
            self.assertRegex(clock, r"^\d{2}:\d{2}:\d{2}$")
            self.assertIn("the record as of", page.inner_text("#asof"))
        finally:
            page.close()

    def test_completed_stands_below_the_scene(self):
        holder = {"document": docs.house_document()}
        page = self._open(holder)
        try:
            done = page.inner_text("#completed")
            self.assertIn("GameRight#99", done)
            self.assertIn("done", done)
            self.assertIn("gr-99-done", done)
            figures = page.inner_text("#figures")
            self.assertIn("workers finished in the last hour", figures)
            self.assertIn("marks recorded", figures)
        finally:
            page.close()
