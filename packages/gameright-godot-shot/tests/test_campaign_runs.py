from __future__ import annotations
from campaignkit import *  # noqa: F401,F403
import json
import os
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from campaignkit import SRCS, build_tree, fake_godot, recipe, run_cli, write_campaign


class CampaignTests(unittest.TestCase):
    def setUp(self):
        self._td = tempfile.TemporaryDirectory()
        self.base = Path(self._td.name)
        self.counter = self.base / "counter.txt"

    def fake(self, name: str, *, sleep: bool = False, frames: int = 5) -> Path:
        return fake_godot(self.base, self.counter, tag=name, sleep=sleep, frames=frames)

    def tearDown(self):
        self._td.cleanup()

    def captures(self, name: str) -> int:
        if not self.counter.exists():
            return 0
        return self.counter.read_text().splitlines().count(name)

    def state(self) -> dict:
        return json.loads((self.base / "campaign.progress.json").read_text())

    def test_full_run_verifies_and_checkpoints(self):
        for name in ("a", "b"):
            build_tree(self.base, name)
        camp = write_campaign(self.base, [recipe("a", self.fake("a")), recipe("b", self.fake("b"))])
        code, out = run_cli(["shot", "campaign", str(camp)])
        self.assertEqual(code, 0, out)
        self.assertIn("RESULT PASS builds=2 verified=2 skipped=0 failed=0", out)
        state = self.state()
        for name in ("a", "b"):
            rec = state["builds"][name]
            self.assertEqual(rec["status"], "verified")
            self.assertEqual(rec["probe"]["w"], 16)
            self.assertEqual(rec["attempts"], 1)
            self.assertTrue((self.base / "clips" / f"{name}.mp4").is_file())

    def test_resume_skips_on_the_record_not_the_file(self):
        build_tree(self.base, "a")
        camp = write_campaign(self.base, [recipe("a", self.fake("a"))])
        code, out = run_cli(["shot", "campaign", str(camp)])
        self.assertEqual(code, 0, out)
        (self.base / "clips" / "a.mp4").unlink()  # the clip is gone...
        code, out = run_cli(["shot", "campaign", str(camp)])
        self.assertEqual(code, 0, out)  # ...but the record still skips it
        self.assertIn("skipped=1", out)
        self.assertEqual(self.captures("a"), 1)
        code, out = run_cli(["shot", "campaign", str(camp), "--force"])
        self.assertEqual(code, 0, out)
        self.assertEqual(self.captures("a"), 2)  # --force does re-capture

    def test_verify_failure_is_recorded_and_the_campaign_continues(self):
        for name in ("a", "b"):
            build_tree(self.base, name)
        camp = write_campaign(self.base, [
            recipe("a", self.fake("a"), verify={"min_sec": 999}),
            recipe("b", self.fake("b"))])
        code, out = run_cli(["shot", "campaign", str(camp)])
        self.assertEqual(code, 1, out)
        self.assertIn("RESULT FAIL builds=2 verified=1 skipped=0 failed=1", out)
        state = self.state()
        self.assertEqual(state["builds"]["a"]["status"], "failed")
        self.assertIn("under the declared min_sec 999", state["builds"]["a"]["notes"])
        self.assertEqual(state["builds"]["b"]["status"], "verified")

    def test_refusals_write_nothing(self):
        cases = [
            {"name": "x", "builds": []},
            {"name": "x", "builds": [recipe("a", self.fake("a")), recipe("a", self.fake("a"))]},
            {"name": "x", "builds": [{**recipe("a", self.fake("a")), "bogus": 1}]},
            {"name": "x", "builds": [{"id": "a", "root": "a"}]},
        ]
        for data in cases:
            path = self.base / "campaign.json"
            path.write_text(json.dumps(data), encoding="utf-8")
            code, out = run_cli(["shot", "campaign", str(path)])
            self.assertEqual(code, 1, out)
            self.assertFalse((self.base / "campaign.progress.json").exists(), data)

    def test_corrupt_state_refuses_and_dry_run_writes_nothing(self):
        build_tree(self.base, "a")
        camp = write_campaign(self.base, [recipe("a", self.fake("a"))])
        state_path = self.base / "campaign.progress.json"
        state_path.write_text("{not json", encoding="utf-8")
        code, out = run_cli(["shot", "campaign", str(camp)])
        self.assertEqual(code, 1, out)
        self.assertIn("does not read as JSON", out)
        self.assertEqual(state_path.read_text(), "{not json")
        state_path.unlink()
        code, out = run_cli(["shot", "campaign", str(camp), "--dry-run"])
        self.assertEqual(code, 0, out)
        self.assertIn("a: would capture", out)
        self.assertFalse(state_path.exists())

    def test_kill_and_resume(self):
        for name in ("a", "b", "c"):
            build_tree(self.base, name)
        sleeper = self.fake("b", sleep=True)
        camp = write_campaign(self.base, [
            recipe("a", self.fake("a")), recipe("b", sleeper), recipe("c", self.fake("c"))])
        env = dict(os.environ, PYTHONPATH=os.pathsep.join(SRCS))
        proc = subprocess.Popen(
            [sys.executable, "-c",
             "import sys; from gameright.core.cli import main; sys.exit(main())",
             "shot", "campaign", str(camp)],
            cwd=self.base, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            text=True, start_new_session=True)
        state_path = self.base / "campaign.progress.json"
        deadline = time.time() + 90
        try:
            while time.time() < deadline:
                if state_path.exists():
                    state = json.loads(state_path.read_text())
                    if state["builds"].get("a", {}).get("status") == "verified" \
                            and self.captures("b") >= 1:
                        break
                time.sleep(0.2)
            else:
                self.fail("the campaign never checkpointed build a")
        finally:
            if os.name == "nt":
                subprocess.run(
                    ["taskkill", "/PID", str(proc.pid), "/T", "/F"],
                    capture_output=True)
            else:
                os.killpg(proc.pid, signal.SIGKILL)
            proc.wait(timeout=30)
        state = json.loads(state_path.read_text())  # the record survived the kill
        self.assertEqual(state["builds"]["a"]["status"], "verified")
        self.assertNotEqual(state["builds"].get("b", {}).get("status"), "verified")
        camp = write_campaign(self.base, [
            recipe("a", self.fake("a")), recipe("b", self.fake("b")), recipe("c", self.fake("c"))])
        code, out = run_cli(["shot", "campaign", str(camp)])
        self.assertEqual(code, 0, out)
        self.assertIn("skipped=1", out)
        self.assertEqual(self.captures("a"), 1)  # a was not re-captured
        state = self.state()
        for name in ("a", "b", "c"):
            self.assertEqual(state["builds"][name]["status"], "verified")


if __name__ == "__main__":
    unittest.main()
