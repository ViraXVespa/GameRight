from __future__ import annotations
from landingrunkit import *  # noqa: F401,F403
import contextlib
import io
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from landingrunkit import FAKE_GH, HEAD, MERGE, ROOT, SCRIPT, _load, _pr, _runs


@unittest.skipUnless(shutil.which("gameright"),
                     "gameright is not installed in this environment")
class LandingRunTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        tmp = Path(self._tmp.name)
        self.board = tmp / "board"
        self.board.mkdir()
        (self.board / "pr_open.json").write_text(json.dumps(_pr(False)), encoding="utf-8")
        (self.board / "pr_merged.json").write_text(json.dumps(_pr(True)), encoding="utf-8")
        (self.board / "cr_head.json").write_text(json.dumps(_runs(HEAD)), encoding="utf-8")
        (self.board / "cr_merge.json").write_text(json.dumps(_runs(MERGE)), encoding="utf-8")
        (self.board / "calls.log").write_text("", encoding="utf-8")
        bin_dir = tmp / "bin"
        bin_dir.mkdir()
        gh = bin_dir / "gh"
        gh.write_text(f"#!{sys.executable}\n" + FAKE_GH, encoding="utf-8")
        gh.chmod(gh.stat().st_mode | stat.S_IXUSR)
        self.gh = gh
        self.env = dict(os.environ)
        self.env["PATH"] = f"{bin_dir}:{self.env['PATH']}"
        self.env["FAKE_GH_DIR"] = str(self.board)
        self.tmp = tmp

    def tearDown(self):
        self._tmp.cleanup()

    def _calls(self) -> str:
        return (self.board / "calls.log").read_text(encoding="utf-8")

    def _run(self, *extra, env_extra=None):
        env = dict(self.env)
        if env_extra:
            env.update(env_extra)
        return subprocess.run(
            [sys.executable, str(SCRIPT),
             "--repo", "ViraXVespa/GameRight", "--pr", "4242",
             "--gh", str(self.gh),
             "--gameright", shutil.which("gameright"),
             "--poll", "0.2", "--settle-timeout", "60", *extra],
            capture_output=True, text=True, env=env, timeout=180)

    def test_green_landing_completes_with_board_readback(self):
        run = self._run()
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        self.assertIn(f"RESULT PASS pr=4242 merge={MERGE}", run.stdout)
        self.assertIn("read-back: the board records PR #4242 merged", run.stdout)
        calls = self._calls()
        self.assertEqual(calls.count("pr merge"), 1)
        # the judgement precedes the merge in the call order
        self.assertLess(calls.index("commits"), calls.index("pr merge"))

    def test_reddened_check_stops_at_the_judge(self):
        (self.board / "cr_head.json").write_text(
            json.dumps(_runs(HEAD, failing="tests")), encoding="utf-8")
        run = self._run()
        self.assertNotEqual(run.returncode, 0)
        self.assertIn("SIGNAL: step judge", run.stdout)
        self.assertIn("tests", run.stdout)
        calls = self._calls()
        self.assertNotIn("pr merge", calls)
        self.assertNotIn("workflow", calls)

    def test_publish_watch_ignores_an_earlier_releases_run(self):
        # The bound is sized to the watch's proof: at the 0.2s poll
        # the watch reads the list several times inside 1s, each read
        # refusing the earlier run, before the bound expires — the
        # specimen judges the refusal and the expiry, not the count
        # of identical re-reads past them (GR #2649).
        run = self._run("--release", "9.9.9",
                        "--notes-file", str(self.tmp / "notes.md"),
                        "--root", str(ROOT),
                        "--settle-timeout", "1",
                        env_extra={"FAKE_GH_RUNS_MODE": "old"})
        self.assertNotEqual(run.returncode, 0)
        self.assertIn("SIGNAL: step publish", run.stdout)
        calls = self._calls()
        self.assertIn("git/refs", calls)       # the tag step stood
        self.assertNotIn("release create", calls)  # nothing past publish
        # the watch polled and kept refusing before it signalled:
        # its list read stands more than once in the call order
        self.assertGreaterEqual(calls.count("run list"), 2)

    def test_release_form_completes_in_process(self):
        module = _load()
        consulted = []

        def fake_pypi(name, version, base):
            consulted.append(name)
            return True, f"{name} {version} stands on PyPI"

        from landing_run import release as release_piece
        release_piece.pypi_read = fake_pypi
        notes = self.tmp / "notes.md"
        notes.write_text("notes", encoding="utf-8")
        out = io.StringIO()
        env = dict(self.env)
        old_env = dict(os.environ)
        os.environ.update(env)
        try:
            with contextlib.redirect_stdout(out):
                code = module.main([
                    "--repo", "ViraXVespa/GameRight", "--pr", "4242",
                    "--gh", str(self.gh),
                    "--gameright", shutil.which("gameright"),
                    "--poll", "0.2", "--settle-timeout", "60",
                    "--release", "9.9.9", "--notes-file", str(notes),
                    "--root", str(ROOT),
                ])
        finally:
            os.environ.clear()
            os.environ.update(old_env)
        text = out.getvalue()
        self.assertEqual(code, 0, text)
        self.assertIn("RESULT PASS pr=4242", text)
        self.assertIn("release=v9.9.9", text)
        calls = self._calls()
        self.assertIn("git/refs", calls)
        self.assertIn("workflow run publish.yml", calls)
        self.assertIn("release create v9.9.9", calls)
        # PyPI was consulted once per distribution the tree declares
        self.assertEqual(sorted(consulted), module.tree_dists(ROOT))


class TreeDistsTests(unittest.TestCase):
    def test_tree_dists_reads_the_trees_own_list(self):
        module = _load()
        names = module.tree_dists(ROOT)
        self.assertEqual(sorted(names), [
            "gameright", "gameright-core", "gameright-doc",
            "gameright-godot", "gameright-godot-shot", "gameright-img",
            "gameright-look", "gameright-media", "gameright-prove",
            "gameright-signal",
        ])


if __name__ == "__main__":
    unittest.main()
