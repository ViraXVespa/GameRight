from gpuaccountkit import *  # noqa: F401,F403
from gpuaccountkit import W0, account, job, rendered


class GpuAccount_part2:
    def test_restamped_run_restamps_its_completion(self):
        # The journal's stamps and the runner's disagree: the
        # tenancy and its completion carry one span, the
        # runner's.
        events = [job("queued", W0), job("started", W0 + 90),
                  job("finished", W0 + 700, result_status="succeeded",
                      exit_code=0)]
        results = {"job-1": {"started_at": W0 + 100,
                             "finished_at": W0 + 690,
                             "status": "succeeded", "exit_code": 0}}
        acct = account(events, queue_results=results)
        self.assertEqual(acct["reconciled"]["restamped"], 1)
        self.assertEqual(acct["tenancies"][0]["seconds"], 590.0)
        self.assertEqual(acct["completions"][0]["seconds"], 590.0)
        self.assertIn("reconciled against the queue's result records",
                      rendered(acct))

    def test_result_record_supplies_a_run_the_journal_never_started(self):
        events = [job("queued", W0),
                  job("finished", W0 + 900, result_status="succeeded",
                      exit_code=0)]
        results = {"job-1": {"started_at": W0 + 300,
                             "finished_at": W0 + 900,
                             "status": "succeeded", "exit_code": 0}}
        acct = account(events, queue_results=results)
        self.assertEqual(acct["card"]["productive"], 600.0)
        self.assertEqual(acct["reconciled"]["start_supplied"], 1)
        self.assertFalse(any("start gap" in g for g in acct["gaps"]))

    def test_old_unstarted_work_is_named_not_accrued(self):
        events = [job("queued", W0 - 5000, jid="old", title="old wait")]
        acct = account(events, standing_queued={"old"})
        self.assertEqual(acct["waiting"], [])
        self.assertEqual(acct["waiting_seconds"], 0.0)
        self.assertEqual(len(acct["standing_waits"]), 1)
        self.assertIn("still queued (not accrued)", rendered(acct))
        gone = account(events, standing_queued=set())
        self.assertEqual(gone["standing_waits"], [])
        self.assertEqual(gone["departed_waits"], 1)

    def test_cpu_completion_is_not_the_cards(self):
        events = [job("queued", W0, jid="cpu-1", cls="unclassified",
                      issue=None, title="a spill suite"),
                  job("started", W0, jid="cpu-1", cls="unclassified",
                      issue=None, title="a spill suite"),
                  job("finished", W0 + 60, jid="cpu-1",
                      cls="unclassified", issue=None,
                      title="a spill suite", result_status="failed",
                      exit_code=1)]
        acct = account(events, queue_jobs={
            "cpu-1": {"class_effective": "cpu", "class": "cpu"}})
        self.assertEqual(acct["completions"], [])

    def test_failed_productive_counts_tenancy_and_completion(self):
        events = [job("queued", W0), job("started", W0 + 10),
                  job("failed", W0 + 70, result_status="failed",
                      exit_code=3, reason="boom")]
        acct = account(events)
        self.assertEqual(acct["card"]["productive"], 60.0)
        comp = acct["completions"][0]
        self.assertEqual((comp["status"], comp["reason"]),
                         ("failed", "boom"))
