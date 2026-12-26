from gpuaccountkit import *  # noqa: F401,F403
import unittest
from gpuaccountkit import W0, W1, account, ev, job, rendered
from test_gpuaccount_2 import GpuAccount_part2


class TestGpuAccount(unittest.TestCase, GpuAccount_part2):

    def test_productive_named_by_issue_and_partition_exact(self):
        events = [job("queued", W0 + 10), job("started", W0 + 100),
                  job("finished", W0 + 700, result_status="succeeded",
                      exit_code=0)]
        acct = account(events)
        self.assertEqual(acct["card"]["productive"], 600.0)
        self.assertEqual(acct["productive_by_issue"],
                         {"DepthDriver#1": 600.0})
        self.assertEqual(acct["card"]["idle"], 3000.0)
        held = sum(acct["card"][k] for k in
                   ("productive", "background", "unclassified", "idle"))
        self.assertEqual(held, acct["card"]["seconds"])
        comp = acct["completions"][0]
        self.assertEqual((comp["status"], comp["seconds"]),
                         ("succeeded", 600.0))
        self.assertIn("productive: 600s", rendered(acct))

    def test_verification_is_background_never_productive(self):
        # An hour of only smoke is an idle hour in the productive
        # account (requirement 2).
        events = [job("queued", W0, jid="smoke-1", cls="verification",
                      issue="DepthDriver#9", title="smoke re-earn"),
                  job("started", W0, jid="smoke-1", cls="verification",
                      issue="DepthDriver#9", title="smoke re-earn"),
                  job("finished", W1, jid="smoke-1", cls="verification",
                      issue="DepthDriver#9", title="smoke re-earn",
                      result_status="succeeded", exit_code=0)]
        acct = account(events)
        self.assertEqual(acct["card"]["productive"], 0.0)
        self.assertEqual(acct["card"]["background"], 3600.0)
        self.assertEqual(acct["productive_by_issue"], {})
        self.assertIn("background (verification): 3600s",
                      rendered(acct))

    def test_unclassified_never_productive(self):
        events = [job("queued", W0, jid="x", cls="unclassified",
                      issue=None, title="mystery"),
                  job("started", W0, jid="x", cls="unclassified",
                      issue=None, title="mystery"),
                  job("finished", W0 + 60, jid="x", cls="unclassified",
                      issue=None, title="mystery",
                      result_status="succeeded", exit_code=0)]
        acct = account(events)
        self.assertEqual(acct["card"]["unclassified"], 60.0)
        self.assertEqual(acct["card"]["productive"], 0.0)

    def test_standing_tenancy_stated_standing(self):
        events = [job("queued", W0), job("started", W0 + 300)]
        acct = account(events)
        tenant = acct["tenancies"][0]
        self.assertTrue(tenant["standing"])
        self.assertEqual(tenant["seconds"], 3300.0)
        self.assertIn("standing", rendered(acct))

    def test_waiting_behind_tenant_then_card_idle(self):
        events = [
            job("queued", W0, jid="holder", title="the holder"),
            job("started", W0, jid="holder", title="the holder"),
            job("finished", W0 + 600, jid="holder", title="the holder",
                result_status="succeeded", exit_code=0),
            job("queued", W0, jid="waiter", title="the waiter"),
            job("started", W0 + 900, jid="waiter", title="the waiter"),
            job("finished", W0 + 1200, jid="waiter", title="the waiter",
                result_status="succeeded", exit_code=0)]
        acct = account(events)
        spans = {w["job_id"]: w["spans"] for w in acct["waiting"]}
        waiter = spans["waiter"]
        self.assertEqual([s["cause"] for s in waiter],
                         ["behind tenant the holder", "card idle"])
        self.assertEqual(acct["waiting_seconds"], 900.0)

    def test_waiting_chain_stalled_cause_wins(self):
        events = [
            job("queued", W0, jid="chained", title="the chained",
                entry="entry-1"),
            ev("gpu.chain_stalled", W0 + 120, job_id="chained",
               feeder_entry="entry-1", job_class="productive",
               issue="DepthDriver#1", route="dd.mesh",
               window_minutes=30)]
        acct = account(events)
        spans = acct["waiting"][0]["spans"]
        self.assertEqual(spans[-1]["cause"], "chain-stalled")
        self.assertEqual(acct["waiting_seconds"], 3600.0)

    def test_cpu_lane_job_leaves_the_card_with_the_join(self):
        events = [job("queued", W0, jid="cpu-1", cls="unclassified",
                      issue=None, title="a spill suite"),
                  job("started", W0, jid="cpu-1", cls="unclassified",
                      issue=None, title="a spill suite"),
                  job("finished", W0 + 600, jid="cpu-1",
                      cls="unclassified", issue=None,
                      title="a spill suite", result_status="failed",
                      exit_code=1, reason="suite red")]
        joined = account(events, queue_jobs={
            "cpu-1": {"class_effective": "cpu", "class": "cpu"}})
        self.assertEqual(joined["card"]["unclassified"], 0.0)
        self.assertEqual(joined["card"]["idle"], 3600.0)
        self.assertEqual(joined["not_the_card"][0]["seconds"], 600.0)
        self.assertFalse(any("lane gap" in g for g in joined["gaps"]))
        bare = account(events)
        self.assertEqual(bare["card"]["unclassified"], 600.0)
        self.assertTrue(any("lane gap" in g for g in bare["gaps"]))

    def test_progress_gap_named_on_every_read(self):
        acct = account([job("queued", W0), job("started", W0)])
        self.assertTrue(any("progress gap" in g for g in acct["gaps"]))

    def test_terminal_without_start_completion_stands_gap_named(self):
        events = [job("finished", W0 + 300, jid="derived",
                      result_status="succeeded", exit_code=0)]
        acct = account(events)
        self.assertEqual(acct["completions"][0]["status"], "succeeded")
        self.assertIsNone(acct["completions"][0]["seconds"])
        self.assertEqual(acct["card"]["productive"], 0.0)
        self.assertTrue(any("start gap" in g for g in acct["gaps"]))

    def test_overlap_later_start_holds_shadowed_named(self):
        events = [
            job("queued", W0, jid="first", title="the first"),
            job("started", W0, jid="first", title="the first"),
            job("queued", W0 + 100, jid="second", title="the second"),
            job("started", W0 + 100, jid="second", title="the second"),
            job("finished", W0 + 400, jid="second", title="the second",
                result_status="succeeded", exit_code=0),
            job("finished", W0 + 700, jid="first", title="the first",
                result_status="succeeded", exit_code=0)]
        acct = account(events)
        self.assertEqual(acct["card"]["productive"], 700.0)
        first = next(t for t in acct["tenancies"]
                     if t["job_id"] == "first")
        self.assertEqual(first["shadowed_seconds"], 300.0)

    def test_repeating_recurrence_closes_prior_run(self):
        events = [
            job("queued", W0), job("started", W0 + 10),
            job("finished", W0 + 110, result_status="succeeded",
                exit_code=0),
            ev("gpu.job_repeating", W0 + 200, job_id="job-1",
               job_class="productive", issue="DepthDriver#1",
               job_title="the work", prior_finished_at=W0 + 110),
            job("finished", W0 + 500, result_status="succeeded",
                exit_code=0)]
        acct = account(events)
        self.assertEqual(acct["card"]["productive"], 400.0)
        self.assertEqual(acct["tenancies"][0]["repeats"], 1)

    def test_result_record_closes_a_run_the_journal_never_closed(self):
        # The standings specimen's shape: a start in the journal,
        # no terminal anywhere in it, the truth in the queue's
        # result record — the runner's stamps govern, counted.
        events = [job("queued", W0), job("started", W0 + 100)]
        results = {"job-1": {"started_at": W0 + 110,
                             "finished_at": W0 + 400,
                             "status": "succeeded", "exit_code": 0}}
        acct = account(events, queue_results=results)
        self.assertEqual(acct["card"]["productive"], 290.0)
        self.assertEqual(acct["card"]["idle"], 3310.0)
        self.assertEqual(acct["reconciled"]["closed_from_result"], 1)
        self.assertEqual(acct["completions"][0]["seconds"], 290.0)
