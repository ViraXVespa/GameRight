"""The flow benchmark recorder's validation law
(state/benchmarks/runner/flowrecord.py, issue #552 S6).

The flow corpus (design §9) is written only through the
validating recorder, under the programme's measurement law
(design §5, #188): an efficiency figure counts only on a
usable result, so a "complete" row must carry quality verdict
pass and usability usable; tokens split in/out with the
instrument named, or null — never invented; underscoped and
unusable results are first-class rows that must name their
reason (design §6); and rows pool by arm descriptor, so the
recorded arm_hash must match the descriptor it stands over.
The summary renders medians over successful runs only, quoted
at n>=3. The recorder is driven as a module with its results
path redirected to a temp directory; the real results record
is never touched.
"""
from __future__ import annotations

import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

# The recorder is split into state/benchmarks/runner/flowrecord/ (issue #1942);
# main reads RESULTS from its rows piece, which the tests redirect.
import sys  # noqa: E402
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "state" / "benchmarks" / "runner"))
from flowrecord import rows as _rows  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
FLOWRECORD_PY = ROOT / "state" / "benchmarks" / "runner" / "flowrecord.py"

PIPELINE = {
    "gather": {"enabled": True, "impl": "assembly",
               "language": "flow-gather-assembly", "version": 1},
    "understand": {"enabled": True, "impl": None,
                   "language": "flow-understand", "version": 1},
    "implement": {"enabled": True, "impl": None,
                  "language": "flow-implement", "version": 1},
    "prove": {"enabled": True, "impl": "prove-cases",
              "language": "flow-prove", "version": 1},
}


def _load_flowrecord():
    spec = importlib.util.spec_from_file_location(
        "benchmark_flowrecord", FLOWRECORD_PY)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _argv(**overrides) -> list:
    args = {
        "subject": "flow-bug-vault", "task": "batch-atomicity",
        "arm": "full", "pipeline": json.dumps(PIPELINE),
        "g_scenario": "gameright-flow", "completion": "complete",
        "quality_verdict": "pass",
        "quality_checks": "subject unittest suite green; custody check pass",
        "usability": "usable", "unusable_reason": None,
        "gameright_version": "0.3.2+tree",
        "provenance": "test", "agent_id": "agent-1", "model": "m",
        "input_tokens": 100, "output_tokens": 20, "total_tokens": None,
        "tool_calls": 9, "reads_beyond_packet": 1, "steps": 4,
        "duration_seconds": None, "instrument": "test-instrument",
        "date": "2026-12-14", "notes": "",
    }
    args.update(overrides)
    argv = []
    for key, value in args.items():
        if value is None:
            continue
        argv += [f"--{key.replace('_', '-')}", str(value)]
    return ["add"] + argv


class FlowRecordTests(unittest.TestCase):
    def setUp(self):
        self.mod = _load_flowrecord()
        self.tmp = tempfile.TemporaryDirectory()
        self.results = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def add(self, **overrides) -> int:
        # Drive main() with RESULTS redirected, as the record
        # tests do for record.py's paths.
        argv = _argv(**overrides)
        old = _rows.RESULTS
        _rows.RESULTS = self.results
        try:
            return self.mod.main(argv)
        finally:
            _rows.RESULTS = old

    def rows(self) -> list:
        return self.mod._load(self.results / self.mod.RUNS_FILE)

    def test_a_complete_usable_row_records_with_its_hash(self):
        self.assertEqual(self.add(), 0)
        (row,) = self.rows()
        self.assertEqual(row["total_tokens"], 120)
        self.assertEqual(
            row["arm_hash"],
            self.mod.arm_hash("full", PIPELINE, "gameright-flow"))
        self.assertEqual(row["quality"]["verdict"], "pass")

    def test_a_complete_row_with_failed_quality_is_refused(self):
        with self.assertRaises(SystemExit):
            self.add(quality_verdict="fail")

    def test_a_complete_row_that_is_underscoped_is_refused(self):
        with self.assertRaises(SystemExit):
            self.add(usability="underscoped",
                     unusable_reason="the packet omitted the fee helper")

    def test_an_unusable_row_must_name_its_reason(self):
        with self.assertRaises(SystemExit):
            self.add(completion="failed", quality_verdict="fail",
                     usability="unusable")
        self.assertEqual(
            self.add(completion="failed", quality_verdict="fail",
                     usability="unusable",
                     unusable_reason="arm not built (stretch)"), 0)

    def test_tokens_need_their_instrument(self):
        with self.assertRaises(SystemExit):
            self.add(instrument=None)

    def test_unmeasured_tokens_record_as_null(self):
        self.assertEqual(
            self.add(input_tokens=None, output_tokens=None,
                     instrument=None), 0)
        (row,) = self.rows()
        self.assertIsNone(row["total_tokens"])

    def test_a_mismatched_total_is_refused(self):
        with self.assertRaises(SystemExit):
            self.add(total_tokens=999)

    def test_a_descriptor_missing_a_step_field_is_refused(self):
        bad = json.loads(json.dumps(PIPELINE))
        del bad["prove"]["version"]
        with self.assertRaises(SystemExit):
            self.add(pipeline=json.dumps(bad))

    def test_validate_rereads_the_standing_rows(self):
        self.add()
        old = _rows.RESULTS
        _rows.RESULTS = self.results
        try:
            self.assertEqual(self.mod.main(["validate"]), 0)
        finally:
            _rows.RESULTS = old

    def test_the_summary_quotes_medians_only_at_three_successes(self):
        for _ in range(2):
            self.add()
        text = self.mod.render_summary(self.rows())
        self.assertIn("| flow-bug-vault | full | gameright-flow "
                      "| 2 | 2 | 2/2 | — |", text)
        self.add()
        text = self.mod.render_summary(self.rows())
        self.assertIn("120 over 3", text)

    def test_failed_runs_count_in_the_success_rate(self):
        self.add()
        self.add(completion="failed", quality_verdict="fail",
                 usability="unusable",
                 unusable_reason="the diff broke the subject suite")
        text = self.mod.render_summary(self.rows())
        self.assertIn("| 2 | 1 | 1/2 |", text)
        self.assertIn("the diff broke the subject suite", text)


if __name__ == "__main__":
    unittest.main()
