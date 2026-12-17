"""``shot campaign`` (#383): fixture campaigns over fake-Godot
build trees (the test_shot2 fake's shape) — the full run verifies
and checkpoints; resume skips on the record, never the file; a
campaign killed mid-capture resumes from its checkpoint.
"""
from __future__ import annotations

import io
import json
import os
import signal
import subprocess
import sys
import tempfile
import time
import unittest

from fakebin import executable_form
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-media" / "src"))

from gameright.core import cli  # noqa: E402
from gameright.godot_shot import pngimg  # noqa: E402

DATA = {"movies": {"intro": {"scenario": "at-camp", "width": 16, "height": 16, "fps": 30}},
        "scenarios": {"at-camp": {"scene": "camp", "steps": []}}, "views": {}, "sets": {}}
SRCS = [str(p / "src") for p in sorted((Path(__file__).resolve().parents[2]).glob("gameright-*"))]


def run_cli(argv):
    stream = io.StringIO()
    return cli.main(argv, stream=stream), stream.getvalue()


def fake_godot(folder: Path, counter: Path, *, tag: str, sleep: bool = False,
               frames: int = 5) -> Path:
    import base64
    png = folder / "seed.png"
    if not png.exists():
        pngimg.write(png, pngimg.Image(64, 64, bytes((10, 20, 30, 255)) * 64 * 64))
    blob = base64.b64encode(png.read_bytes()).decode("ascii")
    script = folder / f"fake-{tag}.py"
    script.write_text(
        "#!/usr/bin/env python3\n"
        "import base64, sys, time\n"
        "from pathlib import Path\n"
        f"BLOB = {blob!r}\n"
        f"COUNTER = {str(counter)!r}\n"
        "argv = sys.argv[1:]\n"
        "if '--write-movie' not in argv:\n"
        "    sys.exit(0)\n"
        "with open(COUNTER, 'a') as fh:\n"
        f"    fh.write({tag!r} + '\\n')\n"
        + ("time.sleep(120)\n" if sleep else "")
        + "stem = Path(argv[argv.index('--write-movie') + 1])\n"
        "out = None\n"
        "for arg in argv:\n"
        "    if arg.startswith('--gameright-shot-out='):\n"
        "        out = Path(arg.split('=', 1)[1])\n"
        "stem.parent.mkdir(parents=True, exist_ok=True)\n"
        f"for i in range({frames}):\n"
        "    (stem.parent / ('f%08d.png' % i)).write_bytes(base64.b64decode(BLOB))\n"
        "if out:\n"
        "    out.parent.mkdir(parents=True, exist_ok=True)\n"
        "    out.write_bytes(base64.b64decode(BLOB))\n"
        "print('SHOT: mark name=start frame=0')\n"
        f"print('SHOT: mark name=end frame={frames - 1}')\n",
        encoding="utf-8")
    script.chmod(0o755)
    return executable_form(script)


def build_tree(base: Path, name: str) -> None:
    root = base / name
    (root / "tools" / "data").mkdir(parents=True)
    (root / "project.godot").write_text("; fake project\n", encoding="utf-8")
    (root / "tools" / "data" / "movies.json").write_text(json.dumps(DATA), encoding="utf-8")


def write_campaign(base: Path, builds: list[dict]) -> Path:
    path = base / "campaign.json"
    path.write_text(json.dumps({"name": "fixture", "builds": builds}), encoding="utf-8")
    return path


def recipe(name: str, godot: Path, **extra) -> dict:
    return {"id": name, "root": name, "movie": "intro", "out": f"clips/{name}.mp4",
            "godot": str(godot), **extra}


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
