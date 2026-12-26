from flowstepskit import *  # noqa: F401,F403
import tempfile
import unittest
from pathlib import Path
from gameright.core import cli, definitions, flowrun, flowsteps, mcp
from gameright.core.flowcheck import (
    parse_declaration, parse_experiment, parse_experiment_arms)
from gameright.core.flowrun import execute_gather
from gameright.core.flowsteps import execute_step
from flowstepskit import ASSEMBLY, DEFECTIVE, GATHER_OFF, NOW, NO_UNDERSTAND, TASK, UMBRELLA_BINDING_RUN, UNDERSTAND_COMMAND, UNDERSTAND_OFF, entry_of, fake_builder, run_gather, run_step, write_tree


class BindingAssignmentTests(unittest.TestCase):
    """Issue #1443: the language text a run's assignment
    rendering serves for the prove language is the text
    of the binding the run is declared under — a run
    whose prove step binds the interim umbrella serves
    the composed-verdict form, a run binding
    prove-cases serves the selection form, and the
    run's own declaration governs over the tree's
    standing one. The rendering under test is
    flowrun's, the one every assignment serve runs
    through."""

    def served_text(self, declaration: str) -> str:
        with tempfile.TemporaryDirectory() as tmp:
            # The tree's standing declaration binds
            # prove-cases (ASSEMBLY, written by
            # write_tree); the run's steps are parsed
            # from the declaration handed in.
            root = write_tree(Path(tmp), ASSEMBLY)
            steps, problems, _seeds = parse_declaration(
                declaration)
            self.assertEqual(problems, [])
            step = next(
                s for s in steps if s["name"] == "prove")
            text, problem = flowrun._language_text(
                root, step, steps)
            self.assertEqual(problem, "")
            return text

    def test_cases_binding_serves_the_selection_form(self):
        text = self.served_text(ASSEMBLY)
        self.assertIn("Selection is the command's", text)
        self.assertIn("baseline capture over every live case", text)
        self.assertNotIn("prove umbrella", text)
        self.assertNotIn("gameright-setting", text)

    def test_a_run_under_its_own_declaration_serves_its_binding(self):
        text = self.served_text(UMBRELLA_BINDING_RUN)
        self.assertIn(
            "The command runs the prove umbrella "
            "over the working tree", text)
        self.assertIn(
            "composes its verdict with the landing check", text)
        self.assertNotIn("Selection is the command's", text)
        self.assertNotIn("gameright-setting", text)


class ToggleAssignmentTests(unittest.TestCase):
    """Issue #1442: an assignment's language text is the
    text of the combination the run is declared under —
    the understand assignment under gather off carries
    the seed-closing step as its standing procedure, the
    implement assignment under understand off carries
    the brief form, and a run under a declaration of its
    own is served under that declaration's toggles, not
    the tree's standing ones."""

    def gathered(self, tmp: str, declaration: str = ASSEMBLY) -> Path:
        root = write_tree(Path(tmp), declaration)
        status, _lines, _fields, _record = run_gather(root)
        self.assertEqual(status, "PASS")
        return root

    def test_gather_off_assignment_carries_the_seed_closing_step(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self.gathered(tmp, GATHER_OFF)
            status, lines, _fields, _record = run_step(root, "understand")
            self.assertEqual(status, "INFO", lines)
            text = entry_of(root, "understand")[
                "assignment"]["language_text"]
            self.assertIn("close the seed", text)
            self.assertIn("There is no packet", text)
            self.assertNotIn("With gather off", text)
            self.assertNotIn("gameright-setting", text)

    def test_gather_on_assignment_carries_no_seed_closing_step(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self.gathered(tmp)
            status, lines, _fields, _record = run_step(root, "understand")
            self.assertEqual(status, "INFO", lines)
            text = entry_of(root, "understand")[
                "assignment"]["language_text"]
            self.assertNotIn("close the seed", text)

    def test_understand_off_assignment_carries_the_brief_form(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self.gathered(tmp, UNDERSTAND_OFF)
            status, lines, _fields, _record = run_step(root, "understand")
            self.assertEqual(status, "PASS", lines)
            status, lines, _fields, _record = run_step(root, "implement")
            self.assertEqual(status, "INFO", lines)
            text = entry_of(root, "implement")[
                "assignment"]["language_text"]
            self.assertIn(
                "the task and the packet are the whole brief", text)
            self.assertIn("the brief's declared scope", text)
            self.assertNotIn("the approach's declared scope", text)
            self.assertNotIn("gameright-setting", text)

    def test_a_run_under_its_own_declaration_serves_its_combination(self):
        with tempfile.TemporaryDirectory() as tmp:
            # The tree's standing declaration enables the
            # gather; the run's own declaration disables
            # it. The assignment is served under the
            # run's combination.
            root = write_tree(Path(tmp), ASSEMBLY)
            alt = root / "alt-flow.yaml"
            alt.write_text(GATHER_OFF, encoding="utf-8", newline="\n")
            status, _lines, _fields, _record = execute_gather(
                root, alt, task=TASK, moment=NOW, run_id="run1",
                packet_builder=fake_builder)
            self.assertEqual(status, "PASS")
            status, lines, _fields, _record = execute_step(
                root, alt, step_name="understand", task=TASK,
                moment=NOW, run_id="run1")
            self.assertEqual(status, "INFO", lines)
            text = entry_of(root, "understand")[
                "assignment"]["language_text"]
            self.assertIn("close the seed", text)


class RefusalTests(unittest.TestCase):
    def test_no_understand_step_declared(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), NO_UNDERSTAND)
            status, lines, fields, _record = run_step(root, "understand")
            self.assertEqual(status, "FAIL", lines)
            self.assertEqual(fields["error"], "no-understand-step")

    def test_a_command_form_understand_has_no_runner(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), UNDERSTAND_COMMAND)
            status, lines, fields, _record = run_step(root, "understand")
            self.assertEqual(status, "FAIL", lines)
            self.assertEqual(fields["error"], "no-runner-for-form")
            self.assertFalse((root / "flow-runs").exists())

    def test_a_defective_declaration_runs_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), DEFECTIVE)
            status, lines, fields, _record = run_step(root, "understand")
            self.assertEqual(status, "FAIL", lines)
            self.assertEqual(fields["state"], "defective")
            self.assertFalse((root / "flow-runs").exists())

    def test_a_bad_run_id_refuses(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), ASSEMBLY)
            status, lines, fields, _record = run_step(
                root, "understand", run_id="../escape")
            self.assertEqual(status, "FAIL", lines)
            self.assertEqual(fields["error"], "bad-run-id")

    def test_a_damaged_record_refuses(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), ASSEMBLY)
            run_dir = root / "flow-runs" / "run1"
            run_dir.mkdir(parents=True)
            (run_dir / "record.json").write_text(
                "not json", encoding="utf-8")
            status, lines, fields, _record = run_step(root, "understand")
            self.assertEqual(status, "FAIL", lines)
            self.assertEqual(fields["error"], "record-unreadable")
