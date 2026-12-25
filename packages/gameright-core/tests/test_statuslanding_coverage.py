from statuslandingkit import *  # noqa: F401,F403
import unittest
from gameright.core.ciworkflow import render_workflow
from gameright.core.statuslanding import parse_declaration, run_landing_check
from statuslandingkit import NOW, SCRIPTS, declaration, make_tree, script_run, write_files


class CoverageTests(unittest.TestCase):
    """The coverage read over fixture trees: the workflow
    files are text fixtures in the generated shape (via
    ciworkflow.render_workflow) or hand shapes; only the
    declared checks run."""

    def setUp(self):
        self.tmp, self.root = make_tree(SCRIPTS)
        self.addCleanup(self.tmp.cleanup)
        self.config = self.root / "landing.yaml"

    def run_gate(self, text: str, files: dict[str, str] | None = None):
        write_files(self.root, files or {})
        self.config.write_text(text, encoding="utf-8")
        return run_landing_check(self.config, self.root, now=NOW)

    def declared(self, *names: str) -> str:
        return declaration(
            [(name, script_run(self.root, "ok.py"), f"Fix {name}.", None) for name in names]
        )

    def test_an_uncovered_ci_check_is_printed_and_the_verdict_stands(self):
        workflow = render_workflow(["changelog", "code-map", "prove"], "0.3.2")
        found, detail = self.run_gate(
            self.declared("changelog", "prove"),
            {".github/workflows/gameright.yml": workflow},
        )
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["state"], "clear")
        self.assertEqual(found.fields["ci_checks"], 3)
        self.assertEqual(found.fields["uncovered"], 1)
        self.assertEqual(found.fields["coverage"], "read")
        text = "\n".join(found.lines)
        self.assertIn("coverage: uncovered — CI runs code-map", text)
        self.assertIn("neither declares it nor names it direct", text)
        self.assertEqual(detail["coverage"]["uncovered"], ["code-map"])

    def test_naming_the_check_direct_empties_the_uncovered_set(self):
        workflow = render_workflow(["changelog", "code-map", "prove"], "0.3.2")
        text_decl = self.declared("changelog", "prove") + (
            "direct:\n  code-map: runs as its own CI job\n"
        )
        found, _detail = self.run_gate(
            text_decl, {".github/workflows/gameright.yml": workflow}
        )
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["uncovered"], 0)
        text = "\n".join(found.lines)
        self.assertIn("every check CI runs is declared or named direct", text)
        self.assertIn("the uncovered set is empty", text)

    def test_no_direct_section_still_prints_the_uncovered_set(self):
        # Acceptance: a declaration with no direct section
        # at all reads the section as empty, not as an
        # error — and its uncovered set prints.
        workflow = render_workflow(["code-map"], "0.3.2")
        found, _detail = self.run_gate(
            self.declared("changelog"),
            {".github/workflows/gameright.yml": workflow},
        )
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["uncovered"], 1)
        self.assertIn("code-map", "\n".join(found.lines))

    def test_no_workflows_names_the_absent_read(self):
        found, _detail = self.run_gate(self.declared("changelog"))
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["coverage"], "absent")
        self.assertEqual(found.fields["ci_checks"], 0)
        self.assertIn(
            "no CI workflow stands under", "\n".join(found.lines)
        )

    def test_a_drifted_workflow_is_named_unread_never_guessed(self):
        found, _detail = self.run_gate(
            self.declared("changelog"),
            {".github/workflows/gameright.yml": "name: Hand-kept\non:\n  push:\n"},
        )
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["coverage"], "unread")
        text = "\n".join(found.lines)
        self.assertIn(".github/workflows/gameright.yml could not be read", text)
        self.assertIn("no jobs: section", text)
        self.assertIn("nothing is guessed from it", text)

    def test_a_partial_read_still_names_the_uncovered_set(self):
        workflow = render_workflow(["code-map"], "0.3.2")
        found, _detail = self.run_gate(
            self.declared("changelog"),
            {
                ".github/workflows/gameright.yml": workflow,
                ".github/workflows/extra.yml": "name: Drifted\n",
            },
        )
        self.assertEqual(found.fields["coverage"], "partial")
        self.assertEqual(found.fields["uncovered"], 1)
        text = "\n".join(found.lines)
        self.assertIn("extra.yml could not be read", text)
        self.assertIn("coverage: uncovered — CI runs code-map", text)

    def test_jobs_that_are_not_harness_checks_are_not_the_gate_universe(self):
        workflow = (
            "name: Hand CI\non:\n  push:\njobs:\n"
            "  tests:\n    runs-on: ubuntu-latest\n"
            "  code-map:\n    runs-on: ubuntu-latest\n"
        )
        found, _detail = self.run_gate(
            self.declared("changelog"),
            {".github/workflows/ci.yml": workflow},
        )
        self.assertEqual(found.fields["ci_checks"], 1)
        self.assertEqual(found.fields["uncovered"], 1)
        self.assertIn("CI runs code-map", "\n".join(found.lines))

    def test_a_miss_still_carries_the_coverage_line(self):
        workflow = render_workflow(["code-map"], "0.3.2")
        found, _detail = self.run_gate(
            declaration(
                [("bad", script_run(self.root, "bad.py"), "Fix it.", None)]
            ),
            {".github/workflows/gameright.yml": workflow},
        )
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["state"], "missed")
        self.assertIn("coverage: uncovered", "\n".join(found.lines))
