"""The landing-procedure runner (issue #1039): the
stated happy path as a script that signals on
failure.

The proof the issue names:

- a green landing completes under the runner with the
  same read-backs the hand procedure produces — the
  board recording the merge and its sha;
- a landing with a deliberately reddened check stops
  at that check, signals, and moves nothing past it:
  no merge call stands in the fake board's log;
- the release form carries its steps in order — tag
  on the merge commit, Publish watched to success,
  every distribution the tree declares read back, the
  Release object standing — and its publish watch
  accepts only a run its own dispatch created, never
  an earlier release's completed run.

The board is a fake `gh` (every call logged, the PR's
state flipping on the merge call); the judge is the
real `gameright status pr-verify` over canned
connector-shaped reads, so the verdicts are the
shipped judge's. PyPI is the one seam doubled in
process: the release test patches the module's
`pypi_read` and checks it was consulted once per
distribution the tree declares.
"""
from __future__ import annotations

import contextlib
import importlib.util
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

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "tools" / "landing-run.py"
HEAD = "1" * 40
MERGE = "2" * 40


def _load():
    spec = importlib.util.spec_from_file_location("landing_run", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _pr(merged: bool) -> dict:
    base = {
        "number": 4242, "title": "A landing", "body": "",
        "head": {"sha": HEAD, "ref": "feat/x"},
        "base": {"ref": "main"},
    }
    if merged:
        base.update({"state": "closed", "merged": True,
                     "merged_at": "2026-12-18T00:00:00Z",
                     "merge_commit_sha": MERGE,
                     "mergeable": None, "mergeable_state": "unknown"})
    else:
        base.update({"state": "open", "merged": False,
                     "merge_commit_sha": None,
                     "mergeable": True, "mergeable_state": "clean"})
    return base


def _runs(sha: str, failing: str | None = None) -> dict:
    def run(name, conclusion):
        return {"name": name, "status": "completed",
                "conclusion": conclusion,
                "started_at": "2026-12-18T00:00:00Z",
                "head_sha": sha, "check_suite": {"id": 7}}
    return {"total_count": 2, "check_runs": [
        run("tests", "failure" if failing == "tests" else "success"),
        run("prove", "failure" if failing == "prove" else "success"),
    ]}


FAKE_GH = r'''
import json, os, sys
from datetime import datetime, timezone
argv = sys.argv[1:]
d = os.environ["FAKE_GH_DIR"]
with open(os.path.join(d, "calls.log"), "a", encoding="utf-8") as fh:
    fh.write(" ".join(argv) + "\n")
def load(name):
    with open(os.path.join(d, name), encoding="utf-8") as fh:
        return json.load(fh)
if argv[:1] == ["api"]:
    path = argv[1]
    if "/pulls/" in path:
        merged = os.path.exists(os.path.join(d, "merged.marker"))
        print(json.dumps(load("pr_merged.json" if merged else "pr_open.json")))
    elif "/commits/" in path:
        sha = path.split("/commits/")[1].split("/")[0]
        merge_sha = load("pr_merged.json")["merge_commit_sha"]
        print(json.dumps(load("cr_merge.json" if sha == merge_sha else "cr_head.json")))
    elif path.endswith("/git/refs"):
        kv = {}
        it = iter(argv[2:])
        for tok in it:
            if tok == "-f":
                k, v = next(it).split("=", 1)
                kv[k] = v
        with open(os.path.join(d, "tag.json"), "w", encoding="utf-8") as fh:
            json.dump(kv, fh)
        print(json.dumps({"ref": kv.get("ref"), "object": {"sha": kv.get("sha")}}))
    elif "/git/ref/tags/" in path:
        kv = load("tag.json")
        print(json.dumps({"ref": "refs/tags/x", "object": {"sha": kv.get("sha")}}))
    else:
        print("{}")
    sys.exit(0)
if argv[:2] == ["pr", "merge"]:
    open(os.path.join(d, "merged.marker"), "w").close()
    sys.exit(0)
if argv[:2] == ["workflow", "run"]:
    sys.exit(0)
if argv[:2] == ["run", "list"]:
    if os.environ.get("FAKE_GH_RUNS_MODE") == "old":
        runs = [{"databaseId": 50, "status": "completed",
                 "conclusion": "success", "createdAt": "2020-01-01T00:00:00Z"}]
    else:
        now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        runs = [{"databaseId": 99, "status": "completed",
                 "conclusion": "success", "createdAt": now}]
    print(json.dumps(runs))
    sys.exit(0)
if argv[:2] == ["release", "create"]:
    print("https://example.invalid/releases/v")
    sys.exit(0)
if argv[:2] == ["release", "view"]:
    print(json.dumps({"tagName": argv[2]}))
    sys.exit(0)
sys.exit(1)
'''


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
        run = self._run("--release", "9.9.9",
                        "--notes-file", str(self.tmp / "notes.md"),
                        "--root", str(ROOT),
                        "--settle-timeout", "3",
                        env_extra={"FAKE_GH_RUNS_MODE": "old"})
        self.assertNotEqual(run.returncode, 0)
        self.assertIn("SIGNAL: step publish", run.stdout)
        calls = self._calls()
        self.assertIn("git/refs", calls)       # the tag step stood
        self.assertNotIn("release create", calls)  # nothing past publish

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
