"""``shot campaign`` freeze limits (#458): a build naming
``max_freeze_worst`` / ``max_freeze_total`` is held against
gameright-media's freeze scan — the frozen fixture fails with
the measured numbers in the record, an admitting limit verifies
with the stats on the probe, and no limit named means no scan.
Fixture helpers are shared from test_campaign.
"""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from test_campaign import build_tree, fake_godot, recipe, run_cli, write_campaign


class CampaignFreezeTests(unittest.TestCase):
    def setUp(self):
        self._td = tempfile.TemporaryDirectory()
        self.base = Path(self._td.name)
        self.counter = self.base / "counter.txt"

    def tearDown(self):
        self._td.cleanup()

    def fake(self, name: str, *, frames: int = 5) -> Path:
        return fake_godot(self.base, self.counter, tag=name, frames=frames)

    def state(self) -> dict:
        return json.loads((self.base / "campaign.progress.json").read_text())

    def test_freeze_limits_fail_and_pass_with_measured_numbers(self):
        # 60 identical frames at 30 fps: a ~2 s clip frozen end to end.
        for name in ("a", "b"):
            build_tree(self.base, name)
        camp = write_campaign(self.base, [
            recipe("a", self.fake("a", frames=60), verify={"max_freeze_worst": 1.0}),
            recipe("b", self.fake("b", frames=60),
                   verify={"max_freeze_worst": 5, "max_freeze_total": 5})])
        code, out = run_cli(["shot", "campaign", str(camp)])
        self.assertEqual(code, 1, out)
        self.assertIn("RESULT FAIL builds=2 verified=1 skipped=0 failed=1", out)
        state = self.state()
        rec_a = state["builds"]["a"]
        self.assertEqual(rec_a["status"], "failed")
        self.assertIn("is over the declared max_freeze_worst 1.0", rec_a["notes"])
        self.assertGreater(rec_a["probe"]["freeze"]["worst_run"], 1.0)
        rec_b = state["builds"]["b"]
        self.assertEqual(rec_b["status"], "verified")
        self.assertGreater(rec_b["probe"]["freeze"]["worst_run"], 0.4)
        self.assertEqual(rec_b["probe"]["freeze"]["freeze_total"],
                         rec_b["probe"]["freeze"]["worst_run"])

    def test_freeze_total_limit_names_its_own_sentence(self):
        build_tree(self.base, "a")
        camp = write_campaign(self.base, [
            recipe("a", self.fake("a", frames=60), verify={"max_freeze_total": 0.5})])
        code, out = run_cli(["shot", "campaign", str(camp)])
        self.assertEqual(code, 1, out)
        rec = self.state()["builds"]["a"]
        self.assertEqual(rec["status"], "failed")
        self.assertIn("is over the declared max_freeze_total 0.5", rec["notes"])

    def test_no_freeze_limits_means_no_scan(self):
        build_tree(self.base, "a")
        camp = write_campaign(self.base, [recipe("a", self.fake("a", frames=60))])
        code, out = run_cli(["shot", "campaign", str(camp)])
        self.assertEqual(code, 0, out)
        rec = self.state()["builds"]["a"]
        self.assertEqual(rec["status"], "verified")
        self.assertNotIn("freeze", rec["probe"])

    def test_malformed_freeze_limits_refuse_pre_write(self):
        for verify in ({"max_freeze_worst": "soon"}, {"max_freeze_total": True}):
            camp = write_campaign(self.base, [
                recipe("a", self.fake("a"), verify=verify)])
            code, out = run_cli(["shot", "campaign", str(camp)])
            self.assertEqual(code, 1, out)
            self.assertFalse((self.base / "campaign.progress.json").exists(), verify)


if __name__ == "__main__":
    unittest.main()
