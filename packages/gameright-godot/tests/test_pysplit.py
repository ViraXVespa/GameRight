"""lint pysplit: outline, mechanical source and test splits, stale references."""
from __future__ import annotations

import io
import json
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from gameright.core.cli import main

MOD = '''"""Module doc."""
from __future__ import annotations

import os
from pathlib import Path

LIMIT = 3
_ROOT = Path(__file__).parents[1]


def _helper(x):
    # helper comment
    return x + LIMIT


def public(x):
    return _helper(x) + len(os.sep)


def other():
    return str(_ROOT)
'''

TEST = '''import unittest

VALUE = 2


def helper():
    return VALUE


class Base(unittest.TestCase):
    def setUp(self):
        self.x = helper()


class CalcTests(Base):
    def test_a(self):
        self.assertEqual(self.x, 2)

    def test_b(self):
        self.assertEqual(helper(), 2)

    def test_c(self):
        self.assertTrue(VALUE)
'''


def _run(*argv: str) -> tuple[int, str]:
    buf = io.StringIO()
    with redirect_stdout(buf):
        code = main(list(argv))
    return code, buf.getvalue()


class PysplitTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "pkg").mkdir()
        (self.root / "tests").mkdir()
        (self.root / "tools").mkdir()
        (self.root / "pkg" / "mod.py").write_text(MOD, encoding="utf-8")
        (self.root / "tests" / "test_calc.py").write_text(TEST, encoding="utf-8")
        (self.root / "tests" / "test_use.py").write_text(
            "from pkg import mod\n\n\ndef test_p():\n    assert mod._helper(1) == 4\n", encoding="utf-8")
        subprocess.run(["git", "init", "-q"], cwd=self.root, check=True)
        subprocess.run(["git", "add", "-A"], cwd=self.root, check=True)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def plan(self, name: str, data: dict) -> str:
        p = self.root / name
        p.write_text(json.dumps(data), encoding="utf-8")
        return str(p)

    def test_outline_lists_units_sizes_uses_and_depth(self) -> None:
        code, out = _run("lint", "pysplit", "--outline", str(self.root / "pkg" / "mod.py"), "--root", str(self.root))
        self.assertEqual(code, 0, out)
        self.assertIn("_helper", out)
        self.assertIn("LIMIT", out)
        self.assertIn("depth-sensitive", out)
        self.assertIn("RESULT INFO", out)
        code, out = _run("lint", "pysplit", "--outline", str(self.root / "tests" / "test_calc.py"))
        self.assertIn(".test_b", out)

    def test_source_split_moves_verbatim_and_reexports_private_uses(self) -> None:
        plan = self.plan("p.json", {"file": "pkg/mod.py", "kind": "source", "wrapper": False,
                                   "pieces": {"helpers": ["LIMIT", "_helper"], "roots": ["_ROOT", "other"]},
                                   "facade": ["public"]})
        code, out = _run("lint", "pysplit", "--plan", plan, "--root", str(self.root), "--dry-run")
        self.assertEqual(code, 0, out)
        self.assertTrue((self.root / "pkg" / "mod.py").exists())
        self.assertFalse((self.root / "pkg" / "mod").exists())
        code, out = _run("lint", "pysplit", "--plan", plan, "--root", str(self.root))
        self.assertEqual(code, 0, out)
        self.assertIn("RESULT PASS", out)
        self.assertIn("WARNING", out)
        facade = (self.root / "pkg" / "mod" / "__init__.py").read_text()
        self.assertIn("_helper", facade)
        self.assertIn("def public(x):", facade)
        helpers = (self.root / "pkg" / "mod" / "helpers.py").read_text()
        self.assertIn("    # helper comment\n    return x + LIMIT", helpers)
        r = subprocess.run([sys.executable, "-c", "from pkg import mod; print(mod.public(1), mod._helper(2), mod.LIMIT)"],
                           cwd=self.root, capture_output=True, text=True)
        self.assertEqual(r.stdout.split(), ["5", "5", "3"], r.stderr)

    def test_unassigned_unit_fails_before_writing(self) -> None:
        plan = self.plan("p.json", {"file": "pkg/mod.py", "pieces": {"helpers": ["LIMIT"]}, "wrapper": False})
        code, out = _run("lint", "pysplit", "--plan", plan, "--root", str(self.root))
        self.assertNotEqual(code, 0)
        self.assertIn("unassigned unit", out)
        self.assertIn("RESULT FAIL", out)
        self.assertTrue((self.root / "pkg" / "mod.py").exists())

    def test_piece_over_cap_fails(self) -> None:
        plan = self.plan("p.json", {"file": "pkg/mod.py", "wrapper": False,
                                   "pieces": {"helpers": ["LIMIT", "_helper", "_ROOT", "other", "public"]}})
        code, out = _run("lint", "pysplit", "--plan", plan, "--root", str(self.root), "--cap", "40", "--dry-run")
        self.assertNotEqual(code, 0)
        self.assertIn("OVER-CAP", out)

    def test_test_split_is_flat_with_kit_and_mixin_before_base(self) -> None:
        plan = self.plan("t.json", {
            "file": "tests/test_calc.py", "kind": "test",
            "pieces": {"test_calc_1": ["Base", "CalcTests"], "test_calc_2": []},
            "kit": "calckit", "kit_names": ["VALUE", "helper"],
            "classes": {"CalcTests": {"keep_in": "test_calc_1", "mixins": {
                "CalcMore": {"piece": "test_calc_2", "methods": ["test_b", "test_c"]}}}}})
        code, out = _run("lint", "pysplit", "--plan", plan, "--root", str(self.root))
        self.assertEqual(code, 0, out)
        self.assertFalse((self.root / "tests" / "test_calc.py").exists())
        one = (self.root / "tests" / "test_calc_1.py").read_text()
        self.assertIn("class CalcTests(CalcMore, Base):", one)
        self.assertIn("from calckit import *", one)
        self.assertIn("def test_c(self):", (self.root / "tests" / "test_calc_2.py").read_text())
        r = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-p", "test_calc_*.py"],
                           cwd=self.root, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("Ran 3 tests", r.stderr)

    def test_tools_script_keeps_a_wrapper_at_its_path(self) -> None:
        (self.root / "tools" / "runner.py").write_text(
            "def greet():\n    return 'hi'\n\n\ndef main():\n    print(greet())\n    return 0\n\n\n"
            "if __name__ == '__main__':\n    main()\n", encoding="utf-8")
        plan = self.plan("w.json", {"file": "tools/runner.py", "pieces": {"greet": ["greet"], "cli": ["main"]}})
        code, out = _run("lint", "pysplit", "--plan", plan, "--root", str(self.root))
        self.assertEqual(code, 0, out)
        self.assertTrue((self.root / "tools" / "runner" / "__init__.py").exists())
        r = subprocess.run([sys.executable, "tools/runner.py"], cwd=self.root, capture_output=True, text=True)
        self.assertEqual(r.stdout.strip(), "hi", r.stderr)

    def test_refs_lists_remaining_namings(self) -> None:
        (self.root / "README.md").write_text("see pkg/mod.py\n", encoding="utf-8")
        code, out = _run("lint", "pysplit", "--refs", "pkg/mod.py", "--root", str(self.root))
        self.assertEqual(code, 0, out)
        self.assertIn("README.md:1", out)

    def test_exactly_one_mode(self) -> None:
        code, out = _run("lint", "pysplit")
        self.assertNotEqual(code, 0)
        self.assertIn("exactly one", out)
