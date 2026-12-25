from __future__ import annotations
from watchactkit import *  # noqa: F401,F403
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from gameright.core import definitions, watch, watchact, watchverdict
from watchactkit import BASELINE, PR, REPO, _entry, _git, _write


class WaitingActFixture(unittest.TestCase):
    """Issue #1576: a PR still waiting on its checks —
    no verdict stands fired for its head — standing
    conflicting. Main moved under it the same way the
    green fixture's did; the transition stands fired
    through the reconcile read, its runs unsettled."""

    content_conflict = False

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="watchact-waiting-"))
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.remote = self.tmp / "remote.git"
        subprocess.run(
            ["git", "init", "--bare", "-b", "main", str(self.remote)],
            check=True, capture_output=True,
        )
        seed = self.tmp / "seed"
        subprocess.run(["git", "init", "-b", "main", str(seed)], check=True, capture_output=True)
        self._ident(seed)
        _git(seed, "remote", "add", "origin", str(self.remote))
        _write(seed, "CHANGELOG.md", "# Changelog\n\n## 0.1.0\n\n- the first release.\n")
        _write(seed, "changelog/unreleased/.gitkeep", "")
        _write(seed, "design/docs-baseline.json", BASELINE % 10)
        _write(seed, "docs/a.md", "a\n")
        _write(seed, "src.txt", "one\ntwo\nthree\n")
        _git(seed, "add", "-A")
        _git(seed, "commit", "-m", "seed")
        _git(seed, "push", "origin", "main")
        self.seed_sha = _git(seed, "rev-parse", "HEAD")
        # The PR branch: baseline growth banked, label 0.1.1 claimed.
        _git(seed, "checkout", "-b", "feature")
        _write(seed, "design/docs-baseline.json", BASELINE % 20)
        _write(seed, "changelog/unreleased/0.1.1-feature.md", _entry("feature", "The feature entry."))
        if self.content_conflict:
            _write(seed, "src.txt", "feature\ntwo\nthree\n")
        _git(seed, "add", "-A")
        _git(seed, "commit", "-m", "the feature")
        _git(seed, "push", "origin", "feature")
        self.feature_sha = _git(seed, "rev-parse", "HEAD")
        # Main moves: a sibling takes 0.1.1 and banks its own growth.
        _git(seed, "checkout", "main")
        _write(seed, "design/docs-baseline.json", BASELINE % 15)
        _write(seed, "changelog/unreleased/0.1.1-sibling.md", _entry("sibling", "The sibling entry."))
        if self.content_conflict:
            _write(seed, "src.txt", "sibling\ntwo\nthree\n")
        _git(seed, "add", "-A")
        _git(seed, "commit", "-m", "the sibling landing")
        _git(seed, "push", "origin", "main")
        self.main_sha = _git(seed, "rev-parse", "HEAD")
        # The act's checkout.
        self.work = self.tmp / "work"
        subprocess.run(
            ["git", "clone", str(self.remote), str(self.work)],
            check=True, capture_output=True,
        )
        self._ident(self.work)
        self.pr_read = {
            "number": PR,
            "mergeable": False,
            "mergeable_state": "dirty",
            "head": {"ref": "feature", "sha": self.feature_sha},
            "base": {"ref": "main", "sha": self.main_sha},
        }
        # The watch state: registered; the head's checks
        # stand in progress and the reconcile read carries
        # the conflicting fact — the waiting-conflicted
        # transition stands fired, and no verdict does.
        self.state = watchverdict.new_state()
        self.entry = watchverdict.register(self.state, REPO, PR, "desk", "feature")
        unsettled = {"check_runs": [
            {"name": "ci", "status": "in_progress", "conclusion": None,
             "head_sha": self.feature_sha},
            {"name": "lint", "status": "queued", "conclusion": None,
             "head_sha": self.feature_sha},
        ]}
        fired = watchverdict.apply_check_runs(
            self.state, REPO, PR, unsettled, pr_read=self.pr_read)
        self.assertIn(
            watchverdict.WAITING_CONFLICTED,
            [e.get("transition") for e in fired],
        )
        self.assertFalse(any(e.get("verdict") for e in fired))
        self.records: list[str] = []
        self.regen_calls: list = []
        self.verify_calls: list = []

    def _ident(self, repo):
        _git(repo, "config", "user.email", "watch-test@example.com")
        _git(repo, "config", "user.name", "Watch Test")

    def _record(self, repo, pr, text):
        self.records.append(text)
        return True

    def _rederive_ok(self, checkout, landing_with=None):
        _write(checkout, "design/docs-baseline.json", BASELINE % 20)
        return ["design/docs-baseline.json"], [], None

    def _regenerate_ok(self, checkout):
        self.regen_calls.append(checkout)
        return [], None

    def _verify_ok(self, checkout):
        self.verify_calls.append(checkout)
        return True, [], None

    def _remote_head(self, ref):
        return _git(self.work, "ls-remote", "origin", ref).split()[0]

    def act(self, **overrides):
        kwargs = {
            "pr_read": self.pr_read,
            "checkout": self.work,
            "rederive": self._rederive_ok,
            "regenerate": self._regenerate_ok,
            "verify": self._verify_ok,
            "record": self._record,
        }
        kwargs.update(overrides)
        return watchact.reconcile_act(self.state, self.entry, **kwargs)


class WaitingActTests(WaitingActFixture):
    def test_the_waiting_act_reconciles_in_place(self):
        events, outcome = self.act()
        self.assertTrue(outcome["acted"], outcome)
        new_head = outcome["head"]
        self.assertNotEqual(new_head, self.feature_sha)
        self.assertEqual(self._remote_head("feature"), new_head)
        # The generated form's course: regeneration over
        # the merged tree, the verify read before the push.
        self.assertEqual(len(self.regen_calls), 1)
        self.assertEqual(len(self.verify_calls), 1)
        transitions = [e.get("transition") for e in events]
        self.assertIn("reconciled", transitions)
        self.assertNotIn(watchverdict.FLAG_TRANSITION, transitions)
        reconciled = next(e for e in events if e.get("transition") == "reconciled")
        self.assertEqual(reconciled["trigger"], "waiting-conflicted")
        # The record names the transition and the landing.
        self.assertEqual(len(self.records), 1)
        text = self.records[0]
        self.assertIn("on the waiting-conflicted transition", text)
        self.assertIn("stood waiting on its checks", text)
        self.assertIn(self.seed_sha, text)
        self.assertIn(self.main_sha, text)
        self.assertIn("read clean by the verify read", text)
        self.assertIn(new_head, watchverdict.reconciled_shas(self.state, REPO, PR))

    def test_a_pr_no_longer_conflicting_is_a_no_op(self):
        read = dict(self.pr_read)
        read["mergeable"] = True
        read["mergeable_state"] = "clean"
        events, outcome = self.act(pr_read=read)
        self.assertFalse(outcome["acted"])
        self.assertEqual(outcome["reason"], "not-conflicting")
        self.assertEqual(self._remote_head("feature"), self.feature_sha)
        self.assertEqual(self.records, [])

    def test_an_unreadable_mergeable_fact_stands_down(self):
        read = dict(self.pr_read)
        read["mergeable"] = None
        read["mergeable_state"] = "unknown"
        events, outcome = self.act(pr_read=read)
        self.assertFalse(outcome["acted"])
        self.assertEqual(outcome["reason"], "mergeable-unknown")
        self.assertEqual(self._remote_head("feature"), self.feature_sha)
        self.assertEqual(
            watchverdict.reconcile_failure_count(self.state, REPO, PR), 0)

    def test_without_the_transition_the_act_stands_down(self):
        state = watchverdict.new_state()
        entry = watchverdict.register(state, REPO, PR, "desk", "feature")
        events, outcome = watchact.reconcile_act(
            state, entry,
            pr_read=self.pr_read, checkout=self.work,
            rederive=self._rederive_ok, regenerate=self._regenerate_ok,
            verify=self._verify_ok, record=self._record,
        )
        self.assertFalse(outcome["acted"])
        self.assertEqual(outcome["reason"], "not-triggered")
        self.assertEqual(self._remote_head("feature"), self.feature_sha)


class WaitingActContentConflictTests(WaitingActFixture):
    content_conflict = True

    def test_a_content_conflict_flags_to_the_holder(self):
        events, outcome = self.act()
        self.assertFalse(outcome["acted"], outcome)
        self.assertEqual(outcome["reason"], "flagged")
        self.assertEqual(outcome["flag"], watchverdict.FLAG_CONTENT_CONFLICT)
        flags = [e for e in events if e.get("transition") == watchverdict.FLAG_TRANSITION]
        self.assertEqual(len(flags), 1)
        self.assertIn("src.txt", flags[0]["issue"])
        self.assertEqual(self._remote_head("feature"), self.feature_sha)
        self.assertEqual(self.records, [])


if __name__ == "__main__":
    unittest.main()
