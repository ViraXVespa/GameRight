from __future__ import annotations
from domainconsumekit import *  # noqa: F401,F403
from gameright.signal import domainmonitor  # noqa: E402
from gameright.signal.envelope import make_event  # noqa: E402


class DomainRefillPostgres_part7:
    """The observed finish's draw, continued (GR
    #2180): the twins in one cycle, the returned seat,
    the sweep's re-read against the standing outcome,
    and the wake's narrowness. The landing helpers
    stand in part6, composed into the same class."""

    def test_the_twins_in_one_cycle_draw_once(self):
        agent = "agent-2180-e"
        self._observed_world(agent)
        self._seat("gr-waiting")
        self._grouping(2188, [2189])
        self._tree("wt-1")
        consumer = self._consumer()
        # Both finishes land before the wake: one
        # cycle answers both notices, and the seat
        # draws exactly once, on whichever the cycle
        # answers first — the span's key is one.
        self._observed(agent, "finished", 5000.0)
        self._finish(agent, at=6000.0)
        result = self._wake_all(consumer)
        rows = self._outcomes()
        drawn = [r for r in rows
                 if r[3].get("freed_worker") == agent]
        self.assertEqual(len(drawn), 1)
        self.assertEqual(
            len(result.refilled) + len(result.unfilled), 1)

    def test_a_returned_seat_draws_nothing(self):
        agent = "agent-2180-f"
        self._observed_world(agent)
        self._seat("gr-waiting")
        self._grouping(2190, [2191])
        self._tree("wt-1")
        consumer = self._consumer()
        self._observed(agent, "finished", 5000.0)
        # The seat stands again: a started movement
        # landing after the finish flips the standing
        # view back to standing, and the finish is no
        # longer the view's word on the worker.
        self._observed(agent, "started", 6000.0)
        # A rowless worker's finish fires the sweep's
        # cycle; the returned seat stands outside it.
        # The rowless worker's movement states no desk
        # over it — its own name, the presence-key form
        # (GR #2825): the sink parents nothing for it
        # and the derivation assigns it no desk, so its
        # finish draws the relation refusal, not a seat.
        self._observed("agent-2180-rowless", "finished", 5500.0,
                       desk="agent-2180-rowless")
        result = self._wake_all(consumer)
        self.assertEqual(result.refilled, [])
        self.assertEqual(result.unfilled, [])
        self.assertEqual(self._outcomes(), [])

    def test_a_sweep_reread_dedupes_the_standing_outcome(self):
        agent = "agent-2180-g"
        self._observed_world(agent)
        consumer = self._consumer()
        self._observed(agent, "finished", 5000.0)
        first = self._wake_all(consumer)
        self.assertEqual(len(first.unfilled), 1)
        # A seat comes to wait, and a later sweep
        # re-reads the same standing finish: the
        # outcome stands under the span's key, and the
        # finish does not draw twice — an unfilled
        # outcome is final for its finish, as the
        # written path's stands.
        self._seat("gr-waiting")
        self._grouping(2192, [2193])
        self._tree("wt-1")
        self._observed("agent-2180-rowless", "finished", 5500.0,
                       desk="agent-2180-rowless")
        second = self._wake_all(consumer)
        self.assertGreaterEqual(second.deduped, 1)
        self.assertEqual(second.refilled, [])
        rows = self._outcomes()
        drawn = [r for r in rows
                 if r[3].get("freed_worker") == agent]
        self.assertEqual(len(drawn), 1)

    def test_an_activity_landing_fires_no_domain_notice(self):
        agent = "agent-2180-h"
        self._observed_world(agent)
        consumer = self._consumer()
        # The trigger names the finished kind alone:
        # an activity movement lands on the surface
        # and the domain channel stays silent — the
        # loop does not wake for it.
        event = make_event(
            "worker.activity", occurred_at=5000.0,
            observed_at=5100.0, provenance="observed",
            source_key=f"runtime:{agent}:activity:seq-1",
            source_record={"worker": agent, "seq": "seq-1",
                           "summary": "muse.exec"},
            ingress="agentfeed", sub_contact="GameRight",
            worker=agent, refs={"parent": ""},
            summary="muse.exec")
        sink = domainmonitor.DomainSurfaceSink(self.db)
        self.assertTrue(sink.append(event))
        consumer.poll(timeout=0.5)
        self.assertEqual(consumer.listener.pending, [])
