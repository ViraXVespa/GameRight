"""Tests for the affected run's shape and the selection's
scope (issue #914).

The run executes the selection the way the suites themselves
run: grouped by test root, one fresh child per suite directory
with that directory on the child's path. The fixture suites
cross-import siblings — the import shape the old one-process
root run could not load at all — and both suites must run,
each in its own process. A failing suite names its failing
test in the run's output and does not stop the other suite.

The scope is the tree's own tests: discovery passes over a
nested tree (a staged copy of another project, carrying its
own project marks) whose test fails by design — it is never
selected and never run — and the selection names the tree it
passed over. A declaration naming that same directory as a
test root governs instead: discovery is only the fallback.
"""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from gameright.prove.affected import load_declaration
from gameright.prove.affectedrun import affected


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


class RunShapeTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = make_two_suite_tree(Path(self._tmp.name))

    def select(self, files, **kw):
        return affected(self.root, files_arg=",".join(files), **kw)

    def test_run_groups_by_suite_and_sibling_imports_resolve(self):
        found = self.select(["pyproject.toml"], run=True)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["run_exit"], 0)
        groups = {g["suite"]: g for g in found.fields["run_groups"]}
        self.assertEqual(sorted(groups), ["more/tests", "tests"])
        self.assertEqual(groups["tests"]["modules"], 2)
        self.assertEqual(groups["more/tests"]["exit"], 0)

    def test_run_touches_only_the_selected_suite(self):
        found = self.select(["pkg/core.py"], run=True)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(
            [g["suite"] for g in found.fields["run_groups"]], ["tests"]
        )

    def test_empty_selection_run_is_unmeasured_not_pass(self):
        # Issue #1011: a change selecting no tests produces
        # the stated unmeasured state — never the PASS
        # a measured run earns, and not a FAIL either.
        found = self.select(["docs/guide.md"], run=True)
        self.assertEqual(found.status, "INFO")
        self.assertEqual(found.fields["state"], "unmeasured")
        self.assertEqual(found.fields["selected"], 0)
        self.assertNotIn("run_exit", found.fields)
        self.assertTrue(
            any("unmeasured" in line for line in found.lines), found.lines
        )

    def test_measured_run_carries_the_measured_state(self):
        found = self.select(["pkg/core.py"], run=True)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["state"], "measured")
        self.assertEqual(found.fields["run_exit"], 0)

    def test_empty_selection_dispatch_result_line_names_the_state(self):
        # The verdict's fields reach the RESULT line: a
        # dispatch over a words-only change reads INFO with
        # state=unmeasured, at the contract's ok exit.
        import io

        from gameright.core import cli

        with tempfile.TemporaryDirectory() as log_root:
            stream = io.StringIO()
            code = cli.main(
                ["prove", "affected-tests", "--root", str(self.root),
                 "--files", "docs/guide.md", "--run"],
                stream=stream, log_root=Path(log_root),
            )
        lines = stream.getvalue().splitlines()
        self.assertEqual(code, 0)
        self.assertTrue(lines[-1].startswith("RESULT INFO"), lines[-1])
        self.assertIn("state=unmeasured", lines[-1])

    def test_failure_account_leads_the_body(self):
        # Issue #1554: the bounded failure summary stands
        # directly under the header line — before the selection
        # listing the stdout budget would otherwise serve as the
        # head — naming the failing suite and its first failure.
        write(self.root, "more/tests/test_gamma.py",
              "import unittest\n"
              "from test_delta import DELTA\n\n"
              "class T(unittest.TestCase):\n"
              "    def test_delta(self):\n"
              "        self.assertEqual(DELTA, 99)\n")
        found = self.select(["pyproject.toml"], run=True)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(
            found.lines[1].startswith("affected: 1 failing suite(s)"),
            found.lines[:4],
        )
        self.assertIn("more/tests", found.lines[2])
        self.assertIn("FAIL:", found.lines[2])
        self.assertIn("test_gamma", found.lines[2])
        self.assertIn("AssertionError", found.lines[3])
        # The account precedes every per-module selection line.
        first_listing = next(
            i for i, line in enumerate(found.lines) if " — " in line and i > 1
        )
        self.assertGreater(first_listing, 3)

    def test_result_line_bounded_and_failure_in_the_printed_head(self):
        # Issue #1554's acceptance, in miniature: a dispatch
        # over a wide selection with one failure prints a RESULT
        # line whose size does not grow with the selection, and
        # the printed head — what survives the stdout budget —
        # names the failing suite and its first failure, so the
        # log alone yields the account.
        import io

        from gameright.core import cli

        for n in range(60):
            write(self.root, f"tests/test_extra_{n:02d}.py", PASSING)
        write(self.root, "more/tests/test_gamma.py",
              "import unittest\n"
              "from test_delta import DELTA\n\n"
              "class T(unittest.TestCase):\n"
              "    def test_delta(self):\n"
              "        self.assertEqual(DELTA, 99)\n")
        with tempfile.TemporaryDirectory() as log_root:
            stream = io.StringIO()
            code = cli.main(
                ["prove", "affected-tests", "--root", str(self.root),
                 "--files", "pyproject.toml", "--run"],
                stream=stream, log_root=Path(log_root),
            )
        out = stream.getvalue()
        lines = out.splitlines()
        self.assertEqual(code, 1)
        result = lines[-1]
        self.assertTrue(result.startswith("RESULT FAIL"), result)
        self.assertLess(len(result), 600, result)
        self.assertIn("selected=64", result)
        printed_head = out.split("line(s) omitted")[0]
        self.assertIn("more/tests", printed_head)
        self.assertIn("FAIL:", printed_head)
        self.assertIn("AssertionError", printed_head)

    def test_failing_suite_is_named_and_the_other_still_runs(self):
        write(self.root, "more/tests/test_gamma.py",
              "import unittest\n"
              "from test_delta import DELTA\n\n"
              "class T(unittest.TestCase):\n"
              "    def test_delta(self):\n"
              "        self.assertEqual(DELTA, 99)\n")
        found = self.select(["pyproject.toml"], run=True)
        self.assertEqual(found.status, "FAIL")
        self.assertNotEqual(found.fields["run_exit"], 0)
        groups = {g["suite"]: g for g in found.fields["run_groups"]}
        self.assertEqual(groups["tests"]["exit"], 0)
        self.assertNotEqual(groups["more/tests"]["exit"], 0)
        named = [line for line in found.lines if "FAIL:" in line]
        self.assertTrue(any("test_gamma" in line for line in named), found.lines)


class ScopeTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        write(self.root, "tests/test_ok.py", PASSING)
        # A nested tree: a staged copy of another project,
        # carrying its own design/ directory; its test fails
        # by design, as a benchmark subject's may.
        write(self.root, "subjects/demo/tree/design/notes.md", "the subject's own\n")
        write(self.root, "subjects/demo/tree/tests/test_designed.py",
              "import unittest\n\n"
              "class T(unittest.TestCase):\n"
              "    def test_designed_failure(self):\n"
              "        self.assertEqual(1, 2)\n")

    def test_discovery_passes_over_the_nested_tree(self):
        decl, problem = load_declaration(self.root)
        self.assertEqual(problem, "")
        self.assertEqual(decl.test_roots, ["tests"])
        self.assertEqual(decl.nested_trees, ["subjects/demo/tree"])

    def test_the_nested_suite_is_never_selected_or_run(self):
        found = affected(self.root, files_arg="anything.py", all_tests=True, run=True)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["run_exit"], 0)
        self.assertEqual(found.fields["selected"], 1)
        scope = [line for line in found.lines if "scope:" in line]
        self.assertTrue(any("subjects/demo/tree" in line for line in scope), found.lines)

    def test_a_declaration_naming_the_nested_tests_governs(self):
        write(self.root, "design/affected.yaml",
              "test_roots: [subjects/demo/tree/tests]\n")
        decl, problem = load_declaration(self.root)
        self.assertEqual(problem, "")
        self.assertEqual(decl.test_roots, ["subjects/demo/tree/tests"])
        self.assertEqual(decl.nested_trees, [])


if __name__ == "__main__":
    unittest.main()
