from __future__ import annotations
from domainconsumekit import *  # noqa: F401,F403
from gameright.signal import (  # noqa: E402
    domainassign,
    domainconsume,
    domainmonitor,
    domainread,
    domainschema,
    domainwake,
    domainwrite,
)
from gameright.signal.envelope import make_event  # noqa: E402


class DomainRefillPostgres_part6:
    """The observed finish's draw (GR #2180): the
    Monitor's derivation states a seat's finish in the
    surface member while its row stands open, and the
    loop draws on that finish beside the written one —
    the twins deduped on the span the finish ended."""

    # -- the observed landing, in the Monitor's form --

    def _observed(self, agent, kind, at, desk="GameRight"):
        """One derivation movement landed through the
        domain sink, in the agentfeed derivation's own
        event shape: the worker keyed by its agent id,
        the movement's source key the derivation's.
        The desk the movement states is the derivation's
        desk for the worker — its dispatching desk,
        GameRight in these worlds; a worker whose
        lineage names no declared root states its own
        name (the presence key), and the rowless
        specimens land in that form."""
        stamp = f"{at:.3f}"
        if kind == "finished":
            event = make_event(
                "worker.finished", occurred_at=at,
                observed_at=at + 100000.0, provenance="derived",
                source_key=f"runtime:{agent}:finished:{stamp}",
                source_record={
                    "worker": agent, "state": "finished",
                    "finished_at": at,
                    "ground": "death detection, the design's "
                              "terms: no sign of life"},
                ingress="agentfeed", sub_contact=desk,
                worker=agent,
                refs={"issue_ref": "", "proof_ref": "",
                      "parent": ""},
                summary=f"Worker {agent} finished (derived: "
                        f"no sign of life past the stale age)")
        else:
            event = make_event(
                "worker.started", occurred_at=at,
                observed_at=at + 100000.0, provenance="derived",
                source_key=f"runtime:{agent}:started:{stamp}",
                source_record={
                    "worker": agent, "state": "running",
                    "started_at": at,
                    "ground": "its first recorded act in the feed"},
                ingress="agentfeed", sub_contact=desk,
                worker=agent,
                refs={"issue_ref": "", "parent": ""},
                summary=f"Worker {agent} started (derived: "
                        f"its first recorded act)",
                label="")
        sink = domainmonitor.DomainSurfaceSink(self.db)
        return sink.append(event)

    def _wake_all(self, consumer):
        """Gather every notice standing, then run the
        one cycle over them — the twin specimens land
        two notices before the wake, and the cycle is
        the act that answers both."""
        for _ in range(25):
            consumer.poll(timeout=0.2)
            if consumer.listener.pending:
                break
        for _ in range(10):
            gathered = consumer.poll(timeout=0.1)
            if not gathered:
                break
        result = consumer.run_pending()
        self.assertIsNotNone(result)
        return result

    def _observed_world(self, agent="agent-2180-a"):
        """The desk, its relation, and a seat at work
        whose row is named by its agent key — the form
        the stated join carries — holding a claimless
        Job on closed work, its finish never written."""
        self._entry()
        worker = self._seat(agent)
        done = self._issue(2181, state="closed")
        self._claimless_job(worker, done)
        return worker

    # -- the proofs --

    def test_an_observed_finish_refills_the_seat(self):
        # The amendment stands on a schema that already
        # stands: the apply re-states whole and the
        # trigger stands after it.
        domainschema.apply_schema(self.db)
        agent = "agent-2180-a"
        worker = self._observed_world(agent)
        waiting = self._seat("gr-waiting")
        _umbrella, members = self._grouping(2182, [2183])
        head = members[0]
        self._tree("wt-1")
        consumer = self._consumer()
        self._observed(agent, "finished", 5000.0)
        result = self._wake_all(consumer)
        self.assertEqual(result.observed, 1)
        self.assertEqual(len(result.refilled), 1)
        self.assertEqual(result.refilled[0].seated_worker,
                         "gr-waiting")
        self.assertEqual(
            self._one("SELECT claimed_by FROM issues WHERE id = %s",
                      (head,)), (waiting,))
        rows = self._outcomes("seat.refilled")
        self.assertEqual(len(rows), 1)
        refs = rows[0][3]
        self.assertEqual(refs["finish_form"], "observed")
        self.assertEqual(refs["observation_source_key"],
                         f"runtime:{agent}:finished:5000.000")
        # The draw reads the row as it stands and
        # leaves it standing: the close is the sibling
        # machinery's (GR #1951), not this loop's.
        self.assertEqual(
            self._one("SELECT standing FROM workers WHERE id = %s",
                      (worker,)), ("open",))

    def test_an_observed_finish_unfilled_names_its_ground(self):
        agent = "agent-2180-b"
        self._observed_world(agent)
        consumer = self._consumer()
        self._observed(agent, "finished", 5000.0)
        result = self._wake_all(consumer)
        self.assertEqual(result.observed, 1)
        self.assertEqual(result.refilled, [])
        self.assertEqual(len(result.unfilled), 1)
        self.assertEqual(result.unfilled[0].reason, "no-seat")
        rows = self._outcomes("seat.unfilled")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0][3]["finish_form"], "observed")
        self.assertEqual(
            rows[0][3]["observation_source_key"],
            f"runtime:{agent}:finished:5000.000")

    def test_the_twins_draw_once_observed_first(self):
        agent = "agent-2180-c"
        self._observed_world(agent)
        waiting = self._seat("gr-waiting")
        self._grouping(2184, [2185])
        self._tree("wt-1")
        consumer = self._consumer()
        self._observed(agent, "finished", 5000.0)
        first = self._wake_all(consumer)
        self.assertEqual(len(first.refilled), 1)
        # The written twin lands after: the finish
        # write closes the row and fires its notice,
        # and the draw dedupes on the span's key.
        self._finish(agent, at=6000.0)
        second = self._wake_all(consumer)
        self.assertEqual(second.refilled, [])
        self.assertGreaterEqual(second.deduped, 1)
        rows = self._outcomes()
        drawn = [r for r in rows
                 if r[3].get("freed_worker") == agent]
        self.assertEqual(len(drawn), 1)
        self.assertEqual(drawn[0][3]["finish_form"], "observed")

    def test_the_twins_draw_once_written_first(self):
        agent = "agent-2180-d"
        worker = self._observed_world(agent)
        waiting = self._seat("gr-waiting")
        self._grouping(2186, [2187])
        self._tree("wt-1")
        consumer = self._consumer()
        self._finish(agent, at=5000.0)
        first = self._wake_all(consumer)
        self.assertEqual(len(first.refilled), 1)
        self.assertEqual(first.observed, 0)
        # The observed twin lands after: its notice
        # wakes a cycle whose sweep reads the row
        # standing finished and takes nothing.
        self._observed(agent, "finished", 4500.0)
        second = self._wake_all(consumer)
        self.assertEqual(second.refilled, [])
        self.assertEqual(second.observed, 0)
        rows = self._outcomes()
        drawn = [r for r in rows
                 if r[3].get("freed_worker") == agent]
        self.assertEqual(len(drawn), 1)
        self.assertEqual(drawn[0][3]["finish_form"], "written")
        self.assertEqual(
            self._one("SELECT standing FROM workers WHERE id = %s",
                      (worker,)), ("finished",))
