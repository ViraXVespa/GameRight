from __future__ import annotations
from watchactkit import *  # noqa: F401,F403
import json
import shutil
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock
from gameright.core import definitions, watch, watchact, watchverdict
from watchactkit import _write


class DefaultRederiveTests(unittest.TestCase):
    """The baseline seam's re-point at #661's landing
    derivation: the default re-derivation runs each
    baseline's owning check's save with --landing-with
    naming the incoming side, and a refusing save comes
    back as the refusal text. The derivation itself is
    #661's, judged in its own suites; here the seam's
    composition is what stands under test."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="watchact-rederive-"))
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        _write(self.tmp, "design/docs-baseline.json", "[]\n")
        _write(self.tmp, "design/file-cap-baseline.json", "[]\n")
        self.commands: list[list[str]] = []

    def _run(self, stdout="RESULT PASS\n", rc=0):
        def fake_run(command, **kwargs):
            self.commands.append(list(command))
            return SimpleNamespace(returncode=rc, stdout=stdout, stderr="")

        with mock.patch.object(watchact.subprocess, "run", fake_run):
            return watchact.default_rederive(self.tmp, "origin/main")

    def test_the_saves_carry_the_landing_ref(self):
        derived, skipped, refusal = self._run()
        self.assertIsNone(refusal)
        self.assertEqual(
            derived,
            ["design/docs-baseline.json", "design/file-cap-baseline.json"],
        )
        self.assertEqual(skipped, [])
        self.assertEqual(len(self.commands), 2)
        for command in self.commands:
            self.assertIn("--save-baseline", command)
            landing = command.index("--landing-with")
            self.assertEqual(command[landing + 1], "origin/main")

    def test_without_a_ref_the_saves_run_plain(self):
        def fake_run(command, **kwargs):
            self.commands.append(list(command))
            return SimpleNamespace(returncode=0, stdout="RESULT PASS\n", stderr="")

        with mock.patch.object(watchact.subprocess, "run", fake_run):
            watchact.default_rederive(self.tmp)
        for command in self.commands:
            self.assertNotIn("--landing-with", command)

    def test_the_saves_carry_the_raise_pair_under_a_carry_pair(self):
        # GR #2967: the reconcile act's re-derivation carries
        # the act's raise pair (GR #2932's form), so
        # beyond-claim growth is recorded as raises under it
        # instead of refusing the landing.
        def fake_run(command, **kwargs):
            self.commands.append(list(command))
            return SimpleNamespace(returncode=0, stdout="RESULT PASS\n", stderr="")

        with mock.patch.object(watchact.subprocess, "run", fake_run):
            derived, skipped, refusal = watchact.default_rederive(
                self.tmp, "origin/main",
                (watchact.REDERIVE_CARRY_REASON, "#3219"),
            )
        self.assertIsNone(refusal)
        self.assertEqual(len(self.commands), 2)
        for command in self.commands:
            allow = command.index("--allow-raise")
            self.assertEqual(
                command[allow + 1], watchact.REDERIVE_CARRY_REASON)
            issue = command.index("--raise-issue")
            self.assertEqual(command[issue + 1], "#3219")

    def test_a_refusing_save_comes_back_as_the_refusal(self):
        # The refusal carries the save's reason, not its
        # verdict line (issue #1874): the RESULT line is
        # the verdict, and a flag wearing it names nothing.
        _derived, _skipped, refusal = self._run(
            stdout="docs-size grew beyond every recorded claim\nRESULT FAIL\n"
        )
        self.assertIsNotNone(refusal)
        self.assertIn("docs-size", refusal)
        self.assertIn("grew beyond every recorded claim", refusal)
        self.assertNotIn("RESULT FAIL", refusal)

    def test_a_refusal_escaping_to_stderr_comes_back_with_its_words(self):
        # Issue #1874's specimen: a save whose refusal
        # escapes as an exception writes nothing to stdout;
        # the seam reads the refusal whole — stderr's last
        # line is the exception's own words — so the flag
        # carries the reason instead of "no output".
        def fake_run(command, **kwargs):
            self.commands.append(list(command))
            return SimpleNamespace(
                returncode=1,
                stdout="",
                stderr=(
                    "Traceback (most recent call last):\n"
                    "ValueError: design/docs-baseline.json: the "
                    "records for path CHANGELOG.md cannot be "
                    "resolved by recording\n"
                ),
            )

        with mock.patch.object(watchact.subprocess, "run", fake_run):
            _derived, _skipped, refusal = watchact.default_rederive(
                self.tmp, "origin/main"
            )
        self.assertIsNotNone(refusal)
        self.assertIn("cannot be resolved by recording", refusal)
        self.assertNotIn("no output", refusal)


class DefaultRegenerateTests(unittest.TestCase):
    def test_a_tree_without_the_source_comes_back_as_the_refusal(self):
        # The default seam runs the tree's own generator; a tree
        # that does not carry it refuses in plain words, and the
        # refusal is the seam's return, never an exception.
        with tempfile.TemporaryDirectory() as tmp:
            files, refusal = watchact.default_regenerate(Path(tmp))
        self.assertEqual(files, [])
        self.assertIn(
            "the registry regeneration at landing refused", refusal
        )


class BaselineUnionTests(unittest.TestCase):
    def test_the_union_keeps_every_entry_and_its_records(self):
        ours = json.dumps([{"path": "a", "bytes": 20, "raises": [{"from": 10, "to": 20, "reason": "r1", "issue": "#1"}]}])
        theirs = json.dumps([
            {"path": "a", "bytes": 15, "raises": [{"from": 10, "to": 15, "reason": "r2", "issue": "#2"}]},
            {"path": "b", "bytes": 5, "raises": []},
        ])
        merged = json.loads(watchact._union_baseline(ours, theirs))
        by_path = {row["path"]: row for row in merged}
        self.assertEqual(by_path["a"]["bytes"], 20)
        self.assertEqual(len(by_path["a"]["raises"]), 2)
        self.assertEqual(by_path["b"]["bytes"], 5)

    def test_a_non_baseline_shape_is_refused(self):
        self.assertIsNone(watchact._union_baseline('{"x": 1}', "[]"))
        self.assertIsNone(watchact._union_baseline("not json", "[]"))


class AppendUnionTests(unittest.TestCase):
    """GR #2966: the append union of two versions
    grown from one base — insertions compose, a
    rewrite or a removal in dispute refuses."""

    BASE = "| Style | `a.py` — prompt composition |\n"

    def test_appends_at_different_positions_compose(self):
        ours = "| Style | `a.py`, `b.py` — prompt composition |\n"
        theirs = "| Style | `a.py` — prompt composition, and the panels |\n"
        merged = watchact._union_append_text(self.BASE, ours, theirs)
        self.assertEqual(
            merged,
            "| Style | `a.py`, `b.py` — prompt composition,"
            " and the panels |\n")

    def test_appends_at_the_one_position_compose_ours_first(self):
        ours = "| Style | `a.py`, `b.py` — prompt composition |\n"
        theirs = "| Style | `a.py`, `c.py` — prompt composition |\n"
        merged = watchact._union_append_text(self.BASE, ours, theirs)
        self.assertEqual(
            merged,
            "| Style | `a.py`, `b.py`, `c.py`"
            " — prompt composition |\n")

    def test_the_same_append_stands_once(self):
        grown = "| Style | `a.py`, `b.py` — prompt composition |\n"
        self.assertEqual(
            watchact._union_append_text(self.BASE, grown, grown),
            grown)

    def test_a_row_one_side_appended_whole_stands(self):
        ours = self.BASE + "| Core | `core.py` — the core |\n"
        merged = watchact._union_append_text(
            self.BASE, ours, self.BASE)
        self.assertEqual(merged, ours)

    def test_a_row_both_sides_appended_stands_once(self):
        grown = self.BASE + "| Core | `core.py` — the core |\n"
        self.assertEqual(
            watchact._union_append_text(self.BASE, grown, grown),
            grown)

    def test_a_rewrite_on_either_side_is_refused(self):
        rewritten = "| Style | `a.py` — prompt authoring |\n"
        appended = "| Style | `a.py`, `b.py` — prompt composition |\n"
        self.assertIsNone(watchact._union_append_text(
            self.BASE, rewritten, appended))
        self.assertIsNone(watchact._union_append_text(
            self.BASE, appended, rewritten))

    def test_a_removal_against_an_append_is_refused(self):
        appended = "| Style | `a.py`, `b.py` — prompt composition |\n"
        self.assertIsNone(watchact._union_append_text(
            self.BASE, "", appended))

    def test_one_side_unchanged_takes_the_other(self):
        grown = "| Style | `a.py`, `b.py` — prompt composition |\n"
        self.assertEqual(
            watchact._union_append_text(self.BASE, grown, self.BASE),
            grown)
        self.assertEqual(
            watchact._union_append_text(self.BASE, self.BASE, grown),
            grown)
