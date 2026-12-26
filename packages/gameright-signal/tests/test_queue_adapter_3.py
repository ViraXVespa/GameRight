from queueadapterkit import *  # noqa: F401,F403
import unittest
from gameright.signal.queue_adapter import (
    CHAIN_STALLED, JOB_FAILED, JOB_FINISHED, JOB_QUEUED, JOB_REPEATING,
    JOB_STARTED, TENANT_IDLE, TENANT_VERIFICATION_ONLY, DictQueueSource,
    LiveQueueSource, QueueAdapter, QueueConfig, QueueReadError,
    classify_job, live_ps, snapshot_from_state, JobRecord, watch_ps)
from queueadapterkit import Clock, HOUSE, entry, job, result, types


class DegradedSections(unittest.TestCase):
    """A section that fails to read freezes; it never empties."""

    def test_baseline_waits_for_one_whole_read(self):
        clock = Clock()
        source = DictQueueSource({}, clock=clock)
        adapter = QueueAdapter(source)
        source.set_state({"staged": [entry()]},
                         sections_ok={"staged": False})
        self.assertEqual(adapter.poll(), [])
        self.assertEqual(adapter.health()["degraded_sections"],
                         ["staged"])
        # The first whole read primes silently, history and all.
        clock.step()
        source.set_state({"staged": [entry()]})
        self.assertEqual(adapter.poll(), [])
        # Movement after the whole baseline announces normally.
        clock.step()
        source.set_state({"staged": [entry(), entry(id="entry-2")]})
        self.assertEqual(types(adapter.poll()), [JOB_QUEUED])

    def test_degraded_section_freezes_then_recovers_quietly(self):
        clock = Clock()
        source = DictQueueSource({"staged": [entry()]}, clock=clock)
        adapter = QueueAdapter(source)
        adapter.poll()
        # The registry read degrades and the entry is invisible:
        # no phantom vanishing, no events.
        clock.step()
        source.set_state({}, sections_ok={"staged": False})
        self.assertEqual(adapter.poll(), [])
        # While degraded, a second entry is staged (unseen).
        clock.step()
        source.set_state({"staged": [entry(), entry(id="entry-2")]},
                         sections_ok={"staged": False})
        self.assertEqual(adapter.poll(), [])
        # Recovery announces only the genuinely new entry — the
        # standing one does not flood back as catch-up.
        clock.step()
        source.set_state({"staged": [entry(), entry(id="entry-2")]})
        events = adapter.poll()
        self.assertEqual(types(events), [JOB_QUEUED])
        self.assertEqual(events[0].refs["feeder_entry"], "entry-2")


class BaselineOverLiveShapedRegistry(unittest.TestCase):
    """Regression, from the first live read (2026-12-17): a
    baseline taken over a registry whose entries already stand
    dispatched must absorb them — entry id and job id alike — so
    no standing history re-announces on the next poll."""

    def test_dispatched_history_stays_absorbed(self):
        clock = Clock()
        state = {"staged": [entry(status="dispatched",
                                  job_id="job-old")],
                 "done": [{"job": job(id="job-old"),
                           "result": result(id="job-old")}]}
        source = DictQueueSource(state, clock=clock)
        adapter = QueueAdapter(source)
        self.assertEqual(adapter.poll(), [])
        clock.step()
        self.assertEqual(adapter.poll(), [])
        clock.step()
        self.assertEqual(adapter.poll(), [])


class JournalBinding(unittest.TestCase):
    """The adapter emits the spine's envelope, bound to a journal
    by nothing but the append shape."""

    def test_sink_receives_every_event_poll_returns(self):
        class Sink:
            def __init__(self):
                self.events = []

            def append(self, event):
                self.events.append(event)
                return len(self.events)

        clock = Clock()
        source = DictQueueSource({}, clock=clock)
        sink = Sink()
        adapter = QueueAdapter(source, sink=sink)
        adapter.poll()
        clock.step()
        source.set_state({"pending": [job()]})
        events = adapter.poll()
        self.assertEqual(sink.events, events)
        self.assertEqual(types(sink.events), [JOB_QUEUED])

    def test_dedupe_identity_is_deterministic(self):
        # The same source movement, derived by two adapter
        # instances (a restart between them), keys and ids
        # identically — the journal fires it once.
        def run():
            clock = Clock()
            source = DictQueueSource({}, clock=clock)
            adapter = QueueAdapter(source)
            adapter.poll()
            clock.step()
            source.set_state({"pending": [job()]})
            return adapter.poll()

        first, second = run(), run()
        self.assertEqual([e.dedupe_key for e in first],
                         [e.dedupe_key for e in second])
        self.assertEqual([e.event_id for e in first],
                         [e.event_id for e in second])


class Classification(unittest.TestCase):

    def classify(self, config=HOUSE, **overrides):
        return classify_job(JobRecord.from_dict(job(**overrides)), config)

    def test_explicit_field_wins(self):
        self.assertEqual(self.classify(job_class="verification"),
                         "verification")
        self.assertEqual(self.classify(kind="dd", args=["smoke"],
                                       job_class="productive"),
                         "productive")

    def test_declared_marker_run_is_verification(self):
        # The house deployment declares (dd, smoke) as its
        # verification marker; the shape is the deployment's fact.
        self.assertEqual(self.classify(kind="dd", args=["smoke", "--x"],
                                       issue=None), "verification")

    def test_unconfigured_no_marker_is_declared(self):
        # Shipped defaults carry no deployment's markers: the same
        # run shape is unclassified until a deployment declares it.
        self.assertEqual(self.classify(None, kind="dd", args=["smoke"],
                                       issue=None), "unclassified")
        self.assertEqual(classify_job(
            JobRecord.from_dict(job(kind="dd", args=["smoke"],
                                    issue=None))), "unclassified")

    def test_another_deployments_markers(self):
        other = QueueConfig(verification_markers=(("ci", "verify"),))
        self.assertEqual(self.classify(other, kind="ci",
                                       args=["verify", "--all"],
                                       issue=None), "verification")
        self.assertEqual(self.classify(other, kind="dd", args=["smoke"],
                                       issue=None), "unclassified")

    def test_issue_linked_is_productive(self):
        self.assertEqual(self.classify(), "productive")

    def test_unclassified_never_silently_productive(self):
        self.assertEqual(self.classify(issue=None, kind="command"),
                         "unclassified")

    def test_lane_class_is_a_different_axis(self):
        # DD #2353's class_effective (cpu/gpu lane) says nothing
        # about purpose and must not be read as it.
        self.assertEqual(self.classify(issue=None, kind="command",
                                       class_effective="cpu"),
                         "unclassified")
        self.assertEqual(self.classify(kind="dd", args=["smoke"],
                                       issue=None, class_effective="cpu"),
                         "verification")
