"""The standing-verdict read (issue #2090, act 4): the local
run does not re-perform a head whose board verdict stands.

The read's judgment is exercised over a fake command runner —
git and gh are the read's only outside reaches, and both are
seamed through the one runner the module is handed — so each
road and each fail-closed stand-down is proved without a
network or a board.
"""
from __future__ import annotations

import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from gameright.prove.affectedrun import affected
from gameright.prove.affectedverdict import standing_verdict

HEAD = "a" * 40
TREE = "b" * 40
MERGE = "c" * 40
REPO = "ViraXVespa/GameRight"


def check_run(run_id: int, *, name: str = "tests", conclusion: str = "success") -> dict:
    return {
        "name": name,
        "status": "completed",
        "conclusion": conclusion,
        "details_url": (
            f"https://github.com/{REPO}/actions/runs/{run_id}/job/{run_id}1"
        ),
    }


class FakeRunner:
    """Answers git from the tree's standing facts and gh from
    a path → payload table; an unlisted path fails, as an
    unreadable board does."""

    def __init__(self, gh: dict | None = None, *, dirty: str = "", remote: str | None = None):
        self.gh = gh or {}
        self.dirty = dirty
        self.remote = (
            f"https://github.com/{REPO}.git" if remote is None else remote
        )

    def __call__(self, args: list[str], cwd: Path) -> tuple[int, str]:
        if args[0] == "git":
            if args[1:] == ["rev-parse", "HEAD"]:
                return 0, HEAD + "\n"
            if args[1:] == ["rev-parse", "HEAD^{tree}"]:
                return 0, TREE + "\n"
            if args[1:] == ["status", "--porcelain"]:
                return 0, self.dirty
            if args[1:] == ["remote", "get-url", "origin"]:
                return (0, self.remote + "\n") if self.remote else (1, "")
            return 1, ""
        if args[0] == "gh" and args[1] == "api":
            payload = self.gh.get(args[2])
            if payload is None:
                return 1, ""
            return 0, json.dumps(payload)
        return 1, ""


def gh_table(*, runs: list[dict], events: dict[int, dict]) -> dict:
    table = {
        f"repos/{REPO}/commits/{HEAD}/check-runs?per_page=100": {
            "check_runs": runs,
        }
    }
    for run_id, payload in events.items():
        table[f"repos/{REPO}/actions/runs/{run_id}"] = payload
    return table


class StandingVerdictTests(unittest.TestCase):
    def test_road_one_a_push_verdict_on_head_itself(self):
        fake = FakeRunner(
            gh_table(
                runs=[check_run(101)],
                events={101: {"id": 101, "event": "push", "head_sha": HEAD}},
            )
        )
        kind, reason, pr = standing_verdict(Path("/tree"), fake)
        self.assertEqual(kind, "full")
        self.assertIn("101", reason)
        self.assertIsNone(pr)

    def test_road_one_a_dispatch_verdict_on_head_itself(self):
        fake = FakeRunner(
            gh_table(
                runs=[check_run(102)],
                events={
                    102: {"id": 102, "event": "workflow_dispatch", "head_sha": HEAD}
                },
            )
        )
        kind, _, _ = standing_verdict(Path("/tree"), fake)
        self.assertEqual(kind, "full")

    def test_a_push_verdict_on_another_sha_does_not_stand(self):
        fake = FakeRunner(
            gh_table(
                runs=[check_run(103)],
                events={103: {"id": 103, "event": "push", "head_sha": "d" * 40}},
            )
        )
        kind, reason, _ = standing_verdict(Path("/tree"), fake)
        self.assertEqual(kind, "")
        self.assertTrue(reason)

    def test_no_settled_verdict_stands_down(self):
        fake = FakeRunner(
            gh_table(runs=[check_run(104, conclusion="failure")], events={})
        )
        kind, reason, _ = standing_verdict(Path("/tree"), fake)
        self.assertEqual(kind, "")
        self.assertIn("no settled green", reason)

    def test_a_dirty_tree_stands_down(self):
        fake = FakeRunner(dirty=" M pkg/core.py\n")
        kind, reason, _ = standing_verdict(Path("/tree"), fake)
        self.assertEqual(kind, "")
        self.assertIn("uncommitted", reason)

    def test_an_unreadable_board_stands_down(self):
        fake = FakeRunner({})
        kind, reason, _ = standing_verdict(Path("/tree"), fake)
        self.assertEqual(kind, "")
        self.assertTrue(reason)

    def test_no_github_remote_stands_down(self):
        fake = FakeRunner(remote="https://example.com/other/repo.git")
        kind, reason, _ = standing_verdict(Path("/tree"), fake)
        self.assertEqual(kind, "")
        self.assertIn("no GitHub remote", reason)

    def _pr_table(self, merge_tree: str) -> dict:
        table = gh_table(
            runs=[check_run(105)],
            events={
                105: {
                    "id": 105,
                    "event": "pull_request",
                    "head_sha": MERGE,
                    "head_branch": "seat/thing",
                }
            },
        )
        table[f"repos/{REPO}/commits/{HEAD}/pulls"] = [
            {"number": 77, "head": {"sha": HEAD, "ref": "seat/thing"}}
        ]
        table[f"repos/{REPO}/pulls/77"] = {
            "number": 77,
            "merge_commit_sha": MERGE,
            "head": {"sha": HEAD, "ref": "seat/thing"},
        }
        table[f"repos/{REPO}/commits/{MERGE}"] = {
            "commit": {"tree": {"sha": merge_tree}}
        }
        return table

    def test_road_two_the_pr_verdict_over_an_identical_tree(self):
        fake = FakeRunner(self._pr_table(TREE))
        kind, reason, pr = standing_verdict(Path("/tree"), fake)
        self.assertEqual(kind, "pr")
        self.assertEqual(pr, 77)
        self.assertIn("byte-identical", reason)

    def test_road_two_a_moved_merge_tree_stands_down(self):
        fake = FakeRunner(self._pr_table("e" * 40))
        kind, reason, _ = standing_verdict(Path("/tree"), fake)
        self.assertEqual(kind, "")
        self.assertTrue(reason)


def _write(root: Path, rel: str, text: str) -> None:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _git(root: Path, *args: str) -> str:
    proc = subprocess.run(
        ["git", *args], cwd=root, capture_output=True, text=True, check=True
    )
    return proc.stdout.strip()


class LocalRunStandingTests(unittest.TestCase):
    """The run's own shape over a real tree: the verdict read
    is seamed at the stage's import, and the tree is a real
    two-commit git history the default derivation reads."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        _git(self.root, "init", "-q")
        _git(self.root, "config", "user.email", "test@example.invalid")
        _git(self.root, "config", "user.name", "Test")
        _write(self.root, "design/affected.yaml", "test_roots: [tests]\n")
        _write(self.root, "pkg/__init__.py", "")
        _write(self.root, "pkg/core.py", "VALUE = 1\n")
        _write(
            self.root,
            "tests/test_ok.py",
            "import unittest\n"
            "from pkg.core import VALUE\n\n"
            "class T(unittest.TestCase):\n"
            "    def test_ok(self):\n"
            "        self.assertEqual(VALUE, 1)\n",
        )
        _git(self.root, "add", "-A")
        _git(self.root, "commit", "-qm", "base")
        base = _git(self.root, "rev-parse", "HEAD")
        _git(self.root, "update-ref", "refs/remotes/origin/main", base)
        _write(self.root, "pkg/core.py", "VALUE = 1\n# touched\n")
        _git(self.root, "add", "-A")
        _git(self.root, "commit", "-qm", "change")

    def _run_with_verdict(self, verdict):
        with mock.patch(
            "gameright.prove.affectedrunrun.stage3.standing_verdict",
            return_value=verdict,
        ):
            return affected(self.root, run=True)

    def test_a_standing_full_verdict_stands_the_run_down(self):
        found = self._run_with_verdict(
            ("full", "run 9 settled the full tests verdict green on abc itself", None)
        )
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["state"], "standing")
        self.assertNotIn("run_exit", found.fields)
        self.assertTrue(
            any("stood down on the standing board verdict" in line for line in found.lines),
            found.lines,
        )

    def test_no_verdict_runs_the_selection_and_names_the_read(self):
        found = self._run_with_verdict(("", "no settled green tests verdict names abc", None))
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["state"], "measured")
        self.assertEqual(found.fields["run_exit"], 0)
        self.assertTrue(
            any("the standing-verdict read stood down" in line for line in found.lines),
            found.lines,
        )


if __name__ == "__main__":
    unittest.main()
