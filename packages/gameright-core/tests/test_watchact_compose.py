from __future__ import annotations
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from gameright.core import watchverdict
from gameright.core.watchact import compose, composeact, composeperform


REPO = "ViraXVespa/DepthDriver"
PR = 3100


def _git(cwd, *args):
    proc = subprocess.run(
        ["git", "-C", str(cwd), *args],
        capture_output=True, text=True)
    if proc.returncode != 0:
        raise AssertionError(
            f"git {' '.join(args)} failed: {proc.stderr}")
    return proc.stdout.strip()


def _write(root, rel, text):
    target = Path(root) / rel
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")


def _facts(**over):
    facts = {
        "repo": REPO,
        "state": "open",
        "draft": False,
        "armed": True,
        "tip_sha": "tipsha",
        "composition_tip": None,
        "contains_tip": False,
        "surfaces_stand": True,
    }
    facts.update(over)
    return facts


class JudgeTests(unittest.TestCase):
    def test_an_armed_uncomposed_head_is_owed(self):
        outcome = compose.judge_composition(_facts())
        self.assertTrue(outcome["compose"])
        self.assertEqual(outcome["reason"], "composition-owed")

    def test_another_repo_stands_down(self):
        outcome = compose.judge_composition(
            _facts(repo="ViraXVespa/GameRight"))
        self.assertFalse(outcome["compose"])
        self.assertEqual(outcome["reason"], "out-of-scope")

    def test_a_closed_pr_stands_down(self):
        outcome = compose.judge_composition(_facts(state="closed"))
        self.assertEqual(outcome["reason"], "not-open")

    def test_a_draft_waits(self):
        outcome = compose.judge_composition(_facts(draft=True))
        self.assertEqual(outcome["reason"], "draft")

    def test_an_unarmed_pr_stands_down(self):
        outcome = compose.judge_composition(_facts(armed=False))
        self.assertEqual(outcome["reason"], "unarmed")

    def test_a_head_composed_against_the_tip_stands_down(self):
        outcome = compose.judge_composition(
            _facts(composition_tip="tipsha"))
        self.assertEqual(outcome["reason"], "already-composed")

    def test_a_tip_containing_head_with_no_surface_stands_down(self):
        outcome = compose.judge_composition(_facts(
            contains_tip=True, surfaces_stand=False))
        self.assertEqual(outcome["reason"], "already-composed")

    def test_a_tip_containing_head_with_a_surface_is_owed(self):
        outcome = compose.judge_composition(_facts(
            contains_tip=True, surfaces_stand=True))
        self.assertTrue(outcome["compose"])


class ActFixture(unittest.TestCase):
    """A DepthDriver-shaped repo over a local bare
    remote: a branch carrying a versionless changelog
    entry, main moving beneath it, the act's checkout
    standing on the branch. The five functions are a
    fake seam writing a derived file — or refusing."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="compose-"))
        self.addCleanup(shutil.rmtree, self.tmp,
                        ignore_errors=True)
        self.remote = self.tmp / "remote.git"
        subprocess.run(
            ["git", "init", "--bare", "-b", "main",
             str(self.remote)], check=True, capture_output=True)
        seed = self.tmp / "seed"
        subprocess.run(["git", "init", "-b", "main", str(seed)],
                       check=True, capture_output=True)
        self._ident(seed)
        _git(seed, "remote", "add", "origin", str(self.remote))
        _write(seed, "src.txt", "one\n")
        _git(seed, "add", "-A")
        _git(seed, "commit", "-m", "seed")
        _git(seed, "push", "origin", "main")
        _git(seed, "checkout", "-b", "feature")
        _write(seed, "changelog/unreleased/next-work.md",
               "the work\n")
        _git(seed, "add", "-A")
        _git(seed, "commit", "-m", "the work")
        _git(seed, "push", "origin", "feature")
        self.feature_sha = _git(seed, "rev-parse", "HEAD")
        self.seed = seed
        self.tip = self._move_main("the first landing")
        # The act's checkout, standing on the branch.
        self.work = self.tmp / "work"
        subprocess.run(
            ["git", "clone", str(self.remote), str(self.work)],
            check=True, capture_output=True)
        self._ident(self.work)
        _git(self.work, "checkout", "feature")
        self.state = watchverdict.new_state()
        self.entry = watchverdict.register(
            self.state, REPO, PR, "watch-compose")
        self.records: list[str] = []
        self.faces: list[str] = []

    def _ident(self, repo):
        _git(repo, "config", "user.email",
             "watch-test@example.com")
        _git(repo, "config", "user.name", "Watch Test")

    def _move_main(self, message):
        _git(self.seed, "checkout", "main")
        _write(self.seed, "main.txt",
               (_read(self.seed, "main.txt") or "") + message + "\n")
        _git(self.seed, "add", "-A")
        _git(self.seed, "commit", "-m", message)
        _git(self.seed, "push", "origin", "main")
        sha = _git(self.seed, "rev-parse", "HEAD")
        _git(self.seed, "checkout", "feature")
        return sha

    def _board(self, **over):
        facts = {
            "number": PR, "state": "open", "draft": False,
            "armed": True, "head_ref": "feature",
            "head_sha": self._remote_head("feature"),
            "base_ref": "main", "tip_sha": self.tip,
        }
        facts.update(over)
        return lambda repo, pr: dict(facts)

    def _remote_head(self, ref):
        return _git(self.work, "ls-remote", "origin",
                    ref).split()[0]

    def _record(self, repo, pr, text):
        self.records.append(text)
        return True

    def _face(self, repo, pr):
        return list(self.faces) + list(self.records)

    def _steps_ok(self, checkout, *, tip, merge_base,
                  merged_ref):
        _write(checkout, "derived.txt", "composed\n")
        return True, "", ""

    def _steps_refuse(self, checkout, *, tip, merge_base,
                      merged_ref):
        return False, "baselines chaining", \
            "the claim cannot chain"

    def _perform(self, steps):
        def perform(checkout, facts, ground):
            return composeperform.perform_composition(
                checkout, facts, ground, steps=steps)
        return perform

    def act(self, *, board=None, steps=None):
        # The consumer's preparation fetches; the
        # fixture's act does the same, so the tip's
        # objects stand in the checkout.
        _git(self.work, "fetch", "origin")
        return composeact.run_compose(
            self.state, self.entry, checkout=self.work,
            board=board or self._board(),
            face=self._face, record=self._record,
            perform=self._perform(steps or self._steps_ok))


def _read(root, rel):
    target = Path(root) / rel
    return target.read_text(encoding="utf-8") \
        if target.exists() else None


class ActTests(ActFixture):
    def test_an_armed_head_is_composed_and_stated(self):
        events, outcome = self.act()
        self.assertTrue(outcome["acted"])
        new_head = self._remote_head("feature")
        self.assertNotEqual(new_head, self.feature_sha)
        # The composition stands on the pushed head:
        # its commit carries the act's form and ground.
        subject = _git(self.work, "log", "--first-parent",
                       "--format=%s", "origin/feature").splitlines()
        self.assertIn(compose.COMPOSITION_SUBJECT, subject)
        body = _git(self.work, "show", "-s", "--format=%B",
                    "origin/feature")
        self.assertIn(f"Composed-Against: {self.tip}", body)
        self.assertIn(
            f"Pre-Composition-Head: {self.feature_sha}", body)
        # The merged tip and the functions' output
        # stand in the composed tree.
        tree = _git(self.work, "ls-tree", "--name-only",
                    "origin/feature")
        self.assertIn("derived.txt", tree)
        self.assertIn("main.txt", tree)
        self.assertEqual(len(self.records), 1)
        self.assertIn(compose.STATEMENT_HEAD, self.records[0])
        self.assertEqual(events[0]["transition"],
                         "standing-composition")

    def test_a_composed_head_stands_down_at_the_same_tip(self):
        self.act()
        head = self._remote_head("feature")
        events, outcome = self.act(board=self._board())
        self.assertFalse(outcome["acted"])
        self.assertEqual(outcome["reason"], "already-composed")
        self.assertEqual(self._remote_head("feature"), head)
        self.assertEqual(len(self.records), 1)

    def test_a_refusal_is_stated_once_and_pushes_nothing(self):
        events, outcome = self.act(steps=self._steps_refuse)
        self.assertFalse(outcome["acted"])
        self.assertEqual(outcome["reason"], "function-refused")
        self.assertEqual(self._remote_head("feature"),
                         self.feature_sha)
        self.assertEqual(len(self.records), 1)
        self.assertIn("the act refuses", self.records[0])
        events, outcome = self.act(steps=self._steps_refuse)
        self.assertEqual(outcome["reason"], "already-stated")
        self.assertEqual(len(self.records), 1)
        self.assertEqual(self._remote_head("feature"),
                         self.feature_sha)

    def test_an_unarmed_pr_stands_down_in_silence(self):
        events, outcome = self.act(board=self._board(armed=False))
        self.assertFalse(outcome["acted"])
        self.assertEqual(outcome["reason"], "unarmed")
        self.assertEqual(self.records, [])
        self.assertEqual(self._remote_head("feature"),
                         self.feature_sha)

    def test_a_tip_move_recomposes_from_the_pre_head(self):
        self.act()
        first_head = self._remote_head("feature")
        self.tip = self._move_main("the second landing")
        events, outcome = self.act()
        self.assertTrue(outcome["acted"])
        new_head = self._remote_head("feature")
        self.assertNotEqual(new_head, first_head)
        body = _git(self.work, "show", "-s", "--format=%B",
                    "origin/feature")
        # Composed from the pre-composition head —
        # never from the machinery's own first
        # composition.
        self.assertIn(
            f"Pre-Composition-Head: {self.feature_sha}", body)
        self.assertIn(f"Composed-Against: {self.tip}", body)

    def test_work_over_a_composition_is_restood(self):
        self.act()
        # The branch's own work lands over the
        # composition.
        _git(self.work, "pull", "origin", "feature")
        _write(self.work, "work2.txt", "more work\n")
        _git(self.work, "add", "-A")
        _git(self.work, "commit", "-m", "more work")
        _git(self.work, "push", "origin", "feature")
        self.tip = self._move_main("the third landing")
        events, outcome = self.act()
        self.assertTrue(outcome["acted"])
        tree = _git(self.work, "ls-tree", "--name-only",
                    "origin/feature")
        self.assertIn("work2.txt", tree)
        self.assertIn("derived.txt", tree)


if __name__ == "__main__":
    unittest.main()
