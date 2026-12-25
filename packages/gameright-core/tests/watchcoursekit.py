from __future__ import annotations
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from gameright.core import watchact, watchcourse, watchverdict


REPO = "example/repo"


PR = 9


BASELINE = '[{"path": "docs/a.md", "bytes": %d, "raises": []}]\n'


BASELINES_LINES = [
    "2026-12-24T00:00:00.0000000Z problem: docs/prove.md would rise from 78,888 to 81,110 "
    "bytes against its banked 78,888: baselines only ever move down. The remedy is a "
    "recorded raise.",
    "2026-12-24T00:00:01.0000000Z RESULT FAIL baselines=1 landing_with=HEAD defect=1",
    "Process completed with exit code 1.",
]


CATALOGS_BLOCK = [
    "======================================================================",
    "FAIL: test_gameright_own_tree_passes_catalogs (test_prove.CatalogsTests.test_gameright_own_tree_passes_catalogs)",
    "----------------------------------------------------------------------",
    "Traceback (most recent call last):",
    '  File "test_prove.py", line 10, in test_gameright_own_tree_passes_catalogs',
    "    self.assertEqual(outcome, 'PASS')",
    "AssertionError: 'FAIL' != 'PASS'",
    " : ['catalogs: the generated catalogs stand against the command registry', "
    "\"generated/mcp_tools.json is stale against the registry this check runs on — "
    "derived content: the landing regeneration in gameright setup generate "
    "regenerates it\", 'FAIL\\tjobs index carries no row for gameright signal "
    "assignment-record', '2 stale generated files']",
    "",
    "----------------------------------------------------------------------",
    "Ran 412 tests in 12.345s",
    "",
    "FAILED (failures=1)",
]


DEFECT_BLOCK = [
    "======================================================================",
    "FAIL: test_the_thing_holds (test_core.ThingTests.test_the_thing_holds)",
    "----------------------------------------------------------------------",
    "Traceback (most recent call last):",
    '  File "test_core.py", line 22, in test_the_thing_holds',
    "    self.assertTrue(holds)",
    "AssertionError: False is not true",
    "",
    "----------------------------------------------------------------------",
    "Ran 3 tests in 0.100s",
    "",
    "FAILED (failures=1)",
]


def _git(cwd, *args):
    proc = subprocess.run(
        ["git", "-C", str(cwd), *args], capture_output=True, text=True
    )
    if proc.returncode != 0:
        raise AssertionError(f"git {' '.join(args)} failed: {proc.stderr}")
    return proc.stdout.strip()


def _write(root, rel, text):
    target = Path(root) / rel
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")


class CourseFixture(unittest.TestCase):
    """A repo whose main moves under a red PR branch:
    the sibling landing banks its own baseline growth
    over the growth the branch banked."""

    conflict = False

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="watchcourse-"))
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.remote = self.tmp / "remote.git"
        subprocess.run(
            ["git", "init", "--bare", "-b", "main", str(self.remote)],
            check=True, capture_output=True,
        )
        seed = self.tmp / "seed"
        subprocess.run(
            ["git", "init", "-b", "main", str(seed)],
            check=True, capture_output=True,
        )
        self._ident(seed)
        _git(seed, "remote", "add", "origin", str(self.remote))
        _write(seed, "design/docs-baseline.json", BASELINE % 10)
        _write(seed, "docs/a.md", "a\n")
        _write(seed, "src.txt", "one\ntwo\nthree\n")
        _git(seed, "add", "-A")
        _git(seed, "commit", "-m", "seed")
        _git(seed, "push", "origin", "main")
        _git(seed, "checkout", "-b", "feature")
        _write(seed, "design/docs-baseline.json", BASELINE % 20)
        if self.conflict:
            _write(seed, "src.txt", "one\nTWO-FEATURE\nthree\n")
        else:
            _write(seed, "feature.txt", "the feature\n")
        _git(seed, "add", "-A")
        _git(seed, "commit", "-m", "the feature")
        _git(seed, "push", "origin", "feature")
        self.feature_sha = _git(seed, "rev-parse", "HEAD")
        _git(seed, "checkout", "main")
        _write(seed, "design/docs-baseline.json", BASELINE % 15)
        if self.conflict:
            _write(seed, "src.txt", "one\nTWO-MAIN\nthree\n")
        else:
            _write(seed, "main.txt", "the sibling landing\n")
        _git(seed, "add", "-A")
        _git(seed, "commit", "-m", "the sibling landing")
        _git(seed, "push", "origin", "main")
        self.main_sha = _git(seed, "rev-parse", "HEAD")
        self.work = self.tmp / "work"
        subprocess.run(
            ["git", "clone", str(self.remote), str(self.work)],
            check=True, capture_output=True,
        )
        self._ident(self.work)
        _git(self.work, "checkout", "feature")
        self.state = watchverdict.new_state()
        self.entry = watchverdict.register(self.state, REPO, PR, "desk", "feature")
        self.records: list[str] = []
        self.pr_obj = {
            "number": PR,
            "mergeable": True,
            "mergeable_state": "clean",
            "head": {"ref": "feature", "sha": self.feature_sha},
            "base": {"ref": "main", "sha": self.main_sha},
        }

    def _ident(self, repo):
        _git(repo, "config", "user.email", "watch-test@example.com")
        _git(repo, "config", "user.name", "Watch Test")

    def _record(self, repo, pr, text):
        self.records.append(text)
        return True

    def _rederive_ok(self, checkout, landing_with=None):
        _write(checkout, "design/docs-baseline.json", BASELINE % 20)
        return ["design/docs-baseline.json"], [], None

    def _reprove_ok(self, checkout, base_ref, failing):
        return True, []

    def _act(self, state, entry, *, pr_read, checkout, record, reprove, now):
        return watchact.reconcile_act(
            state, entry,
            pr_read=pr_read, checkout=checkout, record=record,
            reprove=reprove if reprove is not None else self._reprove_ok,
            now=now,
            rederive=self._rederive_ok,
            regenerate=lambda c: ([], None),
            verify=lambda c: (True, [], None),
        )

    def _board(self, failing):
        runs = [
            {"name": check["name"], "status": "completed",
             "conclusion": "failure", "head_sha": self.feature_sha}
            for check in failing
        ]
        runs.append(
            {"name": "lint", "status": "completed",
             "conclusion": "success", "head_sha": self.feature_sha}
        )
        return lambda repo, pr: {
            "pr": self.pr_obj, "runs": runs, "failing": failing,
        }

    def _remote_head(self, ref):
        return _git(self.work, "ls-remote", "origin", ref).split()[0]

    def course(self, failing, **overrides):
        kwargs = {
            "board": self._board(failing),
            "checkout": self.work,
            "record": self._record,
            "act": self._act,
        }
        kwargs.update(overrides)
        return watchcourse.run_course(self.state, self.entry, **kwargs)
