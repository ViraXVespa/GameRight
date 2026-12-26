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


class SignalingFit03Tests(SignalingFitFixture):
    def test_the_card_is_light_and_its_state_stays_inside_it(self):
        holder = {"feed": live_shaped_feed()}
        page = self._open(holder)
        try:
            self._stand_full_set(page)
            facts = page.evaluate("""() => {
              const panel = document.getElementById('nodepanel');
              const read = sel => {
                const g = document.querySelector(sel);
                g.dispatchEvent(new MouseEvent('click',
                  {bubbles: true}));
                const pr = panel.getBoundingClientRect();
                const sr = panel.querySelector('.state')
                  .getBoundingClientRect();
                return {
                  width: pr.width,
                  role: !!panel.querySelector('.npanel-role'),
                  stateInside: sr.left >= pr.left - 1 &&
                    sr.right <= pr.right + 1 &&
                    sr.top >= pr.top - 1 &&
                    sr.bottom <= pr.bottom + 1
                };
              };
              return {
                worker: read(
                  '[data-node="worker:DepthDriver|dd-w14"]'),
                tenant: read('[data-node="gpu:gpu-tenant:job-tenant"]')
              };
            }""")
            # The lightened card (#1242): the page's light
            # measures in place of the slab's, no role word
            # standing in the head, and the state word inside
            # the card on every card — never clipped at its
            # edge, as the finding's capture showed it
            # ("QUEUED FOR TH…" past the card's edge).
            for card in (facts["worker"], facts["tenant"]):
                self.assertLessEqual(card["width"], 272)
                self.assertFalse(card["role"])
                self.assertTrue(card["stateInside"])
        finally:
            page.close()

    def test_the_card_says_a_restated_line_once(self):
        holder = {"feed": restating_feed()}
        page = self._open(holder)
        try:
            facts = page.evaluate("""() => {
              const panel = document.getElementById('nodepanel');
              const tap = sel => {
                const g = document.querySelector(sel);
                g.dispatchEvent(new MouseEvent('click',
                  {bubbles: true}));
                return panel.textContent;
              };
              return {
                echo: tap('[data-node="worker:GameRight|w-echo"]'),
                distinct: tap(
                  '[data-node="worker:GameRight|w-distinct"]')
              };
            }""")
            # One saying of the same text (#1242): a worker
            # whose current activity restates its line sees
            # the text once on its card, with no "Now:" line
            # repeating it; a worker whose activity says
            # something the line does not keeps its "Now:".
            self.assertEqual(
                facts["echo"].count("Tuning the bar run"), 1)
            self.assertNotIn("Now:", facts["echo"])
            self.assertIn("Now: Edited the cure in",
                          facts["distinct"])
        finally:
            page.close()

    def test_the_card_shows_the_lines_remainder(self):
        holder = {"feed": prefixing_feed()}
        page = self._open(holder)
        try:
            facts = page.evaluate("""() => {
              const panel = document.getElementById('nodepanel');
              const tap = sel => {
                const g = document.querySelector(sel);
                g.dispatchEvent(new MouseEvent('click',
                  {bubbles: true}));
                const line = panel.querySelector('.vline');
                return {
                  text: panel.textContent,
                  line: line ? line.textContent : ''
                };
              };
              return {
                prefix: tap('[data-node="worker:GameRight|w-prefix"]'),
                differ: tap('[data-node="worker:GameRight|w-differ"]'),
                empty: linePastLabel('Same words', 'Same words'),
                rest: linePastLabel('Label', 'Label — the rest'),
                whole: linePastLabel('Label', 'Other line')
              };
            }""")
            # The opening stands once (#1271): the head
            # carries the label, and the line under it is
            # only the remainder. A card whose label and
            # line differ keeps both whole.
            self.assertEqual(
                facts["prefix"]["text"].count(
                    "DD #2340 smoke corpus v2 BAR RUN"), 1)
            self.assertEqual(
                facts["prefix"]["line"], "15 specimens")
            self.assertIn("A different label",
                          facts["differ"]["text"])
            self.assertEqual(
                facts["differ"]["line"],
                "The line says something else")
            self.assertEqual(facts["empty"], "")
            self.assertEqual(facts["rest"], "the rest")
            self.assertEqual(facts["whole"], "Other line")
        finally:
            page.close()
