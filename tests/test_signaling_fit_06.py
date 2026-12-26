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


class SignalingFit06Tests(SignalingFitFixture):
    def test_the_desk_set_is_the_population_not_the_feed(self):
        # GR #1436: desks never dissolve. The drawn desk set
        # is the declared population — the desks with chats
        # in the house — whatever the feed carries: a desk
        # whose last worker finished stands drawn, empty; a
        # desk the feed never names stands; and a name the
        # fold once keyed forever — a specimen's stamp, the
        # queue poller's job — keys no desk at all.
        holder = {"feed": population_feed()}
        page = self._open(holder)
        try:
            self._stand_full_set(page)
            desks = page.evaluate("""() => [...document
              .querySelectorAll('#tree [data-node^="desk:"]')]
              .map(n => n.getAttribute('data-node'))""")
            # The population stands drawn whole: eight desk
            # nodes, and the ninth — Main Chat — stands as
            # the root itself, the graph's head under its own
            # name, as it always has.
            self.assertEqual(sorted(desks), sorted(
                "desk:" + name for name in (
                    "DepthDriver", "GameRight",
                    "WhatDwellsBelow", "Marketing", "Cutter",
                    "The Critic", "Man on the Street",
                    "Isekai")),
                "the drawn desk set is the population")
            self.assertIsNotNone(page.query_selector(
                '#tree [data-node="root"]'),
                "the main desk stands as the root")
            workers = page.evaluate("""() => [...document
              .querySelectorAll('#tree [data-node^="worker:"]')]
              .map(n => n.getAttribute('data-node'))""")
            self.assertEqual(workers,
                             ["worker:DepthDriver|w-live"],
                             "the finished worker dissolved; "
                             "its desk stands empty")
        finally:
            page.close()

    def test_a_convening_stands_as_its_own_grouping_and_dissolves(self):
        # GR #1350's acceptance, driven: while four desks'
        # workers hold one proceeding open at once, the
        # convening stands as its own grouping — a
        # formation node in the tree, the four participants
        # its children, drawn together around its axis in
        # their own desks' colours — and when the holding
        # ends the formation is gone and the desks' places
        # read back exactly as the same standing set
        # without the convening deals them.
        holder = {"feed": convening_feed(convened=True)}
        page = self._open(holder)
        try:
            self._stand_full_set(page)
            facts = page.evaluate("""() => {
              const nodes = [...nodeById.values()];
              const f = nodes.find(n => n.kind === 'formation');
              if (!f) return { formation: null };
              return {
                formation: { id: f.id, x: f.x, y: f.y,
                  label: f.label },
                children: f.children.map(c => c.id),
                parts: f.children.map(c => ({
                  id: c.id, x: c.x, y: c.y, desk: c.w.desk })),
              };
            }""")
            self.assertIsNotNone(facts["formation"])
            self.assertEqual(
                sorted(facts["children"]),
                sorted(f"worker:{d}|w-conv-{i}" for i, d in
                       enumerate(["DepthDriver", "GameRight",
                                  "WhatDwellsBelow", "Marketing"])))
            f = facts["formation"]
            self.assertEqual(len(facts["parts"]), 4)
            for p in facts["parts"]:
                self.assertGreater(p["y"], f["y"])
                self.assertLessEqual(abs(p["x"] - f["x"]), 60,
                                     "a participant stands away "
                                     "from its convening")
            fit = self._fit_facts(page)
            self.assertLessEqual(fit["scrollW"], fit["clientW"])
            self.assertLessEqual(fit["scrollH"], fit["clientH"])
            self.assertEqual(fit["outside"], 0)
        finally:
            page.close()
        # The dissolved form: the holding has ended.
        holder = {"feed": convening_feed(convened=False)}
        page = self._open(holder)
        try:
            gone = page.evaluate("""() =>
              [...nodeById.values()]
                .some(n => n.kind === 'formation')""")
            self.assertFalse(gone)
            dissolved = self._desk_places(page)
        finally:
            page.close()
        # The control: the convening never stood.
        holder = {"feed": convening_never_feed()}
        page = self._open(holder)
        try:
            never = self._desk_places(page)
        finally:
            page.close()
        self.assertEqual(dissolved, never,
                         "the desks' places did not read back "
                         "as they were")

    def test_door_labels_thin_at_the_floor(self):
        holder = {"feed": door_tall_feed()}
        page = self._open(holder)
        try:
            facts = self._fit_facts(page)
            extra = page.evaluate("""() => ({
              scale: treeFit.s,
              labels: document.querySelectorAll('#tree .doorlabel').length,
              doored: document.querySelectorAll('#tree [data-door]').length
            })""")
            # The fit has deepened past the labels' band: the
            # labels have thinned in the fit's order — and
            # nothing else has moved: the banding stands on
            # the nodes, the tree still does not scroll, and
            # every node stands inside the region.
            self.assertLess(extra["scale"], 0.62)
            self.assertEqual(extra["labels"], 0)
            self.assertEqual(extra["doored"], 20)
            self.assertLessEqual(facts["scrollW"], facts["clientW"])
            self.assertLessEqual(facts["scrollH"], facts["clientH"])
            self.assertEqual(facts["outside"], 0)
        finally:
            page.close()
