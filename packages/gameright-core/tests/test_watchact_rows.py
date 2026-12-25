from __future__ import annotations
from watchactkit import *  # noqa: F401,F403
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from gameright.core import definitions, watch, watchact, watchverdict
from watchactkit import PR, REPO, _git, _runs, _write


ROWS_REL = "state/benchmarks/results/packs.jsonl"


BASE_ROWS = '{"run": "base-1"}\n{"run": "base-2"}\n'


class RowsUnionTests(unittest.TestCase):
    """Issue #739: the append-only union the reconcile act
    takes a benchmark rows conflict by — mechanical while
    both sides only appended, refused the moment a side
    rewrote a standing row."""

    def test_two_appends_union_in_order(self):
        union = watchact._union_rows_text(
            BASE_ROWS,
            BASE_ROWS + '{"run": "feature-1"}\n',
            BASE_ROWS + '{"run": "main-1"}\n',
        )
        self.assertEqual(
            union,
            BASE_ROWS + '{"run": "feature-1"}\n{"run": "main-1"}\n',
        )

    def test_a_row_both_sides_recorded_stands_once(self):
        union = watchact._union_rows_text(
            BASE_ROWS,
            BASE_ROWS + '{"run": "shared"}\n{"run": "feature-1"}\n',
            BASE_ROWS + '{"run": "shared"}\n{"run": "main-1"}\n',
        )
        self.assertEqual(
            union,
            BASE_ROWS
            + '{"run": "shared"}\n{"run": "feature-1"}\n{"run": "main-1"}\n',
        )

    def test_an_add_add_conflict_unions_over_an_empty_base(self):
        union = watchact._union_rows_text(
            None, '{"run": "feature-1"}\n', '{"run": "main-1"}\n'
        )
        self.assertEqual(union, '{"run": "feature-1"}\n{"run": "main-1"}\n')

    def test_a_rewritten_standing_row_is_refused(self):
        rewritten = '{"run": "base-1-rewritten"}\n{"run": "base-2"}\n'
        self.assertIsNone(
            watchact._union_rows_text(
                BASE_ROWS, rewritten + '{"run": "feature-1"}\n',
                BASE_ROWS + '{"run": "main-1"}\n',
            )
        )
        self.assertIsNone(
            watchact._union_rows_text(
                BASE_ROWS, BASE_ROWS + '{"run": "feature-1"}\n',
                rewritten + '{"run": "main-1"}\n',
            )
        )

    def test_a_deleted_standing_row_is_refused(self):
        self.assertIsNone(
            watchact._union_rows_text(
                BASE_ROWS, '{"run": "base-1"}\n',
                BASE_ROWS + '{"run": "main-1"}\n',
            )
        )


class BenchmarkActFixture(unittest.TestCase):
    """A repo whose two landings each append a row to the
    same rows file: the file conflicts on the merge, and
    the conflict carries no decision."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="watchact-benchmarks-"))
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
        _write(seed, ROWS_REL, BASE_ROWS)
        _write(seed, "src.txt", "one\n")
        _git(seed, "add", "-A")
        _git(seed, "commit", "-m", "seed")
        _git(seed, "push", "origin", "main")
        _git(seed, "checkout", "-b", "feature")
        self._feature_edit(seed)
        _git(seed, "add", "-A")
        _git(seed, "commit", "-m", "the feature batch")
        _git(seed, "push", "origin", "feature")
        self.feature_sha = _git(seed, "rev-parse", "HEAD")
        _git(seed, "checkout", "main")
        self._main_edit(seed)
        _git(seed, "add", "-A")
        _git(seed, "commit", "-m", "the sibling batch")
        _git(seed, "push", "origin", "main")
        self.main_sha = _git(seed, "rev-parse", "HEAD")
        self.work = self.tmp / "work"
        subprocess.run(
            ["git", "clone", str(self.remote), str(self.work)],
            check=True, capture_output=True,
        )
        self._ident(self.work)
        self.state = watchverdict.new_state()
        self.entry = watchverdict.register(self.state, REPO, PR, "desk", "feature")
        fired = watchverdict.apply_check_runs(self.state, REPO, PR, _runs(self.feature_sha, "success"))
        self.assertEqual([e["verdict"] for e in fired], ["green"])
        self.records: list[str] = []
        self.pr_read = {
            "number": PR,
            "mergeable": False,
            "mergeable_state": "dirty",
            "head": {"ref": "feature", "sha": self.feature_sha},
            "base": {"ref": "main", "sha": self.main_sha},
        }

    def _feature_edit(self, seed):
        _write(seed, ROWS_REL, BASE_ROWS + '{"run": "feature-1"}\n')

    def _main_edit(self, seed):
        _write(seed, ROWS_REL, BASE_ROWS + '{"run": "main-1"}\n')

    def _ident(self, repo):
        _git(repo, "config", "user.email", "watch-test@example.com")
        _git(repo, "config", "user.name", "Watch Test")

    def _record(self, repo, pr, text):
        self.records.append(text)
        return True

    def _rederive_ok(self, checkout, landing_with=None):
        return [], [], None

    def act(self, **overrides):
        kwargs = {
            "pr_read": self.pr_read,
            "checkout": self.work,
            "rederive": self._rederive_ok,
            "record": self._record,
        }
        kwargs.update(overrides)
        return watchact.reconcile_act(self.state, self.entry, **kwargs)


class BenchmarkActTests(BenchmarkActFixture):
    def test_rows_union_lands_without_adjudication(self):
        events, outcome = self.act()
        self.assertTrue(outcome["acted"], outcome)
        # The rows landed unioned: base, then the branch's
        # append, then the sibling's — no row adjudicated.
        self.assertEqual(
            (self.work / ROWS_REL).read_text(encoding="utf-8"),
            BASE_ROWS + '{"run": "feature-1"}\n{"run": "main-1"}\n',
        )
        reconciled = [e for e in events if e.get("transition") == "reconciled"]
        self.assertEqual(len(reconciled), 1)
        self.assertEqual(reconciled[0]["rows_unioned"], [ROWS_REL])
        self.assertEqual(len(self.records), 1)
        self.assertIn("benchmark rows unioned at landing", self.records[0])
        remote = _git(self.work, "ls-remote", "origin", "feature").split()[0]
        self.assertEqual(remote, outcome["head"])


class BenchmarkRewriteActTests(BenchmarkActFixture):
    """A side that rewrote a standing row did not append:
    the union refuses, and the conflict flags as content."""

    def _feature_edit(self, seed):
        _write(
            seed, ROWS_REL,
            '{"run": "base-1-rewritten"}\n{"run": "base-2"}\n'
            '{"run": "feature-1"}\n',
        )

    def test_a_rewritten_row_flags_a_content_conflict(self):
        events, outcome = self.act()
        self.assertFalse(outcome["acted"])
        self.assertEqual(outcome["flag"], watchverdict.FLAG_CONTENT_CONFLICT)
        flags = [e for e in events if e.get("transition") == watchverdict.FLAG_TRANSITION]
        self.assertEqual(len(flags), 1)
        self.assertIn("append-only union cannot take", flags[0]["issue"])
        self.assertEqual(self.records, [])
        remote = _git(self.work, "ls-remote", "origin", "feature").split()[0]
        self.assertEqual(remote, self.feature_sha)
