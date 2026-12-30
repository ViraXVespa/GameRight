from __future__ import annotations
from domainreadkit import *  # noqa: F401,F403
from gameright.signal import domainread, domainschema, domainwrite  # noqa: E402


class DomainReadPostgres_part6:
    def test_a_finished_job_stands_in_the_prepared_panel(self):
        refresher = self._refresher()
        writer = domainwrite.DomainWriter(self.db)
        started = self._worker_event(
            "worker.started", 1797926400.0, worker="gr-1786-seat",
            sub_contact="GameRight", door="signal.page",
            refs={"issue_ref": "ViraXVespa/GameRight#1767",
                  "parent": "GameRight"},
            label="the work records panel")
        self.assertEqual(
            writer.worker_event(started),
            ["worker.opened", "work_record.opened"])
        finished = self._worker_event(
            "worker.finished", 1797937200.0, worker="gr-1786-seat",
            sub_contact="GameRight", door="signal.page",
            refs={"issue_ref": "ViraXVespa/GameRight#1767",
                  "proof_ref": "PR #1780", "parent": "GameRight"})
        self.assertEqual(
            writer.worker_event(finished),
            ["worker.finished", "work_record.closed"])
        # The plain view carries the closed Job at once,
        # newest finish first, the fixture's behind it;
        # the still-open Job stands nowhere in it.
        view = self.db.execute(
            "SELECT worker_name, number, outcome, proof"
            " FROM standing_work_records").fetchall()
        self.assertEqual(
            view,
            [("gr-1786-seat", 1767, "finished", "PR #1780"),
             ("gr-1767-read-seat", 1771, "finished", "PR #1770")])
        # A draw before the refresh binds the prepared
        # state as it stood: no work records yet.
        drawn = domainread.read_state(self.db)
        self.assertEqual(drawn["state"]["work_records"], [])
        self.assertEqual(domainread.read_panel(self.db, "work_records"), [])
        # The writes' notifications drive the refresh, and
        # the refresh's record names the table among them.
        record = self._await_refresh(refresher)
        self.assertIn("work_records", record["keys"])
        records = domainread.read_state(self.db)["state"]["work_records"]
        self.assertEqual(
            [(r["worker_name"], r["number"], r["proof"]) for r in records],
            [("gr-1786-seat", 1767, "PR #1780"),
             ("gr-1767-read-seat", 1771, "PR #1770")])
        self.assertEqual(records[0]["repo_owner"], "ViraXVespa")
        self.assertEqual(records[0]["title"], "The read layer")
        self.assertEqual(records[0]["outcome"], "finished")
        panel = domainread.read_panel(self.db, "work_records")
        self.assertEqual(
            [r["proof"] for r in panel], ["PR #1780", "PR #1770"])

    def test_the_census_is_a_query(self):
        census = domainread.read_census(self.db)
        self.assertEqual(census["workers"],
                         {"total": 2, "open": 2, "finished": 0, "died": 0})
        self.assertEqual(census["issues"]["claimed"], 0)
        self.db.execute(
            "UPDATE issues SET claimed_by = %s, claimed_at = clock_timestamp()"
            " WHERE id = %s",
            (self.seat, self.issue),
        )
        self.db.commit()
        census = domainread.read_census(self.db)
        self.assertEqual(census["issues"]["claimed"], 1)
        self.assertEqual(census["figures"], {"facepalm": 2})
        self.assertEqual(census["resource_queue"], {"queued": 1})
        self.assertEqual(census["flag_stops"]["open"], 1)

    def test_pr_verdict_composes_from_the_rows_checks(self):
        verdict = domainread.pr_verdict(self.db, "ViraXVespa", "GameRight", 1771)
        self.assertEqual(verdict["state"], "green")
        self.assertEqual(verdict["failing"], [])
        self.assertEqual(verdict["worker"], "gr-1767-read-seat")
        # A run standing unsettled: the wait is the verdict.
        self.db.execute(
            "UPDATE pull_requests SET checks = checks ||"
            " '{\"docs\": {\"state\": \"in_progress\", \"conclusion\": null,"
            " \"updated_at\": \"\"}}'::jsonb WHERE id = %s",
            (self.pr,),
        )
        self.db.commit()
        verdict = domainread.pr_verdict(self.db, "ViraXVespa", "GameRight", 1771)
        self.assertEqual(verdict["state"], "unsettled")
        self.assertEqual(verdict["pending"], ["docs"])
        # A settled failure: red, naming the run.
        self.db.execute(
            "UPDATE pull_requests SET checks = checks ||"
            " '{\"docs\": {\"state\": \"completed\","
            " \"conclusion\": \"failure\","
            " \"updated_at\": \"2026-12-22T10:05:00Z\"}}'::jsonb"
            " WHERE id = %s",
            (self.pr,),
        )
        self.db.commit()
        verdict = domainread.pr_verdict(self.db, "ViraXVespa", "GameRight", 1771)
        self.assertEqual(verdict["state"], "red")
        self.assertEqual(verdict["failing"], ["docs"])

    def test_pr_verdict_composes_the_failing_runs_reasons(self):
        # GR #2864: a failing fact carrying the reason
        # its run stated composes the answer's reasons —
        # the housed job's red names the check that
        # failed, in its own words, beside the job's
        # name. A failing fact stating no reason
        # contributes no entry, and a green verdict
        # carries none.
        verdict = domainread.pr_verdict(self.db, "ViraXVespa", "GameRight", 1771)
        self.assertEqual(verdict["reasons"], [])
        self.db.execute(
            "UPDATE pull_requests SET checks = checks ||"
            " '{\"Classify the change set\": {\"state\": \"completed\","
            " \"conclusion\": \"failure\","
            " \"updated_at\": \"2026-12-22T10:05:00Z\","
            " \"head_sha\": \"abc123\","
            " \"reason\": \"Check the code map — UNMAPPED"
            " packages/gameright-signal/src/gameright/signal/specimen.py\"}}'::jsonb"
            " WHERE id = %s",
            (self.pr,),
        )
        self.db.commit()
        verdict = domainread.pr_verdict(self.db, "ViraXVespa", "GameRight", 1771)
        self.assertEqual(verdict["state"], "red")
        self.assertEqual(verdict["failing"], ["Classify the change set"])
        self.assertEqual(
            verdict["reasons"],
            [{"name": "Classify the change set",
              "conclusion": "failure",
              "reason": "Check the code map — UNMAPPED"
                        " packages/gameright-signal/src/gameright/signal/specimen.py"}])
        # A second failing fact, stating no reason of
        # its own: the failing list names it, the
        # reasons do not — nothing is fabricated for it.
        self.db.execute(
            "UPDATE pull_requests SET checks = checks ||"
            " '{\"docs\": {\"state\": \"completed\","
            " \"conclusion\": \"failure\","
            " \"updated_at\": \"2026-12-22T10:06:00Z\","
            " \"head_sha\": \"abc123\"}}'::jsonb"
            " WHERE id = %s",
            (self.pr,),
        )
        self.db.commit()
        verdict = domainread.pr_verdict(self.db, "ViraXVespa", "GameRight", 1771)
        self.assertEqual(
            verdict["failing"], ["Classify the change set", "docs"])
        self.assertEqual(
            [r["name"] for r in verdict["reasons"]],
            ["Classify the change set"])

    def test_pr_verdict_names_the_unknown(self):
        verdict = domainread.pr_verdict(self.db, "ViraXVespa", "GameRight", 9999)
        self.assertEqual(verdict["state"], "unknown")

    def test_pr_verdict_carries_the_standing_output_form(self):
        # GR #1899: the serve form renders the answer
        # by its status, its table, and its fields —
        # the composition carries all three, in the
        # canonical read's own shapes.
        verdict = domainread.pr_verdict(self.db, "ViraXVespa", "GameRight", 1771)
        self.assertEqual(verdict["status"], "PASS")
        self.assertEqual(
            verdict["table"],
            ["PR verify: judged checks: name, status, conclusion",
             "prove\tcompleted\tsuccess"])
        self.assertEqual(verdict["fields"]["state"], "green")
        self.assertEqual(verdict["fields"]["checks"], 1)

    def test_pr_verdict_judges_only_the_standing_heads_runs(self):
        # A fact attributed to another head stands in
        # the record, outside the judged set: the
        # foreign head's unsettled run does not hold
        # this head's verdict open.
        self.db.execute(
            "UPDATE pull_requests SET checks = checks ||"
            " '{\"tag\": {\"state\": \"queued\", \"conclusion\": null,"
            " \"updated_at\": \"2026-12-22T10:06:00Z\","
            " \"head_sha\": \"merge999\"}}'::jsonb WHERE id = %s",
            (self.pr,),
        )
        self.db.commit()
        verdict = domainread.pr_verdict(self.db, "ViraXVespa", "GameRight", 1771)
        self.assertEqual(verdict["state"], "green")
        self.assertEqual(verdict["status"], "PASS")
        self.assertEqual([c["name"] for c in verdict["checks"]], ["prove"])
        # A fact attributed to the standing head joins
        # the judged set, and its wait is the verdict.
        self.db.execute(
            "UPDATE pull_requests SET checks = checks ||"
            " '{\"docs\": {\"state\": \"queued\", \"conclusion\": null,"
            " \"updated_at\": \"2026-12-22T10:07:00Z\","
            " \"head_sha\": \"abc123\"}}'::jsonb WHERE id = %s",
            (self.pr,),
        )
        self.db.commit()
        verdict = domainread.pr_verdict(self.db, "ViraXVespa", "GameRight", 1771)
        self.assertEqual(verdict["state"], "unsettled")
        self.assertEqual(verdict["pending"], ["docs"])
        self.assertEqual(verdict["status"], "FAIL")

    def test_pr_verdict_over_a_blank_head_is_unknown(self):
        # A row naming no head: no verdict is derived
        # over checks that cannot be attributed, and
        # the answer states the ground — never a green
        # composed over a head it cannot name.
        self.db.execute(
            "UPDATE pull_requests SET head = '' WHERE id = %s",
            (self.pr,),
        )
        self.db.commit()
        verdict = domainread.pr_verdict(self.db, "ViraXVespa", "GameRight", 1771)
        self.assertEqual(verdict["state"], "unknown")
        self.assertEqual(verdict["status"], "FAIL")
        self.assertIn("names no head", verdict["lines"][0])
