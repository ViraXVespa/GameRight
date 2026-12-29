from __future__ import annotations
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal.domainwrite.checks_fold import (  # noqa: E402
    flatten_checks,
    fold_derived,
    fold_run,
    turn_over,
    wrap_checks,
)


def _fact(state="completed", conclusion="success",
          started="2026-12-29T07:06:15Z",
          updated="2026-12-29T07:08:00Z", head="a907baf68",
          suite=111, run_id=1001):
    return {
        "state": state, "conclusion": conclusion,
        "updated_at": updated, "head_sha": head,
        "started_at": started, "suite": suite,
        "run_id": run_id,
    }


class FoldRunTests(unittest.TestCase):
    """The fold (GR #2593): a run's identity is its
    (name, suite) slot, and a slot's standing run is
    its newest — the overwrite probe P5b caught,
    priced at the fold itself."""

    def test_two_suites_of_one_name_both_stand(self):
        # P5b's pair (GR #2584, ledger run 8): the
        # settled failing twin and the newer
        # cross-suite twin. Under the name-keyed
        # fold the second landing erased the first;
        # both stand now, each in its suite's slot.
        record = fold_run({}, "tests", _fact(
            conclusion="failure", suite=111, run_id=2002,
            started="2026-12-29T07:06:15Z",
            updated="2026-12-29T07:07:00Z"))
        record = fold_run(record, "tests", _fact(
            conclusion="cancelled", suite=222, run_id=2003,
            started="2026-12-29T07:09:18Z",
            updated="2026-12-29T07:10:00Z"))
        self.assertEqual(sorted(record["tests"]), ["111", "222"])
        self.assertEqual(
            record["tests"]["111"]["conclusion"], "failure")
        self.assertEqual(
            record["tests"]["222"]["conclusion"], "cancelled")

    def test_a_same_suite_rerun_supersedes(self):
        record = fold_run({}, "tests", _fact(
            conclusion="failure", run_id=2002))
        record = fold_run(record, "tests", _fact(
            conclusion="success", run_id=2009,
            started="2026-12-29T07:20:00Z",
            updated="2026-12-29T07:22:00Z"))
        self.assertEqual(
            record["tests"]["111"]["conclusion"], "success")
        self.assertEqual(record["tests"]["111"]["run_id"], 2009)

    def test_an_older_start_never_overwrites(self):
        # A retried or out-of-order delivery carrying
        # the suite's older run cannot move the
        # record backwards over its newer standing.
        record = fold_run({}, "tests", _fact(
            conclusion="success", run_id=2009,
            started="2026-12-29T07:20:00Z",
            updated="2026-12-29T07:22:00Z"))
        record = fold_run(record, "tests", _fact(
            conclusion="failure", run_id=2002))
        self.assertEqual(
            record["tests"]["111"]["conclusion"], "success")
        self.assertEqual(record["tests"]["111"]["run_id"], 2009)

    def test_one_runs_lifecycle_replaces_in_place(self):
        record = fold_run({}, "tests", _fact(
            state="in_progress", conclusion=None,
            updated="2026-12-29T07:06:15Z"))
        record = fold_run(record, "tests", _fact(
            conclusion="failure",
            updated="2026-12-29T07:08:00Z"))
        self.assertEqual(len(record["tests"]), 1)
        self.assertEqual(
            record["tests"]["111"]["conclusion"], "failure")

    def test_a_suiteless_run_lands_under_the_empty_key(self):
        record = fold_run({}, "prove", _fact(suite=None,
                                             run_id=None))
        self.assertEqual(sorted(record["prove"]), [""])

    def test_a_legacy_fact_wraps_at_the_first_landing(self):
        legacy = {"tests": {
            "state": "completed", "conclusion": "failure",
            "updated_at": "2026-12-29T07:07:00Z",
            "head_sha": "a907baf68"}}
        record = fold_run(legacy, "prove", _fact(
            suite=222, run_id=2003))
        self.assertEqual(sorted(record["tests"]), [""])
        self.assertEqual(
            record["tests"][""]["conclusion"], "failure")
        self.assertEqual(sorted(record["prove"]), ["222"])
        # The input record is not mutated.
        self.assertNotIn("prove", legacy)
        self.assertIn("state", legacy["tests"])


class FoldDerivedTests(unittest.TestCase):
    """The derived entry (GR #2446's re-read, folded
    by GR #2593's rule): the board's current word
    for the run standing in its slot."""

    def test_a_derived_entry_restates_its_slot(self):
        record = fold_run({}, "tests", _fact(
            state="queued", conclusion=None,
            updated="2026-12-29T07:06:15Z"))
        record = fold_derived(record, "tests", {
            "state": "completed", "conclusion": "success",
            "updated_at": "2026-12-29T07:30:00Z",
            "head_sha": "a907baf68", "started_at": "",
            "suite": 111, "run_id": None,
            "derived": "staleness re-read"})
        fact = record["tests"]["111"]
        self.assertEqual(fact["conclusion"], "success")
        # The run's start and identity stand from the
        # standing fact — the re-read carried neither.
        self.assertEqual(fact["started_at"], "2026-12-29T07:06:15Z")
        self.assertEqual(fact["run_id"], 1001)

    def test_a_derived_entry_takes_a_lone_slot_under_its_suite(self):
        # The standing slot's suite was never the
        # record's to know (a pre-cure fact): the
        # re-read names the suite, and the slot takes
        # that key — one standing run, not two.
        legacy = {"tests": {
            "state": "queued", "conclusion": None,
            "updated_at": "2026-12-29T07:00:00Z",
            "head_sha": "a907baf68"}}
        record = fold_derived(legacy, "tests", {
            "state": "completed", "conclusion": "success",
            "updated_at": "2026-12-29T07:30:00Z",
            "head_sha": "a907baf68", "started_at": "",
            "suite": 555, "run_id": None,
            "derived": "staleness re-read"})
        self.assertEqual(sorted(record["tests"]), ["555"])
        self.assertEqual(
            record["tests"]["555"]["conclusion"], "success")

    def test_an_entry_never_adopts_a_known_suite_slot(self):
        # The P5b re-run's first read (GR #2593): the
        # record's lone standing slot is the dispatch
        # suite's queued run; the re-read's entry for
        # the name is the first suite's settled run.
        # The entry lands in its own slot — the
        # standing run's slot, id, and start are not
        # its to take.
        record = fold_run({}, "tests", _fact(
            state="queued", conclusion=None, suite=222,
            run_id=2003, started="2026-12-29T08:54:48Z",
            updated="2026-12-29T08:54:48Z"))
        record = fold_derived(record, "tests", {
            "state": "completed", "conclusion": "failure",
            "updated_at": "2026-12-29T09:14:40Z",
            "head_sha": "a907baf68", "started_at": "",
            "suite": 111, "run_id": None,
            "derived": "staleness re-read"})
        self.assertEqual(sorted(record["tests"]), ["111", "222"])
        standing = record["tests"]["222"]
        self.assertEqual(standing["state"], "queued")
        self.assertEqual(standing["run_id"], 2003)
        self.assertEqual(
            record["tests"]["111"]["conclusion"], "failure")

    def test_a_stale_derived_entry_is_refused(self):
        record = fold_run({}, "tests", _fact(
            updated="2026-12-29T07:40:00Z"))
        record = fold_derived(record, "tests", {
            "state": "completed", "conclusion": "failure",
            "updated_at": "2026-12-29T07:30:00Z",
            "head_sha": "a907baf68", "started_at": "",
            "suite": 111, "run_id": None,
            "derived": "staleness re-read"})
        self.assertEqual(
            record["tests"]["111"]["conclusion"], "success")


class FlattenAndTurnoverTests(unittest.TestCase):
    def test_flatten_carries_every_standing_run(self):
        record = {"tests": {
            "111": _fact(conclusion="failure"),
            "222": _fact(conclusion="cancelled", suite=222,
                         run_id=2003)}}
        runs = flatten_checks(record)
        self.assertEqual(len(runs), 2)
        self.assertEqual(
            {run["name"] for run in runs}, {"tests"})
        self.assertEqual(
            {run["conclusion"] for run in runs},
            {"failure", "cancelled"})

    def test_flatten_reads_a_legacy_fact_as_one_run(self):
        runs = flatten_checks({"prove": {
            "state": "completed", "conclusion": "success",
            "updated_at": "2026-12-29T07:00:00Z",
            "head_sha": "a907baf68"}})
        self.assertEqual(len(runs), 1)
        self.assertEqual(runs[0]["name"], "prove")

    def test_wrap_leaves_a_suite_map_standing(self):
        record = {"tests": {"111": _fact()}}
        self.assertEqual(wrap_checks(record), record)

    def test_turnover_keeps_only_the_new_heads_slots(self):
        record = {"tests": {
                        "111": _fact(head="old1111"),
                        "222": _fact(head="new2222", suite=222)},
                    "prove": {
                        "111": _fact(head="old1111")}}
        turned = turn_over(record, "new2222")
        self.assertEqual(sorted(turned), ["tests"])
        self.assertEqual(sorted(turned["tests"]), ["222"])

    def test_turnover_judges_a_legacy_fact_as_one_slot(self):
        record = {"prove": {
            "state": "completed", "conclusion": "success",
            "updated_at": "2026-12-29T07:00:00Z",
            "head_sha": "new2222"}}
        self.assertEqual(
            sorted(turn_over(record, "new2222")), ["prove"])
        self.assertEqual(turn_over(record, "old1111"), {})


if __name__ == "__main__":
    unittest.main()
