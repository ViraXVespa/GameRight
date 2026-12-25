from __future__ import annotations
from watchactkit import *  # noqa: F401,F403
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from gameright.core import definitions, watch, watchact, watchverdict
from watchactkit import PR, REPO, _git, _runs, _write


ARTIFACT_V1 = '{\n  "producer": "v1"\n}\n'


class ShotActFixture(unittest.TestCase):
    """A repo carrying the shot protocol artifact: the
    branch re-emitted it for its protocol change, and
    main's own landing re-emitted it too, so the merge
    conflicts on the artifact and nothing else."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="watchact-shot-"))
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
        _write(seed, watchact.SHOT_ARTIFACT_REL, ARTIFACT_V1)
        _write(seed, "src.txt", "one\n")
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
        _write(seed, watchact.SHOT_ARTIFACT_REL, '{\n  "producer": "feature"\n}\n')

    def _main_edit(self, seed):
        _write(seed, watchact.SHOT_ARTIFACT_REL, '{\n  "producer": "main"\n}\n')

    def _ident(self, repo):
        _git(repo, "config", "user.email", "watch-test@example.com")
        _git(repo, "config", "user.name", "Watch Test")

    def _record(self, repo, pr, text):
        self.records.append(text)
        return True

    def _rederive_ok(self, checkout, landing_with=None):
        return [], [], None

    def _reemit_ok(self, checkout):
        # The seam's contract, faked at its boundary: the
        # merged tree's generator renders fresh bytes over
        # whichever side the conflict resolution left.
        _write(checkout, watchact.SHOT_ARTIFACT_REL, '{\n  "producer": "fresh"\n}\n')
        return True, None

    def act(self, **overrides):
        kwargs = {
            "pr_read": self.pr_read,
            "checkout": self.work,
            "rederive": self._rederive_ok,
            "record": self._record,
            "reemit_shot": self._reemit_ok,
        }
        kwargs.update(overrides)
        return watchact.reconcile_act(self.state, self.entry, **kwargs)


class ShotActTests(ShotActFixture):
    def test_an_artifact_conflict_is_taken_by_neither_side(self):
        events, outcome = self.act()
        self.assertTrue(outcome["acted"], outcome)
        reconciled = [e for e in events if e.get("transition") == "reconciled"]
        self.assertEqual(len(reconciled), 1)
        self.assertTrue(reconciled[0]["shot_reemitted"])
        text = (self.work / watchact.SHOT_ARTIFACT_REL).read_text(encoding="utf-8")
        self.assertIn('"fresh"', text)
        self.assertEqual(len(self.records), 1)
        self.assertIn("shot protocol artifact re-emitted at landing", self.records[0])
        self.assertIn("neither side was taken", self.records[0])
        remote = _git(self.work, "ls-remote", "origin", "feature").split()[0]
        self.assertEqual(remote, outcome["head"])


class ShotDeleteActTests(ShotActFixture):
    def _main_edit(self, seed):
        (seed / watchact.SHOT_ARTIFACT_REL).unlink()

    def test_a_delete_against_modify_flags_a_content_conflict(self):
        events, outcome = self.act()
        self.assertFalse(outcome["acted"])
        self.assertEqual(outcome["flag"], watchverdict.FLAG_CONTENT_CONFLICT)


class DefaultReemitShotTests(unittest.TestCase):
    """The default seam over real and planted trees."""

    def test_no_artifact_is_trivial(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(watchact.default_reemit_shot(tmp), (False, None))

    def _plant_tree(self, tmp: Path, protocolgen: str | None = None):
        """A checkout carrying the artifact and the two
        source trees the seam puts on PYTHONPATH: the
        repo's real sources, or a planted protocolgen."""
        root = Path(__file__).resolve().parents[3]
        for rel in watchact.SHOT_SRC_RELS:
            dest = tmp / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copytree(root / rel, dest)
        if protocolgen is not None:
            target = tmp / watchact.SHOT_SRC_RELS[0] / "gameright" / "godot_shot" / "protocolgen.py"
            target.write_text(protocolgen, encoding="utf-8")
        _write(tmp, watchact.SHOT_ARTIFACT_REL, ARTIFACT_V1)
        return tmp / watchact.SHOT_ARTIFACT_REL

    def test_the_real_generator_reemits_and_settles(self):
        with tempfile.TemporaryDirectory() as tmp:
            artifact = self._plant_tree(Path(tmp))
            reemitted, refusal = watchact.default_reemit_shot(tmp)
            self.assertEqual((reemitted, refusal), (True, None))
            fresh = artifact.read_bytes()
            self.assertNotEqual(fresh, ARTIFACT_V1.encode("utf-8"))
            self.assertIn(b'"producer"', fresh)
            # A second run over the settled tree changes
            # nothing and still reports the re-emission.
            reemitted, refusal = watchact.default_reemit_shot(tmp)
            self.assertEqual((reemitted, refusal), (True, None))
            self.assertEqual(artifact.read_bytes(), fresh)

    def test_a_failing_generator_is_a_refusal(self):
        with tempfile.TemporaryDirectory() as tmp:
            self._plant_tree(Path(tmp), protocolgen="import sys\nsys.exit(3)\n")
            reemitted, refusal = watchact.default_reemit_shot(tmp)
            self.assertFalse(reemitted)
            self.assertIn("failed to emit", refusal)

    def test_a_non_idempotent_generator_is_a_refusal(self):
        # The counter lives in a file beside the artifact:
        # each emission is a fresh process, so the count
        # must survive across processes for the second
        # emission to differ from the first.
        planted = (
            "import argparse, sys\n"
            "from pathlib import Path\n"
            "def main(argv=None):\n"
            "    p = argparse.ArgumentParser()\n"
            "    p.add_argument('--emit', type=Path, default=None)\n"
            "    p.add_argument('--check', action='store_true')\n"
            "    a = p.parse_args(argv)\n"
            "    if a.emit is not None:\n"
            "        counter = a.emit.parent / 'counter.txt'\n"
            "        n = int(counter.read_text()) if counter.exists() else 0\n"
            "        counter.write_text(str(n + 1))\n"
            "        a.emit.write_text(str(n), encoding='utf-8')\n"
            "    return 0\n"
            "if __name__ == '__main__':\n"
            "    sys.exit(main())\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            self._plant_tree(Path(tmp), protocolgen=planted)
            reemitted, refusal = watchact.default_reemit_shot(tmp)
            self.assertFalse(reemitted)
            self.assertIn("not idempotent", refusal)
