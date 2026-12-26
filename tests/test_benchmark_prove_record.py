"""The prove benchmark recorder's validation law
(state/benchmarks/runner/proverecord.py, issue #545 S6).

The Full-setup corpus (design §6) is written only through the
validating recorder, under the programme's measurement law
(#188): completeness is the coverage read's four zeros as
counts; correctness runs both ways — a complete row must pass
the subject clean AND catch every planted mutation; an
efficiency figure counts only on a usable result; tokens split
in/out with the instrument named, or null — never invented;
underscoped and unusable results are first-class rows that must
name their reason. Medians in the rendered summary are over
successful runs only, quoted at n>=3. The recorder is driven as
a module with its results path redirected to a temp directory;
the real results record is never touched.
"""
from __future__ import annotations

import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

# The recorder is split into state/benchmarks/runner/proverecord/ (issue #1942);
# main reads RESULTS from its rows piece, which the tests redirect.
import sys  # noqa: E402
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "state" / "benchmarks" / "runner"))
from proverecord import rows as _rows  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
PROVERECORD_PY = ROOT / "state" / "benchmarks" / "runner" / "proverecord.py"

COVERAGE = {
    "cases": 8, "live": 7, "skipped": 1, "disabled": 0,
    "uncovered_areas": 0, "unrouted_cases": 0,
    "unproved_cases": 0, "unreached_shot_states": 0,
}
CORRECTNESS = {
    "clean_verdict": "pass",
    "clean_checks": "scorer re-ran every case on the clean tree",
    "mutations_planted": 6, "mutations_caught": 6,
    "mutations_missed": [],
}


def _load_proverecord():
    spec = importlib.util.spec_from_file_location(
        "benchmark_proverecord", PROVERECORD_PY)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _argv(**overrides) -> list:
    args = {
        "subject": "prove-godot-harbor", "task": "full-setup",
        "arm": "with-skills", "scenario": "shared", "rep": 1,
        "coverage": json.dumps(COVERAGE),
        "correctness": json.dumps(CORRECTNESS),
        "completion": "complete", "usability": "usable",
        "unusable_reason": None,
        "gameright_version": "0.3.2+tree",
        "provenance": "test", "agent_id": "agent-1", "model": "m",
        "input_tokens": 100, "output_tokens": 20,
        "total_tokens": None, "tool_calls": 9, "steps": 4,
        "duration_seconds": None, "instrument": "test-instrument",
        "godot_version": "4.7.2", "date": "2026-12-14",
        "notes": "",
    }
    args.update(overrides)
    argv = []
    for key, value in args.items():
        if value is None:
            continue
        argv += [f"--{key.replace('_', '-')}", str(value)]
    return ["add"] + argv


class ProveRecordTests(unittest.TestCase):
    def setUp(self):
        self.mod = _load_proverecord()
        self.tmp = tempfile.TemporaryDirectory()
        self.results = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def add(self, **overrides) -> int:
        argv = _argv(**overrides)
        old = _rows.RESULTS
        _rows.RESULTS = self.results
        try:
            return self.mod.main(argv)
        finally:
            _rows.RESULTS = old

    def rows(self) -> list:
        return self.mod._load(self.results / self.mod.RUNS_FILE)

    def test_a_complete_usable_row_records(self):
        self.assertEqual(self.add(), 0)
        (row,) = self.rows()
        self.assertEqual(row["total_tokens"], 120)
        self.assertEqual(row["coverage"]["unproved_cases"], 0)
        self.assertEqual(row["correctness"]["mutations_caught"], 6)

    def test_a_complete_row_with_a_nonzero_zero_is_refused(self):
        cov = dict(COVERAGE, unreached_shot_states=1)
        with self.assertRaises(SystemExit):
            self.add(coverage=json.dumps(cov))

    def test_a_complete_row_missing_a_mutation_is_refused(self):
        cor = dict(CORRECTNESS, mutations_caught=5,
                   mutations_missed=["ui-tide-board"])
        with self.assertRaises(SystemExit):
            self.add(correctness=json.dumps(cor))
        # The same row as a partial run records fine.
        self.assertEqual(
            self.add(completion="partial",
                     correctness=json.dumps(cor)), 0)

    def test_mutation_counts_must_account_for_every_plant(self):
        cor = dict(CORRECTNESS, mutations_caught=5)
        with self.assertRaises(SystemExit):
            self.add(completion="partial",
                     correctness=json.dumps(cor))

    def test_a_complete_row_red_on_the_clean_tree_is_refused(self):
        cor = dict(CORRECTNESS, clean_verdict="fail")
        with self.assertRaises(SystemExit):
            self.add(correctness=json.dumps(cor))

    def test_a_complete_row_that_is_underscoped_is_refused(self):
        with self.assertRaises(SystemExit):
            self.add(usability="underscoped",
                     unusable_reason="one monolith case for all areas")

    def test_an_unusable_row_must_name_its_reason(self):
        with self.assertRaises(SystemExit):
            self.add(completion="failed", usability="unusable")
        self.assertEqual(
            self.add(completion="failed", usability="unusable",
                     unusable_reason="the shots leg could not run"),
            0)

    def test_coverage_arithmetic_is_the_reads_own(self):
        cov = dict(COVERAGE, cases=9)
        with self.assertRaises(SystemExit):
            self.add(coverage=json.dumps(cov))

    def test_tokens_need_their_instrument(self):
        with self.assertRaises(SystemExit):
            self.add(instrument=None)

    def test_unmeasured_tokens_record_as_null(self):
        self.assertEqual(
            self.add(input_tokens=None, output_tokens=None,
                     instrument=None), 0)
        (row,) = self.rows()
        self.assertIsNone(row["total_tokens"])

    def test_validate_rereads_the_file(self):
        self.add()
        old = _rows.RESULTS
        _rows.RESULTS = self.results
        try:
            self.assertEqual(self.mod.main(["validate"]), 0)
        finally:
            _rows.RESULTS = old

    def test_render_quotes_medians_only_at_n3_successful(self):
        for rep in (1, 2):
            self.add(rep=rep)
        text = self.mod.render_summary(self.rows())
        self.assertIn("—", text)  # no median at n=2
        self.add(rep=3)
        text = self.mod.render_summary(self.rows())
        self.assertIn("120 over 3", text)


if __name__ == "__main__":
    unittest.main()
