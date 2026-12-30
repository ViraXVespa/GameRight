from __future__ import annotations
from domainreadkit import *  # noqa: F401,F403
import json

from gameright.signal import domainread  # noqa: E402


def _fact(state="completed", conclusion="success",
          started="2026-12-29T07:06:15Z",
          updated="2026-12-29T07:08:00Z", head="abc123",
          suite=111, run_id=1001):
    return {
        "state": state, "conclusion": conclusion,
        "updated_at": updated, "head_sha": head,
        "started_at": started, "suite": suite,
        "run_id": run_id,
    }


class DomainReadPostgres_part16:
    """The serve form's judged set over the cured
    record (GR #2593): the cluster rule, judged on
    the record the fold now lands — probe P5b's
    pair (GR #2584, ledger run 8) as the specimen's
    shape."""

    def _set_checks(self, checks):
        self.db.execute(
            "UPDATE pull_requests SET checks = %s::jsonb"
            " WHERE id = %s",
            (json.dumps(checks), self.pr),
        )
        self.db.commit()

    def _verdict(self):
        return domainread.pr_verdict(
            self.db, "ViraXVespa", "GameRight", 1771)

    def test_the_verdict_carries_the_arming_standing(self):
        # GR #2884: the row's armed and draft
        # standings ride the answer and its fields —
        # the member the serve form carries — so a
        # desk's read of a pull request names its
        # arming beside its verdict.
        self.db.execute(
            "UPDATE pull_requests SET armed = %s,"
            " draft = %s WHERE id = %s",
            (True, False, self.pr))
        self.db.commit()
        verdict = self._verdict()
        self.assertIs(verdict["armed"], True)
        self.assertIs(verdict["draft"], False)
        self.assertIs(verdict["fields"]["armed"], True)
        self.assertIs(verdict["fields"]["draft"], False)
        self.db.execute(
            "UPDATE pull_requests SET armed = NULL"
            " WHERE id = %s", (self.pr,))
        self.db.commit()
        verdict = self._verdict()
        self.assertIsNone(verdict["armed"])
        self.assertIsNone(verdict["fields"]["armed"])

    def test_p5bs_pair_judges_the_failing_twin(self):
        # Run 8's pair, in the record's cured shape:
        # the failing twin settled in its suite; the
        # newer twin, from the dispatch suite, settled
        # cancelled. The judged table carries both,
        # and the failing set names the failing twin's
        # name. (No contest line stands on this pair:
        # both clusters are failing-coloured, so both
        # stand judged and none is set aside — the
        # contest line belongs to the green-twin
        # shape, proved below.)
        self._set_checks({"tests": {
            "141887570092": _fact(
                conclusion="failure",
                started="2026-12-29T07:06:15Z",
                updated="2026-12-29T07:07:00Z",
                suite=141887570092, run_id=162318527326),
            "141888842974": _fact(
                conclusion="cancelled",
                started="2026-12-29T07:09:18Z",
                updated="2026-12-29T07:10:00Z",
                suite=141888842974, run_id=162320025046),
        }})
        verdict = self._verdict()
        self.assertEqual(verdict["state"], "red")
        # The failing set names the name once per
        # judged failing run — both twins stand
        # judged and both are failing-coloured, so
        # the name stands twice: the file form's own
        # shape on this pair (run 8's read:
        # failing=['tests', 'tests']), and the two
        # forms agree on the set, the failing twin
        # standing in it.
        self.assertEqual(verdict["failing"], ["tests", "tests"])
        judged = {
            (run["name"], run["run_id"])
            for run in verdict["checks"]
        }
        self.assertEqual(judged, {
            ("tests", 162318527326), ("tests", 162320025046)})
        # The judged table carries the failing twin
        # standing in it — the line the pre-cure
        # record could not produce.
        self.assertIn("tests\tcompleted\tfailure",
                      verdict["table"])
        self.assertIn("tests\tcompleted\tcancelled",
                      verdict["table"])

    def test_a_green_newest_twin_does_not_carry_the_name(self):
        # The counterfactual the card prices: the
        # same pair with the newer twin green. Under
        # the name-keyed fold this head read green
        # over a settled failing twin; the cluster
        # rule judges the failure, and the green
        # cluster stands aside in a named contest.
        self._set_checks({"tests": {
            "111": _fact(conclusion="failure", run_id=2002),
            "222": _fact(conclusion="success", suite=222,
                         run_id=2003,
                         started="2026-12-29T07:09:18Z",
                         updated="2026-12-29T07:10:00Z"),
        }})
        verdict = self._verdict()
        self.assertEqual(verdict["state"], "red")
        self.assertEqual(verdict["failing"], ["tests"])
        self.assertTrue(any(
            "set aside" in line for line in verdict["lines"]))

    def test_a_same_suite_rerun_supersedes_its_failure(self):
        # The one supersede the rule allows across a
        # failure: the same suite's own newer run.
        # The record holds one run per (name, suite)
        # — the fold landed the re-run over the
        # failure — and the verdict composes green.
        self._set_checks({"tests": {
            "111": _fact(conclusion="success", run_id=2009,
                         started="2026-12-29T07:20:00Z",
                         updated="2026-12-29T07:22:00Z"),
        }})
        verdict = self._verdict()
        self.assertEqual(verdict["state"], "green")
        self.assertEqual(verdict["failing"], [])

    def test_the_newest_cluster_rules_where_no_suite_fails(self):
        # The cluster rule's other half: an older
        # suite's unsettled standing beside a newer
        # suite's settled green, no failure anywhere
        # — the newest cluster rules, as the file
        # form judges it.
        self._set_checks({"tests": {
            "111": _fact(state="in_progress", conclusion=None,
                         run_id=2002),
            "222": _fact(conclusion="success", suite=222,
                         run_id=2003,
                         started="2026-12-29T07:09:18Z",
                         updated="2026-12-29T07:10:00Z"),
        }})
        verdict = self._verdict()
        self.assertEqual(verdict["state"], "green")
        self.assertEqual(verdict["pending"], [])

    def test_a_legacy_failing_fact_judges_as_before(self):
        # The transitional form: a pre-cure row's
        # bare fact is the name's suite-less
        # standing, judged as it stands.
        self._set_checks({"prove": {
            "state": "completed", "conclusion": "failure",
            "updated_at": "2026-12-29T07:07:00Z",
            "head_sha": "abc123"}})
        verdict = self._verdict()
        self.assertEqual(verdict["state"], "red")
        self.assertEqual(verdict["failing"], ["prove"])

    def test_a_pending_twin_keeps_the_verdict_waiting(self):
        self._set_checks({"tests": {
            "111": _fact(conclusion="success", run_id=2002),
            "222": _fact(state="in_progress", conclusion=None,
                         suite=222, run_id=2003,
                         started="2026-12-29T07:09:18Z",
                         updated="2026-12-29T07:09:18Z"),
        }})
        verdict = self._verdict()
        self.assertEqual(verdict["state"], "unsettled")
        self.assertEqual(verdict["pending"], ["tests"])
