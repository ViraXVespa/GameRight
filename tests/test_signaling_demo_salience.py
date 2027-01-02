"""The signaling demo suite (its notes stand in tests/signalingdemonotes_a.py and tests/signalingdemonotes_b.py)."""
from signalingdemokit import *  # noqa: F401,F403
from signalingdemokit import SignalingPageFixture


class SignalingDemoSalienceTests(SignalingPageFixture):
    def test_the_bound_stands_stated_in_the_page(self):
        # Salience's bound (GR #3215): fifteen minutes
        # from the movement's moment, one bound for
        # every class, computed at the render — the
        # constant stands in the page and the key
        # states it in plain words beside the other
        # marks' meanings.
        page = self._page()
        self.assertIn("const SALIENT_BOUND_MS = 15 * 60 * 1000;",
                      page)
        self.assertIn("last 15 minutes", page)
        self.assertIn('"just moved"', page)
        self.assertIn("the gold fades by itself", page)

    def test_the_classes_discriminate_on_typed_fields(self):
        # The derivation reads a flow row's stream and
        # kind, never its prose: the emphasized flow
        # classes are the blocker-card and
        # worker-stopped wakes and the pr.settled
        # delivery, named as typed values.
        page = self._page()
        flow = page.split("function salientFlow(f)")[1] \
            .split("function ageSalience")[0]
        self.assertIn('f.stream === "wake"', flow)
        self.assertIn('f.kind === "blocker-card"', flow)
        self.assertIn('f.kind === "worker-stopped"', flow)
        self.assertIn('f.stream === "delivery"', flow)
        self.assertIn('f.kind === "pr.settled"', flow)
        self.assertNotIn("gist", flow)
        self.assertNotIn("detail", flow)
        self.assertNotIn("payload", flow)
        self.assertNotIn("principal-comment", flow)

    def test_the_death_reads_the_conditions_kind(self):
        # A death's emphasis stands on the condition's
        # own line, discriminated on the condition's
        # kind and its since — the record names the
        # death there, and no scene mark is invented
        # for a worker the scene does not carry.
        page = self._page()
        self.assertIn('c.condition === "died-unexpectedly"',
                      page)
        self.assertIn("salientUntil(c.since)", page)

    def test_direction_salience_rides_the_carrying(self):
        # Direction emphasizes only as it is carried:
        # the derivation reads the texts the answer
        # carries, each at its own moment — no member,
        # no emphasis, and nothing retro-shown.
        page = self._page()
        self.assertIn("salientUntil(t.created_at)", page)

    def test_the_emphasis_is_never_stored(self):
        # Salience keeps no state of its own: no page
        # storage, no write of any kind in the aging —
        # the tick only removes a class, a tag, and an
        # attribute, or the ring itself.
        page = self._page()
        self.assertNotIn("localStorage", page)
        self.assertNotIn("sessionStorage", page)
        aging = page.split("function ageSalience()")[1] \
            .split("function sceneData")[0]
        self.assertIn('classList.remove("salient")', aging)
        self.assertIn("data-salient-until", aging)
        self.assertNotIn("fetch(", aging)
