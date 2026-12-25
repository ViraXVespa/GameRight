from __future__ import annotations
from pathlib import Path


def write(root: Path, rel: str, text: str) -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


DECLARATION = """\
test_roots: [tests, more/tests]
full_triggers: [pyproject.toml]
no_tests: [docs/, *.md]
"""


PASSING = (
    "import unittest\n\n"
    "class T(unittest.TestCase):\n"
    "    def test_ok(self):\n"
    "        self.assertTrue(True)\n"
)


def make_two_suite_tree(root: Path) -> Path:
    write(root, "design/affected.yaml", DECLARATION)
    write(root, "pkg/__init__.py", "")
    write(root, "pkg/core.py", "VALUE = 1\n")
    # tests/: test_alpha cross-imports its sibling test_beta —
    # the import that only resolves with the suite directory
    # on the child's path.
    write(root, "tests/test_beta.py",
          "BETA = 10\n\n" + PASSING)
    write(root, "tests/test_alpha.py",
          "import unittest\n"
          "from test_beta import BETA\n"
          "from pkg.core import VALUE\n\n"
          "class T(unittest.TestCase):\n"
          "    def test_both(self):\n"
          "        self.assertEqual(BETA + VALUE, 11)\n")
    # more/tests/: the same sibling shape in a second suite.
    write(root, "more/tests/test_delta.py",
          "DELTA = 20\n\n" + PASSING)
    write(root, "more/tests/test_gamma.py",
          "import unittest\n"
          "from test_delta import DELTA\n\n"
          "class T(unittest.TestCase):\n"
          "    def test_delta(self):\n"
          "        self.assertEqual(DELTA, 20)\n")
    return root
