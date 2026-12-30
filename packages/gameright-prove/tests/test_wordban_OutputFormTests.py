"""Prove word-ban served-body form tests (issue #2725):
the verdict form as the default serve, the whole census
behind --all.

The check's Found stands whole as the machine record —
the standing census tests read it and stand untouched.
These specimens read the shaped serve
(prove/wordbanform.py) through the command boundary that
applies it (prove/allowance.py's word_ban_cmd).

The banned stem is never written literally in this file:
it is assembled at runtime from fragments, exactly as
the standing census tests assemble it, and the reported
fixtures carry it only on reported ground.
"""
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))

from gameright.core.contract.result import DEFAULT_MAX_BYTES, DEFAULT_MAX_LINES
from gameright.prove.prove.allowance import word_ban_cmd
from gameright.prove.wordban import word_ban

# The stem, in pieces. No assembled form stands in this file.
STEM = "den" + "ominat"
PAST = STEM + "ed"
CLASS_NAME = "the banned word family"

CONFIG = (
    'excludes = ["records/*", "generated/*"]\n'
    "\n"
    "[[class]]\n"
    f'name = "{CLASS_NAME}"\n'
    'needles = [["den", "ominat"]]\n'
    'reports = ["packages/*/tests/*", "docs/manual.md"]\n'
    'reason = "say named instead"\n'
)


def write(root: Path, rel: str, text: str) -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def serve(root: Path, all_form: bool = False):
    ctx = SimpleNamespace(
        args=SimpleNamespace(root=str(root), config=None, all=all_form),
        out=[],
    )
    status, fields = word_ban_cmd(ctx)
    return status, fields, ctx.out


class VerdictFormTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        write(self.root, "design/word-ban.toml", CONFIG)

    def tearDown(self):
        self._tmp.cleanup()

    def plant_reported_population(self, count: int = 60):
        """Standing hits on reported ground alone: the
        census passes, and its whole body carries one line
        per reported file — the population the sweep priced
        at 94–95 lines on this repo's own tree."""
        for index in range(count):
            write(
                self.root,
                f"packages/gameright-x/tests/test_b{index}.py",
                f"# {PAST}\n",
            )

    def test_the_default_serve_is_the_verdict_form(self):
        self.plant_reported_population()
        status, fields, lines = serve(self.root)
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["reported"], 60)
        self.assertEqual(len(lines), 4)
        self.assertTrue(lines[0].startswith("word-ban: "))
        self.assertEqual(
            lines[1],
            "Clean in judged hand text; "
            "60 occurrence(s) on reported ground.",
        )
        self.assertIn("reported=60", lines[2])
        self.assertIn("--all", lines[3])
        # No reported hit line stands in the default body.
        self.assertFalse(
            any("reported, not judged here" in line for line in lines)
        )

    def test_the_verdict_form_reads_whole_inside_the_budget(self):
        # The card's specimen, on a planted population whose
        # whole body stands over the line budget: the
        # default serve fits both budgets whole, no store
        # round-trip.
        self.plant_reported_population()
        whole = word_ban(self.root, None)
        self.assertGreater(len(whole.lines), DEFAULT_MAX_LINES)
        _status, _fields, lines = serve(self.root)
        body = "\n".join(lines)
        self.assertLessEqual(len(lines), DEFAULT_MAX_LINES)
        self.assertLessEqual(len(body), DEFAULT_MAX_BYTES)

    def test_all_serves_the_runs_lines_exactly(self):
        self.plant_reported_population()
        found = word_ban(self.root, None)
        _status, _fields, lines = serve(self.root, all_form=True)
        self.assertEqual(lines, found.lines)

    def test_fields_stand_between_the_two_forms(self):
        self.plant_reported_population()
        _s1, default_fields, _l1 = serve(self.root)
        _s2, all_fields, _l2 = serve(self.root, all_form=True)
        self.assertEqual(default_fields, all_fields)

    def test_a_failure_serves_the_whole_body(self):
        # Detail on a failure is the exception: the judged
        # hit lines are the curing seat's working set and
        # stand in full beside the class's reason.
        write(self.root, "tests/test_a.py", f"# the record {PAST} the supply\n")
        found = word_ban(self.root, None)
        status, _fields, lines = serve(self.root)
        self.assertEqual(status, "FAIL")
        self.assertEqual(lines, found.lines)
        joined = "\n".join(lines)
        self.assertIn("tests/test_a.py", joined)
        self.assertIn("say named instead", joined)

    def test_a_clean_pass_with_no_reported_ground_stands_as_composed(self):
        write(self.root, "tests/test_a.py", "# the record named the supply\n")
        found = word_ban(self.root, None)
        status, _fields, lines = serve(self.root)
        self.assertEqual(status, "PASS")
        self.assertEqual(lines, found.lines)
        self.assertEqual(len(lines), 2)

    def test_an_info_stands_as_composed(self):
        bare = self.root / "bare"
        bare.mkdir()
        write(bare, "tests/test_a.py", f"# {PAST}\n")
        found = word_ban(bare, None)
        status, _fields, lines = serve(bare)
        self.assertEqual(status, "INFO")
        self.assertEqual(lines, found.lines)


if __name__ == "__main__":
    unittest.main()
