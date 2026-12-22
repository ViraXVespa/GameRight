"""Merge-event regeneration (GR #1591): the trigger's
derivation from the journal, and the act fired on a
managed checkout against fixture remotes — the merge
fires the standing render, the stand-down is a journal
fact, and every failure stands in plain words."""

from __future__ import annotations

import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.core.found import Found  # noqa: E402
from gameright.signal.envelope import make_event  # noqa: E402
from gameright.signal.journal import SqliteJournal  # noqa: E402
from gameright.signal.mergeregen import (  # noqa: E402
    CURRENT, FAILED, RENDERED, MergeFire, PrFact, RegenTarget,
    actuate, fire_key, outcome_event, parse_targets, plan_fires,
    run_regen,
)

R = "ViraXVespa/GameRight"


def merged_event(pr: int, seq_note: str = "") -> object:
    return make_event(
        "pr.merged", occurred_at=1000.0, observed_at=1000.0,
        provenance="observed",
        source_key=f"github:{R}:pr:{pr}:merged@2026-12-20{seq_note}",
        ingress="github-poll", repo=R, refs={"pr": pr},
        summary=f"{R}#{pr} PR merged")


class ParseTargetsTests(unittest.TestCase):
    def test_a_full_record_parses(self):
        targets = parse_targets({R: {
            "branches": ["main"], "checkout": "/tmp/co",
            "remote": "git@example.invalid:x.git",
            "identity_name": "Render", "identity_email": "r@x"}})
        target = targets[R]
        self.assertEqual(target.branches, ("main",))
        self.assertEqual(target.checkout, "/tmp/co")
        self.assertEqual(target.identity_name, "Render")

    def test_defaults_stand(self):
        target = parse_targets({R: {"checkout": "/tmp/co"}})[R]
        self.assertEqual(target.branches, ("main",))
        self.assertEqual(target.remote,
                         f"https://github.com/{R}.git")

    def test_an_empty_record_refuses(self):
        with self.assertRaises(ValueError):
            parse_targets({})

    def test_a_target_without_a_checkout_refuses(self):
        with self.assertRaises(ValueError) as caught:
            parse_targets({R: {"branches": ["main"]}})
        self.assertIn("no checkout", str(caught.exception))

    def test_a_repo_outside_the_board_form_refuses(self):
        with self.assertRaises(ValueError):
            parse_targets({"no-slash": {"checkout": "/tmp/co"}})


class PlanFiresTests(unittest.TestCase):
    def setUp(self):
        self.targets = parse_targets({R: {"checkout": "/tmp/co"}})

    def test_fires_derive_in_order(self):
        events = [(1, merged_event(7)), (2, merged_event(9))]
        fires, outcomes = plan_fires(events, self.targets)
        self.assertEqual([f.pr for f in fires], [7, 9])
        self.assertEqual(outcomes, {})

    def test_an_outcome_in_the_window_discharges_its_fire(self):
        fire = MergeFire(seq=1, repo=R, pr=7, occurred_at=1000.0)
        outcome = outcome_event(fire, _outcome(CURRENT), 1001.0)
        fires, outcomes = plan_fires(
            [(1, merged_event(7)), (2, outcome)], self.targets)
        self.assertEqual(fires, [])
        self.assertEqual(list(outcomes), [fire_key(R, 7)])

    def test_an_unconfigured_repo_fires_nothing(self):
        other = make_event(
            "pr.merged", occurred_at=1.0, observed_at=1.0,
            provenance="observed", source_key="github:X/Y:pr:1:m",
            ingress="github-poll", repo="X/Y", refs={"pr": 1},
            summary="merged")
        fires, _ = plan_fires([(1, other)], self.targets)
        self.assertEqual(fires, [])

    def test_other_event_types_are_not_fires(self):
        opened = make_event(
            "pr.opened", occurred_at=1.0, observed_at=1.0,
            provenance="observed", source_key="github:R:pr:1:o",
            ingress="github-poll", repo=R, refs={"pr": 1},
            summary="opened")
        fires, _ = plan_fires([(1, opened)], self.targets)
        self.assertEqual(fires, [])


def _outcome(kind: str, detail: str = "the reading"):
    from gameright.signal.mergeregen import RegenOutcome

    return RegenOutcome(kind, detail, branch="main",
                        merge_sha="abc123")


class OutcomeEventTests(unittest.TestCase):
    def test_the_event_carries_the_fire(self):
        fire = MergeFire(seq=3, repo=R, pr=7, occurred_at=1000.0)
        event = outcome_event(fire, _outcome(RENDERED), 1002.0)
        self.assertEqual(event.type, RENDERED)
        self.assertEqual(event.source_key, fire_key(R, 7))
        self.assertEqual(event.refs["pr"], 7)
        self.assertEqual(event.provenance, "derived")
        self.assertEqual(event.ingress, "merge-render")


# ------------------------------------------------------------------
# The act, against fixture remotes
# ------------------------------------------------------------------


class FixtureGit:
    """A git runner with a scrubbed environment: no global
    or system identity leaks into the fixture, so the
    identity the act reads is the fixture's own."""

    def __init__(self, home: Path):
        self.env = {**os.environ, "HOME": str(home),
                    "GIT_CONFIG_NOSYSTEM": "1",
                    "GIT_CONFIG_GLOBAL": str(home / "gitconfig")}

    def __call__(self, argv):
        proc = subprocess.run(argv, capture_output=True,
                              text=True, env=self.env)
        return proc.returncode, proc.stdout, proc.stderr

    def run(self, root: Path, *args: str) -> str:
        code, out, err = self(["git", "-C", str(root), *args])
        assert code == 0, f"git {' '.join(args)} failed: {err}"
        return out.strip()


def deriving_render(root: Path) -> Found:
    """The standing act's contract in miniature: derive
    generated.txt from source.txt, stage what changed,
    and report the staged set as generate_all_run does."""
    source = (root / "source.txt").read_text(encoding="utf-8")
    derived = f"generated:{source}"
    target = root / "generated.txt"
    if target.exists() and target.read_text(encoding="utf-8") == derived:
        return Found(lines=["Fresh: the registry surface."],
                     status="PASS",
                     fields={"files": "", "remade": ""})
    target.write_text(derived, encoding="utf-8")
    subprocess.run(["git", "-C", str(root), "add", "--",
                    "generated.txt"], check=True)
    return Found(lines=["Remade: the registry surface."],
                 status="PASS",
                 fields={"files": "generated.txt",
                         "remade": "registry"})


def refusing_render(root: Path) -> Found:
    return Found(lines=["The baselines render did not settle."],
                 status="FAIL", fields={"error": "render-not-idempotent"})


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


# ------------------------------------------------------------------
# The run, over a real journal
# ------------------------------------------------------------------


class RunRegenTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.journal = SqliteJournal(self.tmp / "journal.db")
        self.targets = parse_targets({R: {"checkout": "/tmp/co"}})

    def tearDown(self):
        self.journal.close()
        self._tmp.cleanup()

    def types(self) -> list[str]:
        return [ev.type for _seq, ev in self.journal.read().events]

    def test_a_report_run_fires_nothing(self):
        self.journal.append(merged_event(7))
        run = run_regen(self.journal, self.targets, {},
                        apply=False, now=1001.0)
        self.assertEqual(run.found.fields["due"], 1)
        self.assertEqual(self.types(), ["pr.merged"])
        self.assertEqual(run.next_state, {})

    def test_an_applied_run_journals_the_outcome(self):
        self.journal.append(merged_event(7))

        def reader(repo, number):
            return PrFact(merged=True, base="main",
                          merge_sha="sha-7")

        def fake_act(target, fire, fact, **kwargs):
            from gameright.signal.mergeregen import RegenOutcome

            return RegenOutcome(CURRENT, "already current",
                                branch="main", merge_sha="sha-7")

        run = run_regen(self.journal, self.targets, {},
                        apply=True, now=1001.0,
                        pr_reader=reader, actuate_fn=fake_act)
        self.assertEqual(run.found.status, "PASS")
        self.assertIn(CURRENT, self.types())
        # GR #1728, the receipts rule: the run writes no
        # receipt for itself — the fire's outcome event is
        # the run's whole journal trace.
        self.assertNotIn("trigger.fired", self.types())
        self.assertGreater(run.next_state["last_seq"], 0)

    def test_a_second_run_finds_no_fire_due(self):
        self.journal.append(merged_event(7))
        state = {"last_seq": self.journal.count()}
        run = run_regen(self.journal, self.targets, state,
                        apply=False, now=1002.0)
        self.assertEqual(run.found.fields["due"], 0)

    def test_a_lost_cursor_rederives_the_stand_down(self):
        self.journal.append(merged_event(7))
        fire = MergeFire(seq=1, repo=R, pr=7, occurred_at=1000.0)
        self.journal.append(outcome_event(fire, _outcome(RENDERED),
                                          1001.0))
        run = run_regen(self.journal, self.targets, {},
                        apply=False, now=1002.0)
        self.assertEqual(run.found.fields["due"], 0)
        self.assertEqual(run.found.fields["standing"], 1)

    def test_a_merge_off_the_target_branches_earns_no_event(self):
        self.journal.append(merged_event(7))

        def reader(repo, number):
            return PrFact(merged=True, base="feature",
                          merge_sha="sha-7")

        run = run_regen(self.journal, self.targets, {},
                        apply=True, now=1001.0, pr_reader=reader)
        self.assertEqual(run.found.fields["appended"], 0)
        self.assertNotIn(RENDERED, self.types())
        self.assertTrue(any("feature" in line
                            for line in run.found.lines))

    def test_an_unmerged_record_fails_the_fire_visibly(self):
        self.journal.append(merged_event(7))

        def reader(repo, number):
            return PrFact(merged=False)

        run = run_regen(self.journal, self.targets, {},
                        apply=True, now=1001.0, pr_reader=reader)
        self.assertEqual(run.found.status, "FAIL")
        self.assertIn(FAILED, self.types())

    def test_an_unreadable_record_fails_the_fire_visibly(self):
        self.journal.append(merged_event(7))
        run = run_regen(self.journal, self.targets, {},
                        apply=True, now=1001.0,
                        pr_reader=lambda repo, number: None)
        self.assertEqual(run.found.status, "FAIL")
        self.assertIn(FAILED, self.types())


class CliDispatchTests(unittest.TestCase):
    """The command through the real CLI surface: the argv
    pair dispatches, the report names the standing fire,
    and the refusal names itself."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.journal_path = self.tmp / "journal.db"
        journal = SqliteJournal(self.journal_path)
        journal.append(merged_event(7))
        journal.close()
        self.targets_path = self.tmp / "targets.json"
        self.targets_path.write_text(json.dumps({R: {
            "branches": ["main"], "checkout": "/tmp/co"}}),
            encoding="utf-8")

    def tearDown(self):
        self._tmp.cleanup()

    def dispatch(self, argv):
        from gameright.core import cli

        stream = io.StringIO()
        code = cli.main(argv, stream=stream,
                        log_root=self.tmp / "_logs")
        return code, stream.getvalue()

    def test_the_report_run_dispatches(self):
        code, out = self.dispatch(
            ["signal", "merge-regen", "--journal",
             str(self.journal_path), "--targets",
             str(self.targets_path)])
        self.assertEqual(code, 0, out)
        self.assertIn("standing due", out)
        self.assertIn("RESULT PASS", out)

    def test_no_targets_refuses_in_plain_words(self):
        code, out = self.dispatch(
            ["signal", "merge-regen", "--journal",
             str(self.journal_path)])
        self.assertNotEqual(code, 0, out)
        self.assertIn("no regen targets", out)


if __name__ == "__main__":
    unittest.main()
