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


class SignalingFit23Tests(SignalingFitFixture):
    def test_the_derivations_read_the_workers_own_record(self):
        holder = {"feed": derivations_feed()}
        page = self._open(holder)
        try:
            def flyout(worker):
                return page.evaluate("""(worker) => {
                  const g = document.querySelector(
                    '[data-node="worker:GameRight|' + worker + '"]');
                  if (!g) return null;
                  g.dispatchEvent(new MouseEvent('click',
                    {bubbles: true}));
                  return document.getElementById(
                    'nodepanel').textContent;
                }""", worker)

            # The scaffolding is not a name (#1222): the card
            # heads with the work's title, and the template's
            # slot line stands nowhere on it.
            text = flyout("w-scaffold")
            self.assertIn(
                "The triggers are not represented in the main area",
                text)
            self.assertNotIn("TASK (under 120 chars)", text)
            # A turn-state is not an act: the card's Now line
            # reads the worker's last real act, and the
            # turn-state's name stands nowhere on the card.
            text = flyout("w-quietend")
            self.assertIn("Now: Completed: the real act", text)
            self.assertNotIn("nothing_to_do", text)
            # The movement lines name their subjects: the
            # worker's own last movement on its counts line,
            # the work's on the item's line — the worker moved
            # a minute ago; the work's newest event (another
            # worker's finish) stands two minutes back.
            text = flyout("w-mover")
            self.assertIn("last movement 1m ago", text)
            self.assertIn("its last movement 2m ago", text)
            # A duplicate started is a segment, not a restart:
            # the clock runs from the first start, and the
            # segment stands named beside the total (§6.8).
            text = flyout("w-dupe")
            self.assertIn("at work for 1h 0m", text)
            self.assertIn("this segment 59m", text)
            # The split forms close (#1222): a started with no
            # item ref and a finished carrying one are one
            # lifecycle — the worker stands nowhere, and the
            # named pair of the 16:02 witness (both started
            # forms, then the finish) stands nowhere either.
            for gone in ("w-split", "w-pair"):
                self.assertIsNone(page.query_selector(
                    f'#tree [data-node="worker:GameRight|{gone}"]'),
                    f"{gone} stands open over its finished event")
        finally:
            page.close()

    def test_state_and_event_folds_agree_view_by_view(self):
        # The parity gate (GR #1260, the build's acceptance
        # spine): the same fixture journal, lived two ways —
        # the legacy whole-feed life, the page folding the
        # events itself; and the state life, the host's fold
        # serving the record — and every rendered fact and
        # every fold fact must agree, view by view, on both
        # corpora. A future divergence between the two folds
        # fails here, loudly, instead of drifting.
        flyouts = ("worker:GameRight|w-alpha",
                   "worker:GameRight|w-beta", "gpu",
                   "trigger:warden")
        for builder in (parity_feed, parity_day_feed):
            feed = builder()
            served = _served_corpus(feed["events"])
            holder = {"feed": {**feed, "events": served}}
            legacy = self._open(holder)
            try:
                legacy_facts = self._scene_facts(legacy, flyouts)
                legacy_fold = self._fold_projection(
                    legacy, served)
            finally:
                legacy.close()
            state_holder = {"events": feed["events"],
                            "served_at": feed["served_at"]}
            state = self._open_state(state_holder)
            try:
                state_facts = self._scene_facts(state, flyouts)
            finally:
                state.close()
            self.assertEqual(
                self._norm_facts(legacy_facts),
                self._norm_facts(state_facts),
                f"the two lives render differently over "
                f"{builder.__name__}")
            self.assertEqual(
                legacy_fold, _record_projection(feed["events"]),
                f"the two folds disagree over {builder.__name__}")
            self.assertEqual(state_holder["feed_queries"], [])

    def test_the_worker_count_is_the_live_desk_open_set(self):
        # GR #1365's acceptance on the page itself: three
        # standings stand open over the specimen feed — a
        # live desk worker, a desk worker silent three
        # hours behind the head, and a machinery identity
        # whose standing comes only from a running queue
        # job. The Workers monitor reads the live desk
        # worker alone, in both lives: the planted job
        # holder changes no count, and the stale worker
        # stands in the graph aged, not counted as running.
        feed = stale_shaped_feed()
        served = _served_corpus(feed["events"])
        holder = {"feed": {**feed, "events": served}}
        page = self._open(holder, width=720, height=1600)
        try:
            self._assert_the_live_desk_open_set(page)
        finally:
            page.close()
        state_holder = {"events": feed["events"],
                        "served_at": feed["served_at"]}
        page = self._open_state(state_holder)
        try:
            self._assert_the_live_desk_open_set(page)
        finally:
            page.close()

    def test_the_monitors_read_the_served_counts(self):
        # GR #1478: the headline figures are the served
        # record's own counts, read — not a re-count over
        # the page's reconstruction of the subjects. The
        # specimen's state counts three desk workers over
        # two desks; the record the page holds carries a
        # gap — two of the three stand in the counts but
        # not in the subjects (the holder's gap), the
        # reconstruction class the Author's "down to two
        # workers" read stood in. The drawing shows the
        # gap honestly — one worker node stands — and the
        # monitors still read the state's figures, in the
        # bar's widgets and in the panel alike (GR #1351:
        # the Agents widget's face reads the Desks figure,
        # the Work widget reads the Workers figure): the
        # count is the state's count, by construction.
        feed = gap_shaped_feed()
        holder = {"events": feed["events"],
                  "served_at": feed["served_at"],
                  "gap_workers": ["GameRight|w-two",
                                  "DepthDriver|w-three"]}
        page = self._open_state(holder)
        try:
            facts = page.evaluate("""() => {
              const read = root => {
                const mon = {};
                for (const s of document.querySelectorAll(
                    root + ' .mstat')) {
                  mon[s.querySelector('.mname').textContent] =
                    s.querySelector('.mcount').textContent;
                }
                return mon;
              };
              const face = document.querySelector(
                '#monitorwidgets .mwidget[data-panel="agents"]');
              const work = document.querySelector(
                '#monitorwidgets .mwidget[data-panel="work"]');
              return {
                bar: {
                  [face.querySelector('.mwname').textContent]:
                    face.querySelector('.mwcount').textContent,
                  Workers: work.querySelector(
                    '.mwcount').textContent
                },
                row: read('#monitorsrow'),
                drawn: document.querySelectorAll(
                  '#tree [data-node^="worker:"]').length };
            }""")
            self.assertEqual(facts["drawn"], 1)
            self.assertEqual(facts["bar"]["Workers"], "3")
            # The served record's desk figure is the
            # population (GR #1436): the house's nine stand
            # in the count, not the feed's two active desks.
            self.assertEqual(facts["bar"]["Desks"], "9")
            self.assertEqual(facts["row"]["Workers"], "3")
            self.assertEqual(facts["row"]["Desks"], "9")
        finally:
            page.close()
