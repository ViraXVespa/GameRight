from __future__ import annotations
from watchactkit import *  # noqa: F401,F403
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from gameright.core import definitions, watch, watchact, watchverdict
from watchactkit import BASELINE, PR, REPO, _git, _write


class GeneratedActFixture(unittest.TestCase):
    """A repo whose main lands a source change under a
    PR branch standing red on the generated check alone:
    the branch's catalog stands stale against the merged
    sources. In the plain form the merge composes (the
    two sides edited different lines of the catalog);
    in the conflict form both sides rewrote the same
    line, and the merge conflicts on the surface."""

    conflict = False

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="watchact-gen-"))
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
        _write(seed, "generated/catalog.md", _catalog("one", "a"))
        _write(seed, "src.txt", "one\n")
        _write(seed, "docs/a.md", "a\n")
        _git(seed, "add", "-A")
        _git(seed, "commit", "-m", "seed")
        _git(seed, "push", "origin", "main")
        self.seed_sha = _git(seed, "rev-parse", "HEAD")
        # The PR branch: its own docs work, its catalog
        # regenerated for that work.
        _git(seed, "checkout", "-b", "feature")
        _write(seed, "docs/a.md", "a\nb\n")
        if self.conflict:
            _write(seed, "generated/catalog.md", _catalog("one branch", "a b"))
        else:
            _write(seed, "generated/catalog.md", _catalog("one", "a b"))
        _git(seed, "add", "-A")
        _git(seed, "commit", "-m", "the feature")
        _git(seed, "push", "origin", "feature")
        self.feature_sha = _git(seed, "rev-parse", "HEAD")
        # Main moves: the landing changes the source and
        # regenerates its own catalog.
        _git(seed, "checkout", "main")
        _write(seed, "src.txt", "one\ntwo\n")
        _write(seed, "generated/catalog.md", _catalog("one two", "a"))
        _git(seed, "add", "-A")
        _git(seed, "commit", "-m", "the landing")
        _git(seed, "push", "origin", "main")
        self.main_sha = _git(seed, "rev-parse", "HEAD")
        # The act's checkout.
        self.work = self.tmp / "work"
        subprocess.run(
            ["git", "clone", str(self.remote), str(self.work)],
            check=True, capture_output=True,
        )
        self._ident(self.work)
        # The watch state: registered; the generated-only
        # red settled at the branch head, and the base
        # fact — read from the compare — shows the base
        # moved under it, so the transition stands fired.
        self.state = watchverdict.new_state()
        self.entry = watchverdict.register(self.state, REPO, PR, "desk", "feature")
        fired = watchverdict.apply_check_runs(
            self.state, REPO, PR, _generated_runs(self.feature_sha),
            base_fact={
                "head_sha": self.feature_sha,
                "base_head": self.main_sha,
                "merge_base": self.seed_sha,
            },
        )
        self.assertIn(
            watchverdict.GENERATED_STALE,
            [e.get("transition") for e in fired],
        )
        self.records: list[str] = []
        self.regen_calls: list = []
        self.verify_calls: list = []
        if self.conflict:
            self.pr_read = {
                "number": PR,
                "mergeable": False,
                "mergeable_state": "dirty",
                "head": {"ref": "feature", "sha": self.feature_sha},
                "base": {"ref": "main", "sha": self.main_sha},
            }
        else:
            self.pr_read = {
                "number": PR,
                "mergeable": True,
                "mergeable_state": "behind",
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

    def _regenerate_ok(self, checkout):
        self.regen_calls.append(checkout)
        _write(checkout, "generated/catalog.md",
               "catalog\nsrc: one two\nmiddle\ndocs: a b\nend\ncomposed\n")
        # The tree's generator materializes every registry
        # surface; the act stages them by name.
        _write(checkout, "generated/mcp_tools.json", "{}\n")
        _write(checkout, "generated/jobs.md", "jobs\n")
        return sorted(watchact.REGISTRY_SURFACES), None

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


def _catalog(src, docs):
    return f"catalog\nsrc: {src}\nmiddle\ndocs: {docs}\nend\n"


def _generated_runs(sha):
    return {
        "check_runs": [
            {"name": "generated", "status": "completed", "conclusion": "failure", "head_sha": sha},
            {"name": "ci", "status": "completed", "conclusion": "success", "head_sha": sha},
        ]
    }
