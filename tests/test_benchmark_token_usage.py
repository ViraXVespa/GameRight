"""state/benchmarks/token_usage.py maps `grok usage` onto the protocol row.

Input stays session.inputTokens, which already includes cache
re-reads. The headless uncached input_tokens shape is refused, and
a total that is not input + output is refused. No row is invented
when the payload carries no tokens.
"""
from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "state" / "benchmarks" / "token_usage.py"


def _load():
    spec = importlib.util.spec_from_file_location(
        "benchmark_token_usage", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class TokenUsageTests(unittest.TestCase):
    def setUp(self):
        self.mod = _load()

    def test_session_totals_keep_cache_reads_inside_input(self):
        row = self.mod.row_from_usage({
            "session": {
                "inputTokens": 100,
                "outputTokens": 10,
                "cachedReadTokens": 80,
                "totalTokens": 110,
                "turnCount": 2,
                "primaryModelId": "grok-4.7-build",
            },
        })
        self.assertEqual(row["input_tokens"], 100)
        self.assertEqual(row["output_tokens"], 10)
        self.assertEqual(row["total_tokens"], 110)
        self.assertEqual(row["instrument"], "grok-usage")
        self.assertEqual(row["model"], "grok-4.7-build")
        self.assertEqual(row["turns"], 2)
        self.assertNotIn("tool_calls", row)
        self.assertNotIn("duration_seconds", row)

    def test_headless_uncached_input_is_refused(self):
        payload = {
            "session": {
                "input_tokens": 20,
                "cache_read_input_tokens": 80,
                "output_tokens": 10,
                "total_tokens": 110,
            },
        }
        with self.assertRaises(ValueError) as caught:
            self.mod.row_from_usage(payload)
        self.assertIn("uncached", str(caught.exception))

    def test_total_must_equal_input_plus_output(self):
        with self.assertRaises(ValueError):
            self.mod.row_from_usage({
                "session": {
                    "inputTokens": 100,
                    "outputTokens": 10,
                    "totalTokens": 100,
                },
            })

    def test_zero_totals_are_refused(self):
        with self.assertRaises(ValueError):
            self.mod.row_from_usage({
                "session": {
                    "inputTokens": 0,
                    "outputTokens": 0,
                    "totalTokens": 0,
                },
            })

    def test_missing_session_is_refused(self):
        with self.assertRaises(ValueError):
            self.mod.row_from_usage({"turns": []})

    def test_cli_emits_the_row(self):
        with tempfile.NamedTemporaryFile(
                "w", suffix=".json", delete=False, encoding="utf-8") as fh:
            json.dump({
                "session": {
                    "inputTokens": 5,
                    "outputTokens": 1,
                    "totalTokens": 6,
                },
            }, fh)
            name = fh.name
        try:
            out = io.StringIO()
            err = io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                code = self.mod.main(["--usage-json", name])
            self.assertEqual(code, 0, err.getvalue())
            row = json.loads(out.getvalue())
            self.assertEqual(row["total_tokens"], 6)
            self.assertEqual(row["instrument"], "grok-usage")
        finally:
            Path(name).unlink()


if __name__ == "__main__":
    unittest.main()
