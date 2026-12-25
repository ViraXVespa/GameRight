from __future__ import annotations
from watchactkit import *  # noqa: F401,F403
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from gameright.core import definitions, watch, watchact, watchverdict
from watchactkit import PR, REPO, _git, _runs, _write


MAP_V1 = (
    "# Live code map\n\n"
    "| System | Live files |\n"
    "|--------|------------|\n"
    "| Alpha | the alpha system: `scripts/a.gd` |\n"
    "| Beta | the beta system: `scripts/b.gd` |\n"
)


class CodeMapUnionTests(unittest.TestCase):
    def test_tick_only_differences_union_to_ours(self):
        ours = MAP_V1.replace("`scripts/a.gd`", "`scripts/a.gd`, `scripts/a2.gd`")
        theirs = MAP_V1.replace("`scripts/a.gd`", "`scripts/a.gd`, `scripts/a3.gd`")
        # The ticks are the sync's to re-derive; the union is
        # ours' text standing, prose agreement being the test.
        self.assertEqual(watchact._union_map_text(ours, theirs), ours)

    def test_a_row_only_theirs_carries_is_appended(self):
        theirs = MAP_V1 + "| Gamma | the gamma system: `scripts/g.gd` |\n"
        merged = watchact._union_map_text(MAP_V1, theirs)
        self.assertIn("| Gamma |", merged)
        self.assertLess(merged.index("| Beta |"), merged.index("| Gamma |"))

    def test_differing_row_prose_is_refused(self):
        theirs = MAP_V1.replace("the alpha system", "the renamed alpha system")
        self.assertIsNone(watchact._union_map_text(MAP_V1, theirs))

    def test_differing_prose_outside_the_table_is_refused(self):
        theirs = MAP_V1.replace("# Live code map", "# The live code map")
        self.assertIsNone(watchact._union_map_text(MAP_V1, theirs))

    def test_default_sync_map_without_a_map_is_trivial(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(watchact.default_sync_map(tmp), (0, None))


class CodeMapActFixture(unittest.TestCase):
    """A repo whose main and a green PR branch both edit the
    code map's Alpha row: the merge conflicts on the map and
    nothing else."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="watchact-map-"))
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
        _write(seed, "design/code-map.md", MAP_V1)
        _write(seed, "scripts/a.gd", "extends Node\n")
        _write(seed, "scripts/b.gd", "extends Node\n")
        _git(seed, "add", "-A")
        _git(seed, "commit", "-m", "seed")
        _git(seed, "push", "origin", "main")
        _git(seed, "checkout", "-b", "feature")
        self._feature_edit(seed)
        _git(seed, "add", "-A")
        _git(seed, "commit", "-m", "the feature")
        _git(seed, "push", "origin", "feature")
        self.feature_sha = _git(seed, "rev-parse", "HEAD")
        _git(seed, "checkout", "main")
        self._main_edit(seed)
        _git(seed, "add", "-A")
        _git(seed, "commit", "-m", "main moves")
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
        _write(seed, "scripts/a2.gd", "extends Node\n")
        _write(
            seed, "design/code-map.md",
            MAP_V1.replace("`scripts/a.gd`", "`scripts/a.gd`, `scripts/a2.gd`"),
        )

    def _main_edit(self, seed):
        _write(seed, "scripts/a3.gd", "extends Node\n")
        _write(
            seed, "design/code-map.md",
            MAP_V1.replace("`scripts/a.gd`", "`scripts/a.gd`, `scripts/a3.gd`"),
        )

    def _ident(self, repo):
        _git(repo, "config", "user.email", "watch-test@example.com")
        _git(repo, "config", "user.name", "Watch Test")

    def _record(self, repo, pr, text):
        self.records.append(text)
        return True

    def _rederive_ok(self, checkout, landing_with=None):
        return [], [], None

    def _sync_ok(self, checkout):
        # The seam's contract, faked at its boundary: the
        # reconciled map carries both sides' ticks, and one
        # item stands for a decision.
        _write(
            checkout, "design/code-map.md",
            MAP_V1.replace(
                "`scripts/a.gd`", "`scripts/a.gd`, `scripts/a2.gd`, `scripts/a3.gd`"
            ),
        )
        return 1, None

    def act(self, **overrides):
        kwargs = {
            "pr_read": self.pr_read,
            "checkout": self.work,
            "rederive": self._rederive_ok,
            "record": self._record,
            "sync_map": self._sync_ok,
        }
        kwargs.update(overrides)
        return watchact.reconcile_act(self.state, self.entry, **kwargs)


class CodeMapActTests(CodeMapActFixture):
    def test_a_tick_only_map_conflict_is_reconciled_and_synced(self):
        events, outcome = self.act()
        self.assertTrue(outcome["acted"], outcome)
        reconciled = [e for e in events if e.get("transition") == "reconciled"]
        self.assertEqual(len(reconciled), 1)
        self.assertEqual(reconciled[0]["codemap_standing"], 1)
        text = (self.work / "design" / "code-map.md").read_text(encoding="utf-8")
        self.assertIn("`scripts/a2.gd`", text)
        self.assertIn("`scripts/a3.gd`", text)
        self.assertEqual(len(self.records), 1)
        self.assertIn("code map reconciled at landing", self.records[0])
        self.assertIn("1 item(s) left standing", self.records[0])
        remote = _git(self.work, "ls-remote", "origin", "feature").split()[0]
        self.assertEqual(remote, outcome["head"])


class CodeMapProseActTests(CodeMapActFixture):
    def _main_edit(self, seed):
        _write(
            seed, "design/code-map.md",
            MAP_V1.replace("the alpha system", "the renamed alpha system"),
        )

    def test_differing_row_prose_flags_a_content_conflict(self):
        events, outcome = self.act()
        self.assertFalse(outcome["acted"])
        self.assertEqual(outcome["flag"], watchverdict.FLAG_CONTENT_CONFLICT)
        flags = [e for e in events if e.get("transition") == watchverdict.FLAG_TRANSITION]
        self.assertIn("the code map", flags[0]["issue"])
        # The merge was aborted: the checkout stands clean at
        # the branch head, nothing pushed.
        self.assertEqual(_git(self.work, "rev-parse", "HEAD"), self.feature_sha)
        self.assertEqual(_git(self.work, "status", "--porcelain"), "")


class CodeMapDeleteActTests(CodeMapActFixture):
    def _main_edit(self, seed):
        (seed / "design" / "code-map.md").unlink()

    def test_a_delete_against_modify_flags_a_content_conflict(self):
        events, outcome = self.act()
        self.assertFalse(outcome["acted"])
        self.assertEqual(outcome["flag"], watchverdict.FLAG_CONTENT_CONFLICT)
