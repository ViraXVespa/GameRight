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


class SignalingFit04Tests(SignalingFitFixture):
    def test_door_bands_group_the_sequence_door_first(self):
        holder = {"feed": door_shaped_feed()}
        # The feed opens at 480x900 CSS px, not the
        # default 360x800: the triggers branch (#1233)
        # deepened this feed's tree past what the fit's
        # shallow band holds at phone size, so the specimen
        # re-opens where the feed stands shallow again.
        # Measured on the rendered page: the fit on this
        # feed binds on height — at 480 wide and 800 tall
        # the scale stands at 0.585 with the labels thinned
        # away; at 900 tall it stands at 0.665 and both
        # labels stand. The banding assertions below stand
        # unchanged; the larger opening is the branch's
        # recorded cost.
        page = self._open(holder, width=480, height=900)
        try:
            facts = page.evaluate("""() => {
              const facts = { scale: treeFit.s, workers: {}, labels: [] };
              for (const id of ["GameRight|w-chain-b",
                                "GameRight|w-chain-a",
                                "GameRight|w-signal-a",
                                "GameRight|w-loose"]) {
                const g = document.querySelector(
                  '[data-node="worker:' + id + '"]');
                const r = g.querySelector('.shape')
                  .getBoundingClientRect();
                facts.workers[id] = {
                  top: r.top, cx: r.left + r.width / 2,
                  door: g.getAttribute("data-door"),
                  phase: g.getAttribute("data-phase")
                };
              }
              for (const t of document.querySelectorAll(
                  '#tree .doorlabel')) {
                const r = t.getBoundingClientRect();
                facts.labels.push({
                  text: t.textContent,
                  cx: r.left + r.width / 2,
                  bottom: r.bottom
                });
              }
              return facts;
            }""")
            w = facts["workers"]
            # The fit stands shallow here, so the labels stand.
            self.assertGreaterEqual(facts["scale"], 0.62)
            # Door first: the chain's two workers stand
            # together at the sequence's head — side by side
            # in the head row, its gather at its prove's
            # left, the phase composing inside the door's
            # band — then the family's worker and the
            # door-less worker in the row below, the
            # door-less at the right though it started last
            # and reads gather: no door, no band.
            self.assertAlmostEqual(w["GameRight|w-chain-b"]["top"],
                                   w["GameRight|w-chain-a"]["top"],
                                   delta=2)
            self.assertLess(w["GameRight|w-chain-b"]["cx"],
                            w["GameRight|w-chain-a"]["cx"])
            self.assertLess(w["GameRight|w-chain-a"]["top"],
                            w["GameRight|w-signal-a"]["top"])
            self.assertAlmostEqual(w["GameRight|w-signal-a"]["top"],
                                   w["GameRight|w-loose"]["top"],
                                   delta=2)
            self.assertLess(w["GameRight|w-signal-a"]["cx"],
                            w["GameRight|w-loose"]["cx"])
            self.assertEqual(w["GameRight|w-chain-a"]["door"],
                             "the rename chain")
            # The phase value that stood here (the worker's
            # stated "prove") was the fold's stated-phase
            # carriage, retired with the feed life
            # (GR #2894): the read layer's worker rows state
            # no phase, and the page derives the phase from
            # the record's evidence alone. The door facts
            # above are the specimen's standing half — the
            # door stands on the worker's row, as the layer
            # states it (GR #2011).
            self.assertEqual(w["GameRight|w-signal-a"]["door"],
                             "the signal family")
            self.assertIsNone(w["GameRight|w-loose"]["door"])
            # One label per door, each standing at its
            # head's own place above its band's first
            # worker; the door-less worker heads no band and
            # no label stands over it.
            labels = facts["labels"]
            self.assertEqual(
                sorted(lb["text"] for lb in labels),
                ["the rename chain", "the signal family"])
            heads = {"the rename chain": w["GameRight|w-chain-b"],
                     "the signal family": w["GameRight|w-signal-a"]}
            for lb in labels:
                head = heads[lb["text"]]
                self.assertLess(abs(lb["cx"] - head["cx"]), 3)
                self.assertLess(lb["bottom"], head["top"] + 2)
        finally:
            page.close()

    def test_grouping_is_per_desk(self):
        holder = {"feed": door_two_desk_feed()}
        page = self._open(holder)
        try:
            self._stand_full_set(page)
            facts = page.evaluate("""() => {
              const facts = { workers: {} };
              for (const id of ["GameRight|w-chain-b",
                                "GameRight|w-chain-a",
                                "GameRight|w-signal-a",
                                "DepthDriver|w-dd-chain"]) {
                const g = document.querySelector(
                  '[data-node="worker:' + id + '"]');
                const r = g.querySelector('.shape')
                  .getBoundingClientRect();
                facts.workers[id] = {
                  top: r.top, cx: r.left + r.width / 2,
                  door: g.getAttribute("data-door")
                };
              }
              return facts;
            }""")
            w = facts["workers"]
            # The same door name bands in both desks, and
            # gathers nobody across: the DepthDriver worker
            # carries the chain's name and stands in its own
            # desk's place, its centre a desk away from
            # GameRight's workers, while GameRight's
            # sequence keeps its door-first order around it
            # — the chain's pair in the head row, the
            # family's worker in the row below.
            self.assertEqual(w["DepthDriver|w-dd-chain"]["door"],
                             "the rename chain")
            self.assertGreater(
                abs(w["DepthDriver|w-dd-chain"]["cx"] -
                    w["GameRight|w-chain-b"]["cx"]), 30)
            self.assertAlmostEqual(w["GameRight|w-chain-b"]["top"],
                                   w["GameRight|w-chain-a"]["top"],
                                   delta=2)
            self.assertLess(w["GameRight|w-chain-b"]["cx"],
                            w["GameRight|w-chain-a"]["cx"])
            self.assertLess(w["GameRight|w-chain-a"]["top"],
                            w["GameRight|w-signal-a"]["top"])
        finally:
            page.close()

    def test_the_flyout_names_the_door(self):
        holder = {"feed": door_shaped_feed()}
        page = self._open(holder)
        try:
            text = page.evaluate("""() => {
              const g = document.querySelector(
                '[data-node="worker:GameRight|w-chain-a"]');
              g.dispatchEvent(new MouseEvent('click', {bubbles: true}));
              return document.getElementById('nodepanel').textContent;
            }""")
            self.assertIn(
                "Door: the rename chain — stated by the dispatching desk",
                text)
            text = page.evaluate("""() => {
              const g = document.querySelector(
                '[data-node="worker:GameRight|w-loose"]');
              g.dispatchEvent(new MouseEvent('click', {bubbles: true}));
              return document.getElementById('nodepanel').textContent;
            }""")
            self.assertNotIn("Door:", text)
        finally:
            page.close()
