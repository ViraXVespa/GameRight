from __future__ import annotations
from mergeregenkit import *  # noqa: F401,F403
import tempfile
import unittest
from pathlib import Path
from gameright.signal.mergeregen import (  # noqa: E402
    CURRENT, FAILED, RENDERED, MergeFire, PrFact, RegenTarget,
    actuate, fire_key, outcome_event, parse_targets, plan_fires,
    run_regen,
)
from mergeregenkit import FixtureGit, R, deriving_render, refusing_render


class ActuateTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.git = FixtureGit(self.tmp)
        self.remote = self.tmp / "remote.git"
        code, _o, err = self.git(
            ["git", "init", "--bare", "-b", "main", str(self.remote)])
        assert code == 0, err
        seed = self.tmp / "seed"
        code, _o, err = self.git(
            ["git", "clone", str(self.remote), str(seed)])
        assert code == 0, err
        self.git.run(seed, "config", "user.name", "Seed")
        self.git.run(seed, "config", "user.email", "seed@x")
        (seed / "source.txt").write_text("v1", encoding="utf-8")
        (seed / "generated.txt").write_text("generated:v1",
                                            encoding="utf-8")
        self.git.run(seed, "add", "--", "source.txt", "generated.txt")
        self.git.run(seed, "commit", "-m", "the source tree")
        self.git.run(seed, "push", "origin", "main")
        self.seed = seed
        self.checkout = self.tmp / "managed"

    def tearDown(self):
        self._tmp.cleanup()

    def advance_source(self, text: str) -> str:
        """A merge landing on the remote's main: the source
        moves, the generated copy stands stale, and the
        head's sha is the merge commit the freeze fixed.
        The seed first syncs to the remote's head — a real
        merge bases on current main, render commits and
        all."""
        self.git.run(self.seed, "fetch", "origin")
        self.git.run(self.seed, "reset", "--hard", "origin/main")
        (self.seed / "source.txt").write_text(text, encoding="utf-8")
        self.git.run(self.seed, "add", "--", "source.txt")
        self.git.run(self.seed, "commit", "-m", f"source {text}")
        self.git.run(self.seed, "push", "origin", "main")
        return self.git.run(self.seed, "rev-parse", "HEAD")

    def target(self, **overrides) -> RegenTarget:
        spec = {"repo": R, "branches": ("main",),
                "checkout": str(self.checkout),
                "remote": str(self.remote),
                "identity_name": "Merge Render",
                "identity_email": "render@x"}
        spec.update(overrides)
        return RegenTarget(**spec)

    def fire(self, sha: str) -> tuple[MergeFire, PrFact]:
        return (MergeFire(seq=1, repo=R, pr=7, occurred_at=1000.0),
                PrFact(merged=True, base="main", merge_sha=sha))

    def remote_file(self, name: str) -> str:
        return self.git.run(self.remote, "show", f"main:{name}")

    def remote_head(self) -> str:
        return self.git.run(self.remote, "rev-parse", "main")

    def test_a_merge_fires_the_render_and_commits(self):
        sha = self.advance_source("v2")
        fire, fact = self.fire(sha)
        outcome = actuate(self.target(), fire, fact,
                          render=deriving_render, git=self.git)
        self.assertEqual(outcome.kind, RENDERED)
        self.assertEqual(self.remote_file("generated.txt"),
                         "generated:v2")
        subject = self.git.run(self.remote, "log", "-1",
                               "--format=%s", "main")
        self.assertIn(f"{R}#7", subject)
        self.assertEqual(outcome.merge_sha, sha)

    def test_a_current_tree_stands_down(self):
        sha = self.advance_source("v2")
        fire, fact = self.fire(sha)
        first = actuate(self.target(), fire, fact,
                        render=deriving_render, git=self.git)
        self.assertEqual(first.kind, RENDERED)
        head = self.remote_head()
        second = actuate(self.target(), fire, fact,
                         render=deriving_render, git=self.git)
        self.assertEqual(second.kind, CURRENT)
        self.assertEqual(self.remote_head(), head)

    def test_a_refused_render_fails_the_fire(self):
        sha = self.advance_source("v2")
        fire, fact = self.fire(sha)
        head = self.remote_head()
        outcome = actuate(self.target(), fire, fact,
                          render=refusing_render, git=self.git)
        self.assertEqual(outcome.kind, FAILED)
        self.assertIn("render refused", outcome.detail)
        self.assertEqual(self.remote_head(), head)

    def test_a_dirty_checkout_is_named_never_clobbered(self):
        sha = self.advance_source("v2")
        fire, fact = self.fire(sha)
        actuate(self.target(), fire, fact,
                render=deriving_render, git=self.git)
        (self.checkout / "source.txt").write_text(
            "a hand's work", encoding="utf-8")
        outcome = actuate(self.target(), fire, fact,
                          render=deriving_render, git=self.git)
        self.assertEqual(outcome.kind, FAILED)
        self.assertIn("source.txt", outcome.detail)
        self.assertEqual(
            (self.checkout / "source.txt").read_text(encoding="utf-8"),
            "a hand's work")

    def test_no_declared_identity_refuses(self):
        sha = self.advance_source("v2")
        fire, fact = self.fire(sha)
        target = self.target(identity_name="", identity_email="")
        outcome = actuate(target, fire, fact,
                          render=deriving_render, git=self.git)
        self.assertEqual(outcome.kind, FAILED)
        self.assertIn("render identity", outcome.detail)

    def test_a_refused_push_fails_with_the_commit_standing(self):
        sha = self.advance_source("v2")
        fire, fact = self.fire(sha)
        actuate(self.target(), fire, fact,
                render=deriving_render, git=self.git)
        sha2 = self.advance_source("v3")
        fire2, fact2 = self.fire(sha2)
        seed, git = self.seed, self.git

        class RacingGit:
            """The branch advances under the act: a competing
            landing reaches the remote between the act's
            fetch and its push, so git itself refuses the
            push as non-fast-forward — the refusal's real
            shape (this environment never runs repo hooks,
            and its shells run as root, so neither a hook
            nor a permission bit can stage it)."""

            def __init__(self):
                self.raced = False

            def __call__(self, argv):
                if "push" in argv and not self.raced:
                    self.raced = True
                    (seed / "source.txt").write_text(
                        "v4", encoding="utf-8")
                    git.run(seed, "fetch", "origin")
                    git.run(seed, "reset", "--hard", "origin/main")
                    (seed / "source.txt").write_text(
                        "v4", encoding="utf-8")
                    git.run(seed, "add", "--", "source.txt")
                    git.run(seed, "commit", "-m", "source v4")
                    git.run(seed, "push", "origin", "main")
                return git(argv)

        racing = RacingGit()
        outcome = actuate(self.target(), fire2, fact2,
                          render=deriving_render, git=racing)
        self.assertEqual(outcome.kind, FAILED)
        self.assertIn("push", outcome.detail)
        self.assertNotEqual(self.remote_head(), outcome.render_sha)
        local = self.git.run(self.checkout, "rev-parse", "HEAD")
        self.assertEqual(local, outcome.render_sha)
