from __future__ import annotations
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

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
        self.disarms: list[tuple] = []
        self.disarm_answer = (True, "")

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

    def _disarm(self, repo, pr):
        self.disarms.append((repo, pr))
        return self.disarm_answer

    def _face(self, repo, pr):
        return list(self.faces) + list(self.records)

    def _steps_ok(self, checkout, *, tip, merge_base,
                  merged_ref, carry_pair=None):
        _write(checkout, "derived.txt", "composed\n")
        return True, "", ""

    def _steps_refuse(self, checkout, *, tip, merge_base,
                      merged_ref, carry_pair=None):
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
            disarm=self._disarm,
            perform=self._perform(steps or self._steps_ok))

    # -- the baseline divergence (GR #2540) --

    def _main_commit(self, rel, text, message):
        """One commit on the seed's main, pushed; the
        tip moves to it and is returned."""
        _git(self.seed, "checkout", "main")
        _write(self.seed, rel, text)
        _git(self.seed, "add", "-A")
        _git(self.seed, "commit", "-m", message)
        _git(self.seed, "push", "origin", "main")
        sha = _git(self.seed, "rev-parse", "HEAD")
        _git(self.seed, "checkout", "feature")
        self.tip = sha
        return sha

    def _branch_commit(self, rel, text, message):
        """One commit on the branch, made in the
        act's own checkout and pushed, as a seat's
        push stands."""
        _write(self.work, rel, text)
        _git(self.work, "add", "-A")
        _git(self.work, "commit", "-m", message)
        _git(self.work, "push", "origin", "feature")
        return _git(self.work, "rev-parse", "HEAD")

    def _stand_rows_base(self, text):
        """The code map's rows base stands on main
        and on the branch (merged in clean), so the
        two sides' later appends diverge from it."""
        self._main_commit(
            "design/code-map-rows.md", text,
            "the rows' base")
        _git(self.work, "fetch", "origin")
        _git(self.work, "merge", "--no-edit", "origin/main")
        _git(self.work, "push", "origin", "feature")

    def _stand_baseline_base(self, entries):
        """The baseline's base version stands on
        main and on the branch (merged in clean), so
        the two sides' later edits diverge from it."""
        text = _baseline_text(entries)
        self._main_commit(
            "design/docs-baseline.json", text,
            "the baseline's base")
        _git(self.work, "fetch", "origin")
        _git(self.work, "merge", "--no-edit", "origin/main")
        _git(self.work, "push", "origin", "feature")


def _baseline_text(entries):
    return json.dumps(entries, indent=1) + "\n"


_BASELINE_BASE = [
    {"path": "a.txt", "bytes": 100,
     "raises": [{"from": 90, "to": 100, "reason": "r1",
                 "issue": "#1"}]},
    {"path": "base.txt", "bytes": 50, "raises": []},
]

_BASELINE_BRANCH = [
    {"path": "a.txt", "bytes": 120,
     "raises": [{"from": 90, "to": 100, "reason": "r1",
                 "issue": "#1"},
                {"from": 100, "to": 120, "reason": "r2",
                 "issue": "#2"}]},
    {"path": "base.txt", "bytes": 50, "raises": []},
    {"path": "branch.txt", "bytes": 70,
     "raises": [{"from": None, "to": 70, "reason": "r3",
                 "issue": "#3"}]},
]

_BASELINE_MAIN = [
    {"path": "a.txt", "bytes": 110,
     "raises": [{"from": 90, "to": 100, "reason": "r1",
                 "issue": "#1"},
                {"from": 100, "to": 110, "reason": "r4",
                 "issue": "#4"}]},
    {"path": "base.txt", "bytes": 50, "raises": []},
    {"path": "main.txt", "bytes": 60, "raises": []},
]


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

    def test_a_refusal_disarms_and_states_the_hold(self):
        # GR #2884: the refusal holds the landing —
        # the disarm is taken in the refusal's act,
        # and the statement states the hold.
        events, outcome = self.act(steps=self._steps_refuse)
        self.assertFalse(outcome["acted"])
        self.assertEqual(outcome["reason"], "function-refused")
        self.assertEqual(self.disarms, [(REPO, PR)])
        self.assertTrue(outcome["disarmed"])
        self.assertIn("the act has disarmed",
                      self.records[0])
        self.assertIn("the landing stands held",
                      self.records[0])

    def test_a_refusal_whose_disarm_refuses_states_advisory(self):
        # The disarm itself refused: the refusal
        # stands in the open as advisory against the
        # platform's hand, never dressed as a gate.
        self.disarm_answer = (False, "the mutation refused")
        events, outcome = self.act(steps=self._steps_refuse)
        self.assertFalse(outcome["acted"])
        self.assertFalse(outcome["disarmed"])
        self.assertIn("stands advisory", self.records[0])
        self.assertIn("the mutation refused",
                      self.records[0])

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

    def test_the_steps_carry_the_pair_composed_from_the_pr(self):
        # GR #2932: the performance composes the
        # chaining step's raise pair from the board
        # facts — the act's standing reason, the issue
        # the landing PR itself — and hands it to the
        # steps seam.
        seen = {}

        def capturing(checkout, *, tip, merge_base,
                      merged_ref, carry_pair=None):
            seen["carry_pair"] = carry_pair
            _write(checkout, "derived.txt", "composed\n")
            return True, "", ""

        events, outcome = self.act(steps=capturing)
        self.assertTrue(outcome["acted"])
        self.assertEqual(
            seen["carry_pair"],
            (composeperform.CHAINING_CARRY_REASON,
             f"#{PR}"))


class MergeReplayTests(ActFixture):
    """GR #2966's first leg: work standing over a
    composition that carries a merge commit — the
    branch's hand merging the tip in, the cure the
    act's own refusals prescribe — re-stands whole,
    the hand's resolution carried through the
    composition's own merge."""

    def _hand_merge_up(self, resolved_rel, resolved_text):
        """Merge the tip in over the standing
        composition, resolving the conflict the
        merge raises in the hand's own words, and
        push — PR #3219's 2310cf851's form."""
        _git(self.work, "fetch", "origin")
        proc = subprocess.run(
            ["git", "-C", str(self.work), "merge",
             "--no-edit", "origin/main"],
            capture_output=True, text=True)
        self.assertNotEqual(proc.returncode, 0)
        _write(self.work, resolved_rel, resolved_text)
        _git(self.work, "add", "-A")
        _git(self.work, "commit", "--no-edit")
        _git(self.work, "push", "origin", "feature")
        return _git(self.work, "rev-parse", "HEAD")

    def test_a_hand_merge_up_over_a_composition_is_restood(self):
        self.act()
        _git(self.work, "pull", "origin", "feature")
        # The branch's own work over the composition,
        # on the line main is about to move.
        _write(self.work, "src.txt", "the branch's words\n")
        _git(self.work, "add", "-A")
        _git(self.work, "commit", "-m", "the branch's words")
        _git(self.work, "push", "origin", "feature")
        # Main moves the same line; the hand merges
        # the tip in and resolves it.
        self._main_commit(
            "src.txt", "main's words\n", "the landing's words")
        merged_up = self._hand_merge_up(
            "src.txt", "the hand's resolution\n")
        # The tip moves again beneath the merged-up
        # head; the act composes the whole sequence.
        self.tip = self._move_main("the third landing")
        events, outcome = self.act()
        self.assertTrue(outcome["acted"])
        self.assertNotEqual(
            self._remote_head("feature"), merged_up)
        resolved = _git(
            self.work, "show", "origin/feature:src.txt")
        self.assertEqual(resolved, "the hand's resolution")
        tree = _git(self.work, "ls-tree", "--name-only",
                    "origin/feature")
        self.assertIn("derived.txt", tree)
        body = _git(self.work, "show", "-s",
                    "--format=%B", "origin/feature")
        self.assertIn(f"Composed-Against: {self.tip}", body)

    def test_a_merge_up_that_brought_nothing_replays(self):
        self.act()
        _git(self.work, "pull", "origin", "feature")
        # The branch writes what main is about to
        # land, byte for byte: the hand's merge-up
        # then brings nothing its first parent
        # lacked, and its replay must still stand.
        _write(self.work, "shared.txt", "the same words\n")
        _git(self.work, "add", "-A")
        _git(self.work, "commit", "-m", "the anticipation")
        _git(self.work, "push", "origin", "feature")
        self._main_commit(
            "shared.txt", "the same words\n",
            "the landing's same words")
        _git(self.work, "fetch", "origin")
        _git(self.work, "merge", "--no-edit", "origin/main")
        _git(self.work, "push", "origin", "feature")
        self.tip = self._move_main("the third landing")
        events, outcome = self.act()
        self.assertTrue(outcome["acted"])
        standing = _git(
            self.work, "show", "origin/feature:shared.txt")
        self.assertEqual(standing, "the same words")


_ROWS_BASE = (
    "# Code map — the authored rows\n"
    "\n"
    "| System | Row |\n"
    "|---|---|\n"
    "| Style | `style/__init__.py` + `compose.py`"
    " — prompt composition for one run |\n"
    "| Core | `core/__init__.py` — the core |\n"
)

_ROWS_BRANCH = (
    "# Code map — the authored rows\n"
    "\n"
    "| System | Row |\n"
    "|---|---|\n"
    "| Style | `style/__init__.py` + `compose.py`,"
    " `effects.py` — prompt composition for one run,"
    " and the effects rendering hand |\n"
    "| Core | `core/__init__.py` — the core |\n"
)

_ROWS_MAIN = (
    "# Code map — the authored rows\n"
    "\n"
    "| System | Row |\n"
    "|---|---|\n"
    "| Style | `style/__init__.py` + `compose.py`,"
    " `panels.py` — prompt composition for one run,"
    " and the storyboard panels |\n"
    "| Core | `core/__init__.py` — the core |\n"
)


class CodeMapFoldTests(ActFixture):
    """GR #2966's second leg: the merge step's fold
    takes the code map's surfaces — two landings
    appending to the one row compose; a dispute over
    the row's standing text refuses as content."""

    def test_two_landings_appending_to_one_row_compose(self):
        self._stand_rows_base(_ROWS_BASE)
        self._branch_commit(
            "design/code-map-rows.md", _ROWS_BRANCH,
            "the branch's append")
        self._main_commit(
            "design/code-map-rows.md", _ROWS_MAIN,
            "the landing's append")
        events, outcome = self.act()
        self.assertTrue(outcome["acted"])
        folded = _git(
            self.work, "show",
            "origin/feature:design/code-map-rows.md")
        style = [line for line in folded.splitlines()
                 if line.startswith("| Style")][0]
        # Both sides' appends stand, the branch's
        # first, the base text intact between them.
        self.assertIn("`effects.py`", style)
        self.assertIn("`panels.py`", style)
        self.assertLess(style.index("`effects.py`"),
                        style.index("`panels.py`"))
        self.assertIn("prompt composition for one run",
                      style)
        self.assertIn("the effects rendering hand", style)
        self.assertIn("the storyboard panels", style)
        self.assertIn(
            "| Core | `core/__init__.py` — the core |",
            folded)

    def test_a_same_row_rewrite_refuses(self):
        self._stand_rows_base(_ROWS_BASE)
        self._branch_commit(
            "design/code-map-rows.md",
            _ROWS_BASE.replace(
                "prompt composition for one run",
                "prompt authoring, rewritten whole"),
            "the branch's rewrite")
        head = self._remote_head("feature")
        self._main_commit(
            "design/code-map-rows.md", _ROWS_MAIN,
            "the landing's append")
        events, outcome = self.act()
        self.assertFalse(outcome["acted"])
        self.assertEqual(outcome["reason"], "merge-conflict")
        self.assertIn("append fold cannot take",
                      outcome["ground"])
        self.assertEqual(self._remote_head("feature"), head)

    def test_a_row_deleted_against_an_append_refuses(self):
        self._stand_rows_base(_ROWS_BASE)
        self._branch_commit(
            "design/code-map-rows.md",
            _ROWS_BASE.replace(
                "| Style | `style/__init__.py` +"
                " `compose.py` — prompt composition"
                " for one run |\n", ""),
            "the branch's removal")
        head = self._remote_head("feature")
        self._main_commit(
            "design/code-map-rows.md", _ROWS_MAIN,
            "the landing's append")
        events, outcome = self.act()
        self.assertFalse(outcome["acted"])
        self.assertEqual(outcome["reason"], "merge-conflict")
        self.assertEqual(self._remote_head("feature"), head)


class ChainingArgvTests(unittest.TestCase):
    """The chaining step's invocation (GR #2932): with
    the act's pair it records beyond-claim growth as
    raises; without one it stands exactly as before."""

    def _chaining(self, steps):
        return dict(steps)[composeperform.STEP_CHAINING]

    def test_the_pair_rides_the_chaining_invocation(self):
        steps = composeperform._steps(
            "tipsha", "base", "mergedref",
            (composeperform.CHAINING_CARRY_REASON, "#3100"))
        argv = self._chaining(steps)
        self.assertEqual(
            argv[1:5],
            ["prove", "baselines", "--save", "--landing-with"])
        self.assertEqual(argv[5], "mergedref")
        self.assertEqual(
            argv[6:],
            ["--allow-raise",
             composeperform.CHAINING_CARRY_REASON,
             "--raise-issue", "#3100"])

    def test_no_pair_no_raise_words(self):
        steps = composeperform._steps("tipsha", "base", "mergedref")
        argv = self._chaining(steps)
        self.assertNotIn("--allow-raise", argv)
        self.assertNotIn("--raise-issue", argv)


class FoldTests(ActFixture):
    """The merge step's fold (GR #2540): a conflict
    confined to the generated baseline surfaces
    composes as a fold over the merged claims; the
    work's own files refuse as they always have."""

    def test_a_baseline_confined_conflict_composes_as_a_fold(self):
        self._stand_baseline_base(_BASELINE_BASE)
        self._branch_commit(
            "design/docs-baseline.json",
            _baseline_text(_BASELINE_BRANCH),
            "the branch's claims")
        self._main_commit(
            "design/docs-baseline.json",
            _baseline_text(_BASELINE_MAIN),
            "the landing's claims")
        events, outcome = self.act()
        self.assertTrue(outcome["acted"])
        folded = json.loads(_git(
            self.work, "show",
            "origin/feature:design/docs-baseline.json"))
        by_path = {row["path"]: row for row in folded}
        # Every entry either side carries stands.
        self.assertEqual(
            sorted(by_path),
            ["a.txt", "base.txt", "branch.txt", "main.txt"])
        # The crossing entry stands at the larger
        # banked size with both sides' raise records —
        # no side taken whole.
        self.assertEqual(by_path["a.txt"]["bytes"], 120)
        self.assertEqual(
            [r["issue"] for r in by_path["a.txt"]["raises"]],
            ["#1", "#2", "#4"])
        self.assertEqual(by_path["branch.txt"]["bytes"], 70)
        self.assertEqual(by_path["main.txt"]["bytes"], 60)
        self.assertEqual(by_path["base.txt"]["bytes"], 50)
        self.assertEqual(events[0]["transition"],
                         "standing-composition")

    def test_a_work_file_conflict_refuses_as_today(self):
        head = self._branch_commit(
            "src.txt", "the branch's words\n", "the work")
        self._main_commit(
            "src.txt", "main's other words\n", "the landing")
        events, outcome = self.act()
        self.assertFalse(outcome["acted"])
        self.assertEqual(outcome["reason"], "merge-conflict")
        self.assertIn("src.txt", outcome["ground"])
        self.assertEqual(self._remote_head("feature"), head)
        self.assertEqual(len(self.records), 1)
        self.assertIn("the act refuses", self.records[0])

    def test_a_mixed_conflict_refuses(self):
        self._stand_baseline_base(_BASELINE_BASE)
        self._branch_commit(
            "design/docs-baseline.json",
            _baseline_text(_BASELINE_BRANCH),
            "the branch's claims")
        _write(self.work, "src.txt", "the branch's words\n")
        _git(self.work, "add", "-A")
        _git(self.work, "commit", "-m", "the work")
        _git(self.work, "push", "origin", "feature")
        head = self._remote_head("feature")
        self._main_commit(
            "design/docs-baseline.json",
            _baseline_text(_BASELINE_MAIN),
            "the landing's claims")
        self._main_commit(
            "src.txt", "main's other words\n", "the landing")
        events, outcome = self.act()
        self.assertFalse(outcome["acted"])
        self.assertEqual(outcome["reason"], "merge-conflict")
        self.assertEqual(self._remote_head("feature"), head)
        # Nothing folded stands on the branch: its
        # baseline is the branch's own side, whole.
        standing = json.loads(_git(
            self.work, "show",
            "origin/feature:design/docs-baseline.json"))
        self.assertEqual(
            {row["path"] for row in standing},
            {"a.txt", "base.txt", "branch.txt"})

    def test_a_baseline_shape_the_fold_cannot_take_refuses(self):
        self._stand_baseline_base(_BASELINE_BASE)
        self._branch_commit(
            "design/docs-baseline.json",
            json.dumps({"not": "the baseline shape"}) + "\n",
            "the branch's rewrite")
        self._main_commit(
            "design/docs-baseline.json",
            _baseline_text(_BASELINE_MAIN),
            "the landing's claims")
        head = self._remote_head("feature")
        events, outcome = self.act()
        self.assertFalse(outcome["acted"])
        self.assertEqual(outcome["reason"], "merge-conflict")
        self.assertIn("cannot recompute", outcome["ground"])
        self.assertEqual(self._remote_head("feature"), head)

    def test_an_absent_tip_is_fetched_in_the_ground_preparation(self):
        # Main moves after the act's checkout stands;
        # no fetch is run for the fixture — the act's
        # own ground preparation stands the tip.
        tip = self._move_main("the landing beneath")
        self.tip = tip
        events, outcome = composeact.run_compose(
            self.state, self.entry, checkout=self.work,
            board=self._board(), face=self._face,
            record=self._record,
            perform=self._perform(self._steps_ok))
        self.assertTrue(outcome["acted"])

    def test_a_tip_that_cannot_be_stood_refuses_in_its_own_words(self):
        events, outcome = composeact.run_compose(
            self.state, self.entry, checkout=self.work,
            board=self._board(tip_sha="e" * 40),
            face=self._face, record=self._record,
            disarm=self._disarm,
            perform=self._perform(self._steps_ok))
        self.assertFalse(outcome["acted"])
        self.assertEqual(outcome["reason"], "tip-unfetchable")
        self.assertEqual(self._remote_head("feature"),
                         self.feature_sha)
        self.assertEqual(len(self.records), 1)
        self.assertIn("the act refuses", self.records[0])
        self.assertNotIn("work's own files",
                         outcome["ground"])


class DefaultBoardTipTests(unittest.TestCase):
    """GR #2782's specimen: the PR object's base sha
    lags the base branch's live ref — the judgment's
    tip is the live ref's, never the PR object's."""

    def _gh(self, pr_base_sha, branch_sha):
        def fake(path, **kwargs):
            if "/pulls/" in path:
                return {
                    "state": "open", "draft": False,
                    "auto_merge": {"enabled_by": {}},
                    "head": {"ref": "feature", "sha": "c" * 40},
                    "base": {"ref": "main", "sha": pr_base_sha},
                }
            if "/branches/" in path:
                return {"commit": {"sha": branch_sha}}
            raise AssertionError(f"unexpected read: {path}")
        return fake

    def test_the_tip_is_the_live_ref_not_the_pr_object_base(self):
        stale, live = "a" * 40, "b" * 40
        with mock.patch.object(
                composeperform, "_gh_json",
                self._gh(stale, live)):
            board = composeperform.default_board(REPO, PR)
        self.assertEqual(board["tip_sha"], live)
        self.assertEqual(board["base_ref"], "main")
        self.assertEqual(board["head_sha"], "c" * 40)
        self.assertTrue(board["armed"])

    def test_a_failed_live_ref_read_fails_the_board_read(self):
        def fake(path, **kwargs):
            if "/pulls/" in path:
                return {
                    "state": "open", "draft": False,
                    "auto_merge": None,
                    "head": {"ref": "feature", "sha": "c" * 40},
                    "base": {"ref": "main", "sha": "a" * 40},
                }
            raise RuntimeError("gh api refused")
        with mock.patch.object(
                composeperform, "_gh_json", fake):
            with self.assertRaises(RuntimeError):
                composeperform.default_board(REPO, PR)


if __name__ == "__main__":
    unittest.main()
