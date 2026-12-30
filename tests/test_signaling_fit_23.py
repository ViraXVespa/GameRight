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
    # Retired with the system it judged (GR #2894): the
    # derivations this specimen read — a lifecycle's
    # segments and its clock, the split started/finished
    # forms closing one lifecycle, a turn-state filtered
    # from the worker's acts — were the page fold's
    # derivations over the feed's movements. The domain
    # record carries no lifecycles: the layer states the
    # worker's standing whole, and the flyout binds the
    # record's fields. Its specimen
    # (test_the_derivations_read_the_workers_own_record)
    # retired in the same act; the state life's own
    # specimens of the record's derivations stand in the
    # _open_state files, untouched.

    # Retired with the system it judged (GR #2894): the
    # parity gate guarded two folds — the page's own over
    # the feed, the host's over the state record — against
    # drifting apart. There is one derivation now, in the
    # read layer, and the page binds its document in both
    # standing lives: the divergence the gate feared is
    # impossible by construction. Its specimen
    # (test_state_and_event_folds_agree_view_by_view)
    # retired in the same act.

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
        # The specimen stands on the state life, whose
        # record carries the aged standing in the graph.
        # Its feed-life leg retired with the feed life
        # (GR #2894): in the domain life the same standing
        # reads differently by the layer's own design
        # (GR #2680) — a stale row stands in the Work
        # panel's bind named stale, not in the scene's
        # present, and the queue job's holder stands as the
        # GPU lane's tenant, not as a worker node — and the
        # panel counts over this fixture stand in the
        # extents-versus-rows disagreement already named
        # on GR #2891's face. The count claim itself — the
        # Workers monitor reads the live desk worker alone
        # — stands proved here in the state life's form.
        feed = stale_shaped_feed()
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
