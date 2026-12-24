"""Tests for affected-test selection (issue #844).

The selection is pinned over a throwaway tree whose import graph
is known: a changed module selects the tests that reach it
(directly and transitively, with the chain named in the
derivation), a changed test selects itself, a words-only change
selects nothing, a full trigger and an unmapped change select
the whole suite, the PR selection unions the declared
always-run set, and the guard / e2e gates answer from the
declaration's own patterns. The generated CI surface is pinned
as text: the affected job and one gated job per declared guard.
"""
from __future__ import annotations

import io
import tempfile
import unittest
from pathlib import Path

from gameright.core import cli
from gameright.prove.affected import load_declaration
from gameright.prove.affectedrun import affected, render_ci_workflow


def write(root: Path, rel: str, text: str) -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


DECLARATION = """\
test_roots: [tests]
full_triggers: [.github/workflows/, pyproject.toml, design/affected.yaml]
always_run: [tests/test_always.py]
no_tests: [docs/, *.md, changelog/]
e2e: [app/, tests/e2e/]
guards:
  roadmap:
    - design/roadmap.yaml
    - ROADMAP.md
  bundle:
    - app/
"""


def make_tree(root: Path) -> Path:
    write(root, "design/affected.yaml", DECLARATION)
    write(root, "pkg/__init__.py", "")
    write(root, "pkg/core.py", "VALUE = 1\n")
    write(root, "pkg/wrap.py", "from pkg.core import VALUE\n\nWRAPPED = VALUE\n")
    write(root, "other/__init__.py", "")
    write(root, "other/thing.py", "THING = 2\n")
    write(root, "tests/test_core.py", "from pkg.core import VALUE\n")
    write(root, "tests/test_wrap.py", "from pkg.wrap import WRAPPED\n")
    write(root, "tests/test_thing.py", "from other.thing import THING\n")
    write(root, "tests/test_always.py", "# tree-wide verdicts\n")
    return root


class AffectedTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = make_tree(Path(self._tmp.name))

    def select(self, files, **kw):
        return affected(self.root, files_arg=",".join(files), **kw)

    def test_direct_importer_selected_with_derivation(self):
        found = self.select(["pkg/core.py"])
        self.assertEqual(found.status, "PASS")
        # test_core imports pkg.core directly; test_wrap reaches it
        # transitively through pkg.wrap.
        # The RESULT fields carry the selection as a count (issue
        # #1554); the list itself, each module with its derivation,
        # stands in the body lines.
        self.assertEqual(found.fields["selected"], 2)
        by_module = {
            line.split(" — ")[0].strip(): line for line in found.lines if " — " in line
        }
        self.assertIn("pkg.core", by_module["tests.test_core"])
        self.assertIn("pkg.wrap", by_module["tests.test_wrap"])
        self.assertFalse(found.fields["full_suite"])

    def test_unrelated_module_selects_only_its_test(self):
        found = self.select(["other/thing.py"])
        self.assertEqual(found.fields["selected"], 1)

    def test_changed_test_selects_itself(self):
        found = self.select(["tests/test_thing.py"])
        self.assertEqual(found.fields["selected"], 1)

    def test_words_only_change_selects_nothing(self):
        found = self.select(["docs/guide.md", "README.md"])
        self.assertEqual(found.fields["selected"], 0)
        self.assertFalse(found.fields["full_suite"])

    def test_full_trigger_selects_whole_suite(self):
        found = self.select(["pyproject.toml"])
        self.assertTrue(found.fields["full_suite"])
        self.assertEqual(found.fields["selected"], 4)

    def test_unmapped_change_selects_whole_suite(self):
        write(self.root, "pkg/newmod.py", "NEW = 3\n")
        found = self.select(["pkg/newmod.py"])
        self.assertTrue(found.fields["full_suite"])
        core_line = next(
            line for line in found.lines if line.strip().startswith("tests.test_core")
        )
        self.assertIn("unmapped", core_line)

    def test_pr_selection_unions_always_run(self):
        found = self.select(["other/thing.py"], pr=True)
        self.assertEqual(found.fields["selected"], 2)
        named = {
            line.split(" — ")[0].strip()
            for line in found.lines
            if " — " in line and line.strip().startswith("tests.")
        }
        self.assertEqual(named, {"tests.test_always", "tests.test_thing"})

    def test_module_form_always_run_selects_the_same_suite(self):
        # Issue #1316: module form selects the same suite, no NameError.
        text = DECLARATION.replace(
            "always_run: [tests/test_always.py]", "always_run: [tests.test_always]")
        write(self.root, "design/affected.yaml", text)
        found = self.select(["other/thing.py"], pr=True)
        self.assertEqual(found.status, "PASS")
        # The RESULT field carries the count (issue #1554); the
        # modules themselves stand named in the body listing.
        self.assertEqual(found.fields["selected"], 2)
        named = {
            line.split(" — ")[0].strip()
            for line in found.lines
            if " — " in line and line.strip().startswith("tests.")
        }
        self.assertEqual(named, {"tests.test_always", "tests.test_thing"})

    def test_all_selects_whole_suite(self):
        found = self.select(["docs/guide.md"], all_tests=True)
        self.assertEqual(found.fields["selected"], 4)

    def test_guard_gates(self):
        self.assertEqual(self.select(["design/roadmap.yaml"], guard="roadmap").lines, ["true"])
        self.assertEqual(self.select(["pkg/core.py"], guard="roadmap").lines, ["false"])
        # A full trigger can stale every guard.
        self.assertEqual(self.select(["pyproject.toml"], guard="bundle").lines, ["true"])
        self.assertEqual(
            self.select(["app/main.py"], guards=True).fields["guards"], ["bundle"]
        )
        unknown = self.select(["pkg/core.py"], guard="nope")
        self.assertEqual(unknown.status, "FAIL")

    def test_e2e_gate(self):
        self.assertEqual(self.select(["app/main.py"], e2e=True).lines, ["true"])
        self.assertEqual(self.select(["pkg/core.py"], e2e=True).lines, ["false"])

    def test_run_executes_the_selection(self):
        write(self.root, "tests/test_core.py",
              "import unittest\nfrom pkg.core import VALUE\n\n"
              "class T(unittest.TestCase):\n"
              "    def test_value(self):\n"
              "        self.assertEqual(VALUE, 1)\n")
        found = self.select(["pkg/core.py"], run=True)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["run_exit"], 0)

    def test_emit_ci_writes_the_generated_surface(self):
        found = affected(self.root, emit_ci=".github/workflows/affected.yml")
        self.assertEqual(found.status, "PASS")
        text = (self.root / ".github/workflows/affected.yml").read_text(encoding="utf-8")
        self.assertIn("gameright prove affected-tests", text)
        self.assertIn("guard-roadmap", text)
        self.assertIn("guard-bundle", text)

    def test_declaration_defaults_without_a_file(self):
        bare = Path(self._tmp.name) / "bare"
        write(bare, "tests/test_solo.py", "import solo\n")
        write(bare, "solo.py", "X = 1\n")
        decl, problem = load_declaration(bare)
        self.assertEqual(problem, "")
        self.assertEqual(decl.test_roots, ["tests"])
        # Issue #1952: the default no-tests class carries the
        # generated surfaces — baseline records, the
        # materialized baselines, and generated/.
        for pattern in (
            "design/baseline-records/",
            "design/*-baseline.json",
            "generated/",
        ):
            self.assertIn(pattern, decl.no_tests)
        found = affected(bare, files_arg="solo.py")
        self.assertEqual(found.fields["selected"], 1)

    def test_unreadable_declaration_is_refused(self):
        write(self.root, "design/affected.yaml", "just some prose\n")
        found = self.select(["pkg/core.py"])
        self.assertEqual(found.status, "FAIL")

    def test_rendered_workflow_names_the_command(self):
        decl, problem = load_declaration(self.root)
        self.assertEqual(problem, "")
        self.assertIn("--pr --run", render_ci_workflow(decl))


class DispatchTests(unittest.TestCase):
    def run_cli(self, argv):
        with tempfile.TemporaryDirectory() as log_root:
            stream = io.StringIO()
            code = cli.main(argv, stream=stream, log_root=Path(log_root))
        return code, stream.getvalue().splitlines()

    def test_affected_dispatches(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_tree(Path(tmp))
            code, lines = self.run_cli(
                ["prove", "affected-tests", "--root", str(root),
                 "--files", "pkg/core.py"]
            )
            self.assertEqual(code, 0)
            self.assertTrue(lines[-1].startswith("RESULT PASS"))
            self.assertTrue(any("tests.test_core" in line for line in lines))


if __name__ == "__main__":
    unittest.main()
