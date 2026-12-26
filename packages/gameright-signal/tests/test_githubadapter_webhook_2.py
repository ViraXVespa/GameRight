from githubadapterkit import *  # noqa: F401,F403
import unittest
from test_githubadapter_webhook_3 import WebhookCheckRunSettlement_part2


class WebhookCheckRunSettlementTest(unittest.TestCase, WebhookCheckRunSettlement_part2):
    """The settlement derivation (GR #1479, GR #1538,
    GR #1698): a
    completed check run's delivery judged against the
    head's whole check set, through the verdict core.
    Every settlement emits its record (ci.settled),
    holder-free, before any routing form. A
    settled red emits ci.red; a settled green emits the
    addressed wake (ci.wake) when a holder reader is
    wired and the claims record names a holder — red-
    so-far is a silence, and a delivery alone never
    fabricates a settlement."""

    RED_RUNS = [
        {"name": "tests", "status": "completed", "conclusion": "failure", "suite": 55},
        {"name": "lint", "status": "completed", "conclusion": "success", "suite": 55},
    ]
    GREEN_RUNS = [
        {"name": "tests", "status": "completed", "conclusion": "success", "suite": 55},
        {"name": "docs", "status": "completed", "conclusion": "skipped", "suite": 55},
    ]
    SUITES = [{"id": 55, "status": "completed", "expected": 2}]

    def derive(self, payload, reader):
        return gw.events_from_webhook(CONFIG, "check_run", payload,
                                      observed_at=NOW, checks_reader=reader)

    def derive_held(self, payload, reader, holder):
        return gw.events_from_webhook(CONFIG, "check_run", payload,
                                      observed_at=NOW, checks_reader=reader,
                                      holder_reader=holder)

    def test_settled_red_fires_ci_red(self):
        events = self.derive(check_run_payload(), checks_facts(self.RED_RUNS, self.SUITES))
        self.assertEqual(types(events), ["ci.settled", "ci.red"])
        record = events[0]
        # The settlement's record (GR #1698): the fact
        # itself, carrying the whole run set the serve's
        # composition judges from.
        self.assertEqual(record.refs["pr"], 11)
        self.assertEqual(record.refs["verdict"], "red")
        self.assertEqual(record.refs["checks_state"], "failure")
        self.assertEqual(record.refs["head_sha"], "abc1234def")
        self.assertEqual(record.refs["failing"], ["tests"])
        # The run set rides the refs — the journal persists
        # the envelope, never the source record, so the refs
        # are what the serve's composition re-judges.
        self.assertEqual(record.refs["runs"], self.RED_RUNS)
        self.assertEqual(
            record.source_key,
            f"github:{DD}:pr:11:ci.settled:red@abc1234def")
        event = events[1]
        self.assertEqual(event.provenance, "observed")
        self.assertEqual(event.ingress, "github-webhook")
        self.assertEqual(event.repo, DD)
        self.assertEqual(event.refs["pr"], 11)
        self.assertEqual(event.refs["head_sha"], "abc1234def")
        self.assertEqual(event.refs["checks_state"], "failure")
        self.assertEqual(event.refs["failing"], ["tests"])
        self.assertIn("tests (failure)", event.summary)
        # The poll path's own key: the two paths' settled reds
        # are one event to the router.
        self.assertEqual(event.source_key, f"github:{DD}:pr:11:ci.red@abc1234def")

    def test_red_so_far_fires_nothing(self):
        runs = [
            {"name": "tests", "status": "completed", "conclusion": "failure", "suite": 55},
            {"name": "lint", "status": "in_progress", "conclusion": None, "suite": 55},
        ]
        events = self.derive(check_run_payload(), checks_facts(runs, self.SUITES))
        self.assertEqual(events, [])

    def test_a_suite_still_open_fires_nothing(self):
        suites = [{"id": 55, "status": "in_progress", "expected": 2}]
        events = self.derive(check_run_payload(), checks_facts(self.RED_RUNS, suites))
        self.assertEqual(events, [])

    def test_a_suite_count_unmet_fires_nothing(self):
        suites = [{"id": 55, "status": "completed", "expected": 3}]
        events = self.derive(check_run_payload(), checks_facts(self.RED_RUNS, suites))
        self.assertEqual(events, [])

    def test_the_glitch_shape_holds_the_verdict(self):
        # A conclusion riding an uncompleted status: the
        # verdict core's held shape, never fired on.
        runs = [
            {"name": "tests", "status": "in_progress", "conclusion": "failure", "suite": 55},
            {"name": "lint", "status": "completed", "conclusion": "success", "suite": 55},
        ]
        events = self.derive(check_run_payload(), checks_facts(runs, self.SUITES))
        self.assertEqual(events, [])

    def test_settled_green_without_a_holder_reader_records_only(self):
        # No holder reader wired: the bare intake's green
        # wakes no one — but its record stands (GR #1698):
        # the holder gate governs addressing, never the fact.
        runs = [
            {"name": "tests", "status": "completed", "conclusion": "success", "suite": 55},
            {"name": "docs", "status": "completed", "conclusion": "skipped", "suite": 55},
        ]
        events = self.derive(check_run_payload(), checks_facts(runs, self.SUITES))
        self.assertEqual(types(events), ["ci.settled"])
        self.assertEqual(events[0].refs["verdict"], "green")
        self.assertEqual(events[0].refs["checks_state"], "success")

    def test_settled_green_wakes_the_holder(self):
        holder = lambda repo, pr: {"holder": "a seat", "issue": 30}
        events = self.derive_held(check_run_payload(),
                                  checks_facts(self.GREEN_RUNS, self.SUITES), holder)
        self.assertEqual(types(events), ["ci.settled", "ci.wake"])
        event = events[1]
        self.assertEqual(event.provenance, "observed")
        self.assertEqual(event.ingress, "github-webhook")
        self.assertEqual(event.repo, DD)
        self.assertEqual(event.refs["pr"], 11)
        self.assertEqual(event.refs["issue"], 30)
        self.assertEqual(event.refs["holder"], "a seat")
        self.assertEqual(event.refs["checks_state"], "success")
        self.assertEqual(event.refs["head_sha"], "abc1234def")
        self.assertIn("a seat", event.summary)
        self.assertEqual(event.source_key, f"github:{DD}:pr:11:ci.wake@abc1234def")

    def test_settled_green_unheld_records_only(self):
        # The claims record names no holder: silence by
        # addressing for the wake — the record stands
        # regardless (GR #1698).
        events = self.derive_held(check_run_payload(),
                                  checks_facts(self.GREEN_RUNS, self.SUITES),
                                  lambda repo, pr: None)
        self.assertEqual(types(events), ["ci.settled"])

    def test_two_prs_only_the_held_one_wakes(self):
        def holder(repo, pr):
            return {"holder": "a seat", "issue": 30} if pr == 11 else None

        events = self.derive_held(check_run_payload(prs=(11, 12)),
                                  checks_facts(self.GREEN_RUNS, self.SUITES), holder)
        self.assertEqual(types(events), ["ci.settled", "ci.settled", "ci.wake"])
        self.assertEqual(events[2].refs["pr"], 11)

    def test_settled_red_with_a_holder_reader_fires_red_and_its_record(self):
        holder = lambda repo, pr: {"holder": "a seat", "issue": 30}
        events = self.derive_held(check_run_payload(),
                                  checks_facts(self.RED_RUNS, self.SUITES), holder)
        self.assertEqual(types(events), ["ci.settled", "ci.red"])

    def test_no_reader_derives_nothing(self):
        events = gw.events_from_webhook(CONFIG, "check_run", check_run_payload(),
                                        observed_at=NOW)
        self.assertEqual(events, [])

    def test_a_failed_read_derives_nothing(self):
        events = self.derive(check_run_payload(), lambda repo, sha: None)
        self.assertEqual(events, [])

    def test_an_uncompleted_action_never_reads(self):
        def forbidden(repo, sha):
            raise AssertionError("the read was consulted for an uncompleted delivery")

        events = self.derive(check_run_payload(action="created"), forbidden)
        self.assertEqual(events, [])
