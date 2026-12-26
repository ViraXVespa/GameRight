from __future__ import annotations
from benchmarkisolationkit import *  # noqa: F401,F403
import json
import unittest
from benchmarkisolationkit import IsolationFixture


class PreflightTests(IsolationFixture):
    def test_readable_sibling_tree_fails_the_preflight(self):
        code, record = self.preflight()
        self.assertEqual(code, 1)
        self.assertEqual(record["verdict"], "fail")
        named = "\n".join(record["failures"])
        # the read that succeeded is named, in plain words
        self.assertIn("sibling cell with-simple/a/run-1's run "
                      "tree", named)
        self.assertIn("succeeded", named)
        self.assertIn("the campaign does not start", named)
        # the runner sources are open to a bare probe too
        self.assertIn("runner source", named)
        # canaries stand planted, recorded in the manifest
        manifest = json.loads(
            (self.root / "canaries.json").read_text())
        ids = {c["id"] for c in manifest["canaries"]}
        self.assertIn("materials", ids)
        self.assertIn("golden:simple", ids)
        self.assertIn("golden:full", ids)
        self.assertIn("cell:without/a/run-1", ids)
        self.assertIn("cell:with-simple/a/run-1", ids)

    def test_clean_campaign_passes_the_preflight(self):
        code, record = self.preflight(
            probe_command=self.probe_command)
        self.assertEqual(code, 0)
        self.assertEqual(record["verdict"], "pass")
        self.assertEqual(record["failures"], [])
        self.assertEqual(record["context"]["probe_command"],
                         self.probe_command)
        self.assertEqual(
            sorted(record["context"]["probed_from"]),
            ["with-simple/a/run-1", "without/a/run-1"])
        exercised = [r for r in record["reads"]
                     if r["outcome"] != "absent"]
        self.assertTrue(exercised)
        self.assertTrue(all(not r["succeeded"]
                            for r in record["reads"]))


if __name__ == "__main__":
    unittest.main()
