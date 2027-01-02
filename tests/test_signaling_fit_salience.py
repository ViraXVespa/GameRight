"""The signaling fit suite: salience, rendered — the
transient emphasis on the movements that matter
(GR #3215; its notes stand in
tests/signalingfitnotes_a.py)."""
import time

from signalingfitkit import SignalingFitFixture
import signalingfitdocs as docs


def _row_with(page, needle: str) -> dict:
    return page.evaluate("""(needle) => {
      const rows = [...document.querySelectorAll('.panel .rows li')];
      const hit = rows.find((li) => li.textContent.includes(needle));
      if (!hit) return {found: false};
      return {found: true,
        salient: hit.classList.contains('salient'),
        tagged: hit.textContent.includes('just moved'),
        until: hit.getAttribute('data-salient-until')};
    }""", needle)


class SignalingFitSalienceTests(SignalingFitFixture):
    def test_the_emphasized_classes_stand_out_in_the_work_flow(self):
        holder = {"document": docs.salience_document()}
        page = self._open(holder)
        try:
            self._open_panel(page, "work")
            blocker = _row_with(page, "GameRight#200 entered")
            self.assertTrue(blocker["found"])
            self.assertTrue(blocker["salient"])
            self.assertTrue(blocker["tagged"])
            self.assertIsNotNone(blocker["until"])
            landing = _row_with(page, "GameRight#199 has settled")
            self.assertTrue(landing["salient"])
            self.assertTrue(landing["tagged"])
            stopped = _row_with(page, "gr-200-fresh stopped")
            self.assertTrue(stopped["salient"])
        finally:
            page.close()

    def test_what_stands_outside_the_classes_stays_plain(self):
        holder = {"document": docs.salience_document()}
        page = self._open(holder)
        try:
            self._open_panel(page, "work")
            # A blocker past the bound: the movement
            # stands in the record, plain.
            aged = _row_with(page, "GameRight#198 entered")
            self.assertTrue(aged["found"])
            self.assertFalse(aged["salient"])
            self.assertFalse(aged["tagged"])
            # A principal's comment inside the bound:
            # plain by design — her standing voice is
            # the common case, not the mattering one.
            comment = _row_with(page, "the Author commented")
            self.assertTrue(comment["found"])
            self.assertFalse(comment["salient"])
            # An ordinary movement inside the bound:
            # plain by design.
            started = _row_with(page, "gr-201-quiet started")
            self.assertTrue(started["found"])
            self.assertFalse(started["salient"])
        finally:
            page.close()

    def test_the_stop_and_the_death_stand_out_in_triggers(self):
        holder = {"document": docs.salience_document()}
        page = self._open(holder)
        try:
            self._open_panel(page, "triggers")
            stop = _row_with(page, "gr-200-fresh — stopped")
            self.assertTrue(stop["found"])
            self.assertTrue(stop["salient"])
            self.assertTrue(stop["tagged"])
            death = _row_with(page, "session-fresh-death")
            self.assertTrue(death["salient"])
            self.assertTrue(death["tagged"])
            old = _row_with(page, "session-old-death")
            self.assertTrue(old["found"])
            self.assertFalse(old["salient"])
            silence = _row_with(page, "open-course-silence")
            self.assertTrue(silence["found"])
            self.assertFalse(silence["salient"])
        finally:
            page.close()

    def test_the_stopped_workers_mark_wears_the_ring(self):
        holder = {"document": docs.salience_document()}
        page = self._open(holder)
        try:
            ring = page.evaluate("""() => {
              const node = document.querySelector(
                '[data-node="worker:gr-200-fresh"]');
              const other = document.querySelector(
                '[data-node="worker:gr-201-quiet"]');
              return {
                ring: !!(node && node.querySelector(
                  'circle.salient-ring')),
                other: !!(other && other.querySelector(
                  'circle.salient-ring'))};
            }""")
            self.assertTrue(ring["ring"])
            self.assertFalse(ring["other"])
        finally:
            page.close()

    def test_the_authors_fresh_word_stands_out_in_the_strip(self):
        holder = {"document": docs.salience_document()}
        page = self._open(holder)
        try:
            facts = page.evaluate("""() => {
              const texts = [...document.querySelectorAll(
                '#direction .dtext')];
              return texts.map((p) => ({
                body: p.textContent,
                salient: p.classList.contains('salient'),
                tagged: p.textContent.includes('just moved')}));
            }""")
            self.assertEqual(len(facts), 2)
            fresh = [f for f in facts
                     if "the fresh word" in f["body"]][0]
            aged = [f for f in facts
                    if "an earlier word" in f["body"]][0]
            self.assertTrue(fresh["salient"])
            self.assertTrue(fresh["tagged"])
            self.assertFalse(aged["salient"])
        finally:
            page.close()

    def test_the_emphasis_ages_out_without_a_reload(self):
        holder = {"document": docs.salience_document()}
        page = self._open(holder)
        try:
            self._open_panel(page, "work")
            before = _row_with(page, "GameRight#200 entered")
            self.assertTrue(before["salient"])
            # The page's own tick ages the emphasis:
            # carry the reader's clock past the bound
            # and the gold stands down on its own —
            # no reload, no new document.
            future = int(time.time() * 1000) + 16 * 60 * 1000
            page.evaluate(
                "(ms) => { Date.now = () => ms; }", future)
            page.wait_for_timeout(1600)
            after = _row_with(page, "GameRight#200 entered")
            self.assertTrue(after["found"])
            self.assertFalse(after["salient"])
            self.assertFalse(after["tagged"])
            rings = page.evaluate("""() =>
              document.querySelectorAll(
                '[data-salient-until]').length""")
            self.assertEqual(rings, 0)
        finally:
            page.close()

    def test_the_key_states_the_rule_and_the_bound(self):
        holder = {"document": docs.salience_document()}
        page = self._open(holder)
        try:
            key = page.inner_text(".key")
            self.assertIn("just moved", key)
            self.assertIn("last 15 minutes", key)
            self.assertIn("fades by itself", key)
        finally:
            page.close()
