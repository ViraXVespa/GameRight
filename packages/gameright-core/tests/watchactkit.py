"""Tests for the reconciliation act (watchact): the
green-unmergeable transition's trigger, performed over
real local git trees — a local bare remote stands in
for the host, the PR record is a captured seam, and
the baseline re-derivation is injected except where a
test judges the label correction, which runs the real
#655 seam (plan_label_corrections) against the tree's
own changelog machinery. The waiting-conflicted
trigger (issue #1576) stands here too: the same hands
serving a head no verdict stands fired for. No live
GitHub anywhere."""
from __future__ import annotations
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from gameright.core import definitions, watch, watchact, watchverdict


REPO = "example/repo"


PR = 7


BASELINE = '[{"path": "docs/a.md", "bytes": %d, "raises": []}]\n'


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


def _entry(slug, prose):
    return f"bump: patch\nship: yes\n\n{prose}\n"


def _runs(sha, conclusion):
    return {
        "check_runs": [
            {"name": "ci", "status": "completed", "conclusion": conclusion, "head_sha": sha},
            {"name": "lint", "status": "completed", "conclusion": "success", "head_sha": sha},
        ]
    }


class ActFixture(unittest.TestCase):
    """A repo whose main moves under a green PR branch:
    the sibling landing takes the entry label the branch
    claimed and banks its own baseline growth."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="watchact-"))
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
        # The PR branch: baseline growth banked, label 0.1.1 claimed.
        _git(seed, "checkout", "-b", "feature")
        _write(seed, "design/docs-baseline.json", BASELINE % 20)
        _write(seed, "changelog/unreleased/0.1.1-feature.md", _entry("feature", "The feature entry."))
        _git(seed, "add", "-A")
        _git(seed, "commit", "-m", "the feature")
        _git(seed, "push", "origin", "feature")
        self.feature_sha = _git(seed, "rev-parse", "HEAD")
        # Main moves: a sibling takes 0.1.1 and banks its own growth.
        _git(seed, "checkout", "main")
        _write(seed, "design/docs-baseline.json", BASELINE % 15)
        _write(seed, "changelog/unreleased/0.1.1-sibling.md", _entry("sibling", "The sibling entry."))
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
        # The watch state: registered, settled green at the branch head.
        self.state = watchverdict.new_state()
        self.entry = watchverdict.register(self.state, REPO, PR, "desk", "feature")
        fired = watchverdict.apply_check_runs(self.state, REPO, PR, _runs(self.feature_sha, "success"))
        self.assertEqual([e["verdict"] for e in fired], ["green"])
        self.records: list[str] = []
        self.rederive_refs: list = []
        self.rederive_pairs: list = []
        self.pr_read = {
            "number": PR,
            "mergeable": False,
            "mergeable_state": "dirty",
            "head": {"ref": "feature", "sha": self.feature_sha},
            "base": {"ref": "main", "sha": self.main_sha},
        }

    def _ident(self, repo):
        _git(repo, "config", "user.email", "watch-test@example.com")
        _git(repo, "config", "user.name", "Watch Test")

    def _record(self, repo, pr, text):
        self.records.append(text)
        return True

    def _rederive_ok(self, checkout, landing_with=None, carry_pair=None):
        self.rederive_refs.append(landing_with)
        self.rederive_pairs.append(carry_pair)
        _write(checkout, "design/docs-baseline.json", BASELINE % 20)
        return ["design/docs-baseline.json"], [], None

    def _remote_head(self, ref):
        return _git(self.work, "ls-remote", "origin", ref).split()[0]

    def act(self, **overrides):
        kwargs = {
            "pr_read": self.pr_read,
            "checkout": self.work,
            "rederive": self._rederive_ok,
            "record": self._record,
        }
        kwargs.update(overrides)
        return watchact.reconcile_act(self.state, self.entry, **kwargs)
