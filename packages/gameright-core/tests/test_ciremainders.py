"""``gameright setup ci`` tests: the remainder records (issue #1734).

The deviation register's second half: ``[[remainder]]``
entries in ``design/ci-deviations.toml`` naming the
hand-owned workflows that stand outside the generated
set — their file, their class in the tree's own words,
and their reason — so a hand-owned workflow that
interacts with the generated form stands named in the
register and not only in its own header. The pins here:
the read's discipline (a missing key, a duplicate, a
path the declaration cannot carry and an unknown key are
problems in plain words, and no remainders stand on a
file that carries problems); the deviations read
accepting the remainder half of its own file; the drift
read's judgement (a remainder whose file stands is named
in effect on the read's face; one whose file has gone is
a named stale finding and the read fails); and the
register's own absence declaring nothing.
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.core.cideviations import (
    Remainder,
    judge_remainders,
    read_deviations,
    read_remainders,
)
from gameright.core.cisetup import build_ci
from test_cisetup import FULL_TREE_FILES, make_tree

REGISTER = "design/ci-deviations.toml"

ONE_REMAINDER = """\
[[remainder]]
file = ".github/workflows/nightly.yml"
kind = "nightly form"
reason = "the checks workflow's jobs in scheduled full form"
"""


def tree_with(files: dict[str, str]):
    return make_tree({**FULL_TREE_FILES, **files})


class RemainderReadTests(unittest.TestCase):
    def test_no_register_declares_no_remainders(self):
        with make_tree(FULL_TREE_FILES) as root:
            remainders, problems = read_remainders(Path(root))
        self.assertEqual(remainders, [])
        self.assertEqual(problems, [])

    def test_a_remainder_reads(self):
        with tree_with({REGISTER: ONE_REMAINDER}) as root:
            remainders, problems = read_remainders(Path(root))
        self.assertEqual(problems, [])
        self.assertEqual(
            remainders,
            [
                Remainder(
                    file=".github/workflows/nightly.yml",
                    kind="nightly form",
                    reason="the checks workflow's jobs in scheduled full form",
                )
            ],
        )

    def test_the_deviations_read_accepts_the_remainder_half(self):
        with tree_with({REGISTER: ONE_REMAINDER}) as root:
            deviations, problems = read_deviations(Path(root))
        self.assertEqual(problems, [])
        self.assertEqual(deviations, [])

    def test_a_missing_key_is_a_problem_and_no_remainder_stands(self):
        text = ONE_REMAINDER.replace('kind = "nightly form"\n', "")
        with tree_with({REGISTER: text}) as root:
            remainders, problems = read_remainders(Path(root))
        self.assertEqual(remainders, [])
        self.assertTrue(any("records no kind" in p for p in problems), problems)

    def test_a_duplicate_file_is_a_problem(self):
        with tree_with({REGISTER: ONE_REMAINDER + "\n" + ONE_REMAINDER}) as root:
            remainders, problems = read_remainders(Path(root))
        self.assertEqual(remainders, [])
        self.assertTrue(any("a second time" in p for p in problems), problems)

    def test_a_path_the_declaration_cannot_carry_is_a_problem(self):
        text = ONE_REMAINDER.replace(
            '".github/workflows/nightly.yml"', '"design/nightly.yml"'
        )
        with tree_with({REGISTER: text}) as root:
            remainders, problems = read_remainders(Path(root))
        self.assertEqual(remainders, [])
        self.assertTrue(any("names no workflow file" in p for p in problems), problems)

    def test_an_unknown_key_is_a_problem(self):
        text = ONE_REMAINDER + 'owner = "the desk"\n'
        with tree_with({REGISTER: text}) as root:
            remainders, problems = read_remainders(Path(root))
        self.assertEqual(remainders, [])
        self.assertTrue(any("'owner'" in p for p in problems), problems)


class RemainderJudgeTests(unittest.TestCase):
    def test_a_standing_file_is_named_in_effect(self):
        files = {
            REGISTER: ONE_REMAINDER,
            ".github/workflows/nightly.yml": "name: nightly\n",
        }
        with tree_with(files) as root:
            remainders, problems = read_remainders(Path(root))
            lines, in_effect, error = judge_remainders(Path(root), remainders)
        self.assertEqual(problems, [])
        self.assertIsNone(error)
        self.assertEqual(len(in_effect), 1)
        self.assertTrue(
            any("declared remainder: .github/workflows/nightly.yml" in line for line in lines),
            lines,
        )

    def test_a_gone_file_is_a_named_stale_finding(self):
        with tree_with({REGISTER: ONE_REMAINDER}) as root:
            remainders, _ = read_remainders(Path(root))
            lines, in_effect, error = judge_remainders(Path(root), remainders)
        self.assertEqual(error, "remainder-stale")
        self.assertEqual(in_effect, [])
        self.assertTrue(any("cannot stand" in line for line in lines), lines)


class RemainderCheckTests(unittest.TestCase):
    """The drift read over a generated tree, once per
    shape: each tree is generated once in setUpClass and
    the read judged against it, so the class pays two
    generations, not one per test."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.standing_tmp = tree_with(
            {
                REGISTER: ONE_REMAINDER,
                ".github/workflows/nightly.yml": "name: nightly\n",
            }
        )
        cls.addClassCleanup(cls.standing_tmp.cleanup)
        standing_root = Path(cls.standing_tmp.name)
        written = build_ci(standing_root)
        assert written.status == "PASS", written.lines
        cls.standing = build_ci(standing_root, check=True)

        cls.stale_tmp = tree_with({REGISTER: ONE_REMAINDER})
        cls.addClassCleanup(cls.stale_tmp.cleanup)
        stale_root = Path(cls.stale_tmp.name)
        written = build_ci(stale_root)
        assert written.status == "PASS", written.lines
        cls.stale = build_ci(stale_root, check=True)

    def test_the_drift_read_names_a_standing_remainder(self):
        found = self.standing
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertIn(
            ".github/workflows/nightly.yml:nightly form",
            found.fields.get("remainders", ""),
        )

    def test_the_drift_read_fails_a_stale_remainder(self):
        found = self.stale
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertEqual(found.fields.get("error"), "remainder-stale")


if __name__ == "__main__":
    unittest.main()
