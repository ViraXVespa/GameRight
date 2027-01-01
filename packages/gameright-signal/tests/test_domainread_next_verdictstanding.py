from __future__ import annotations
from domainreadkit import *  # noqa: F401,F403
import json
from gameright.signal import domainread  # noqa: E402


def _fact(state, conclusion=None, started=None, updated=None,
          head="abc123", suite=None):
    fact = {"state": state, "conclusion": conclusion,
            "head_sha": head}
    if started is not None:
        fact["started_at"] = started
    if updated is not None:
        fact["updated_at"] = updated
    if suite is not None:
        fact["suite"] = suite
    return fact


class DomainReadPostgres_part22:
    """The verdict standing (GR #3021): the standing
    pull-requests view carries the row's composed
    verdict as data — ``verdict`` and
    ``verdict_settled`` — derived in the view's SQL
    judged as ``pr_verdict`` judges. The specimen is
    the parity itself: over the shapes where a second
    derivation could disagree with the composition —
    the cluster rule's contests, supersession, the
    transitional forms — the view's standing and the
    composition's state stand equal, read off the
    same row in the same act."""

    def _stand(self, checks, head="abc123"):
        self.db.execute(
            "UPDATE pull_requests SET checks = %s::jsonb,"
            " head = %s WHERE id = %s",
            (json.dumps(checks), head, self.pr))
        self.db.commit()

    def _parity(self, checks, head="abc123"):
        self._stand(checks, head)
        composed = domainread.pr_verdict(
            self.db, "ViraXVespa", "GameRight", 1771)
        row = self.db.execute(
            "SELECT verdict, verdict_settled"
            " FROM standing_pull_requests WHERE id = %s",
            (self.pr,)).fetchone()
        self.assertIsNotNone(row)
        self.assertEqual(row[0], composed["state"])
        self.assertEqual(
            row[1], composed["state"] in ("green", "red"))
        return composed["state"]

    def test_the_transitional_bare_fact_reads_green(self):
        # The fixture's own form, stated whole: a bare
        # fact under its name, no suite map.
        state = self._parity({
            "prove": _fact("completed", "success",
                           updated="2026-12-22T10:00:00Z")})
        self.assertEqual(state, "green")

    def test_a_settled_red_stands_red(self):
        state = self._parity({
            "prove": {"101": _fact(
                "completed", "success",
                started="2026-12-22T10:00:00Z",
                updated="2026-12-22T10:01:00Z", suite=101)},
            "tests": {"101": _fact(
                "completed", "failure",
                started="2026-12-22T10:00:00Z",
                updated="2026-12-22T10:02:00Z", suite=101)}})
        self.assertEqual(state, "red")

    def test_a_pending_run_reads_unsettled(self):
        state = self._parity({
            "prove": {"101": _fact(
                "completed", "success",
                started="2026-12-22T10:00:00Z",
                updated="2026-12-22T10:01:00Z", suite=101)},
            "tests": {"101": _fact(
                "in_progress", None,
                started="2026-12-22T10:00:00Z",
                updated="2026-12-22T10:00:00Z", suite=101)}})
        self.assertEqual(state, "unsettled")

    def test_empty_checks_read_unsettled(self):
        self.assertEqual(self._parity({}), "unsettled")

    def test_a_headless_row_reads_unknown(self):
        state = self._parity({
            "prove": _fact("completed", "success",
                           updated="2026-12-22T10:00:00Z")},
            head="")
        self.assertEqual(state, "unknown")

    def test_facts_of_another_head_read_unsettled(self):
        state = self._parity({
            "prove": {"101": _fact(
                "completed", "success",
                started="2026-12-22T10:00:00Z",
                updated="2026-12-22T10:01:00Z",
                head="zzz999", suite=101)}})
        self.assertEqual(state, "unsettled")

    def test_a_settled_failure_dominates_a_disagreeing_suite(self):
        # Two suites carry the name; neither run starts
        # after the other's completion, so nothing is
        # superseded, and the settled failure dominates
        # the settled green standing beside it.
        state = self._parity({
            "tests": {
                "101": _fact("completed", "success",
                             started="2026-12-22T10:00:00Z",
                             updated="2026-12-22T10:01:00Z",
                             suite=101),
                "102": _fact("completed", "failure",
                             started="2026-12-22T10:00:00Z",
                             updated="2026-12-22T10:02:00Z",
                             suite=102)}})
        self.assertEqual(state, "red")

    def test_the_newest_cluster_rules_where_no_suite_fails(self):
        # An old suite's run still stands unsettled
        # beside a newer suite's settled green: where
        # no suite fails, the newest cluster across
        # suites rules, and the verdict is green — the
        # shape a facts-alone read would call a wait.
        state = self._parity({
            "tests": {
                "101": _fact("completed", "success",
                             started="2026-12-22T10:05:00Z",
                             updated="2026-12-22T10:06:00Z",
                             suite=101),
                "102": _fact("queued", None,
                             started="2026-12-22T09:00:00Z",
                             updated="2026-12-22T09:00:00Z",
                             suite=102)}})
        self.assertEqual(state, "green")

    def test_a_superseded_failure_drops_before_judging(self):
        # The same name's later run started after the
        # failure completed: the failure is displaced
        # by its successor and counts for nothing.
        state = self._parity({
            "tests": {
                "101": _fact("completed", "failure",
                             started="2026-12-22T10:00:00Z",
                             updated="2026-12-22T10:01:00Z",
                             suite=101),
                "102": _fact("completed", "success",
                             started="2026-12-22T10:02:00Z",
                             updated="2026-12-22T10:03:00Z",
                             suite=102)}})
        self.assertEqual(state, "green")

    def test_an_unsettled_suite_beside_a_failure_reads_unsettled(self):
        # The failing and unsettled suites are judged
        # together, and a kept run standing uncompleted
        # reads the verdict unsettled ahead of red —
        # the composition's own order.
        state = self._parity({
            "tests": {
                "101": _fact("completed", "failure",
                             started="2026-12-22T10:00:00Z",
                             updated="2026-12-22T10:01:00Z",
                             suite=101),
                "102": _fact("in_progress", None,
                             started="2026-12-22T09:59:00Z",
                             updated="2026-12-22T09:59:00Z",
                             suite=102)}})
        self.assertEqual(state, "unsettled")

    def test_an_unstamped_fact_judges_as_it_stands(self):
        # A fact carrying no stamps carries no age and
        # no cluster place but its own standing: judged
        # as it stands, in both forms.
        state = self._parity({
            "prove": {"": _fact("completed", "success")}})
        self.assertEqual(state, "green")
