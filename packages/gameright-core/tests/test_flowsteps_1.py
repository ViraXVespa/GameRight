from flowstepskit import *  # noqa: F401,F403
import hashlib
import tempfile
import unittest
from pathlib import Path
from gameright.core.flowcheck import (
    parse_declaration, parse_experiment, parse_experiment_arms)
from gameright.core.flowsteps import execute_step
from flowstepskit import APPROACH, ASSEMBLY, NOW, deposit, deposit_empty, deposit_nothing, deposit_raises, entry_of, run_gather, run_step, write_tree


class UnderstandRunnerTests(unittest.TestCase):
    def gathered(self, tmp: str, declaration: str = ASSEMBLY) -> Path:
        root = write_tree(Path(tmp), declaration)
        status, _lines, _fields, _record = run_gather(root)
        self.assertEqual(status, "PASS")
        return root

    def test_the_assignment_stands_awaiting_with_its_inputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self.gathered(tmp)
            status, lines, fields, _record = run_step(root, "understand")
            self.assertEqual(status, "INFO", lines)
            self.assertEqual(fields["state"], "awaiting")
            entry = entry_of(root, "understand")
            self.assertEqual(entry["state"], "awaiting")
            self.assertEqual(entry["language"], "flow-understand")
            assignment = entry["assignment"]
            self.assertIn("not evidence of its cause",
                          assignment["language_text"])
            self.assertEqual(
                assignment["inputs"]["packet"]["state"], "stands")
            self.assertEqual(
                assignment["inputs"]["packet"]["path"],
                "flow-runs/run1/packet.md")
            self.assertEqual(
                assignment["artefact"], "flow-runs/run1/approach.md")

    def test_a_deposit_seals_the_step_with_its_digest(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self.gathered(tmp)
            status, _lines, fields, _record = run_step(
                root, "understand", agent_executor=deposit(APPROACH))
            self.assertEqual(status, "PASS")
            data = APPROACH.encode("utf-8")
            self.assertEqual(fields["sha256"],
                             hashlib.sha256(data).hexdigest())
            entry = entry_of(root, "understand")
            self.assertEqual(entry["state"], "done")
            self.assertEqual(
                entry["artefacts"]["approach"]["sha256"],
                hashlib.sha256(data).hexdigest())
            self.assertEqual(
                entry["inputs"]["packet"]["state"], "stands")

    def test_a_session_depositing_nothing_records_a_failed_step(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self.gathered(tmp)
            status, _lines, _fields, _record = run_step(
                root, "understand", agent_executor=deposit_nothing)
            self.assertEqual(status, "FAIL")
            entry = entry_of(root, "understand")
            self.assertEqual(entry["state"], "failed")
            self.assertIn("produced no approach", entry["detail"])
            self.assertFalse(
                (root / "flow-runs" / "run1" / "approach.md").exists())

    def test_an_empty_deposit_records_a_failed_step(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self.gathered(tmp)
            status, _lines, _fields, _record = run_step(
                root, "understand", agent_executor=deposit_empty)
            self.assertEqual(status, "FAIL")
            self.assertEqual(entry_of(root, "understand")["state"],
                             "failed")

    def test_a_raising_session_records_a_failed_step(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self.gathered(tmp)
            status, _lines, _fields, _record = run_step(
                root, "understand", agent_executor=deposit_raises)
            self.assertEqual(status, "FAIL")
            entry = entry_of(root, "understand")
            self.assertEqual(entry["state"], "failed")
            self.assertIn("the session died", entry["detail"])

    def test_an_awaiting_step_rerenders_its_assignment(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self.gathered(tmp)
            run_step(root, "understand")
            status, lines, fields, _record = run_step(root, "understand")
            self.assertEqual(status, "INFO", lines)
            self.assertEqual(fields["state"], "awaiting")
            self.assertTrue(
                any("stands awaiting" in line for line in lines), lines)

    def test_a_terminal_step_is_not_re_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self.gathered(tmp)
            run_step(root, "understand", agent_executor=deposit(APPROACH))
            status, lines, fields, _record = run_step(
                root, "understand", agent_executor=deposit(APPROACH))
            self.assertEqual(status, "FAIL", lines)
            self.assertEqual(fields["error"], "already-recorded")

    def test_a_task_mismatch_refuses(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self.gathered(tmp)
            status, lines, fields, _record = execute_step(
                root, root / "design" / "flow.yaml",
                step_name="understand", task="A different task",
                run_id="run1", moment=NOW)
            self.assertEqual(status, "FAIL", lines)
            self.assertEqual(fields["error"], "task-mismatch")

    def test_a_variant_selected_by_experiment_assigns_its_language(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self.gathered(tmp)
            descriptor = Path(tmp) / "experiment.yaml"
            descriptor.write_text(
                "variants:\n  understand: terse\n", encoding="utf-8")
            text = descriptor.read_text(encoding="utf-8")
            overrides, problems = parse_experiment(text)
            arms, arm_problems = parse_experiment_arms(text)
            self.assertEqual(problems + arm_problems, [])
            status, _lines, _fields, _record = run_step(
                root, "understand",
                experiment=(str(descriptor), overrides, arms))
            self.assertEqual(status, "INFO")
            entry = entry_of(root, "understand")
            self.assertEqual(entry["language"], "flow-understand-terse")
            self.assertIn("Outcome first",
                          entry["assignment"]["language_text"])

    def test_a_language_changed_under_an_assignment_refuses(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self.gathered(tmp)
            run_step(root, "understand")
            descriptor = Path(tmp) / "experiment.yaml"
            descriptor.write_text(
                "variants:\n  understand: terse\n", encoding="utf-8")
            text = descriptor.read_text(encoding="utf-8")
            overrides, _p = parse_experiment(text)
            arms, _ap = parse_experiment_arms(text)
            status, lines, fields, _record = run_step(
                root, "understand",
                experiment=(str(descriptor), overrides, arms),
                agent_executor=deposit(APPROACH))
            self.assertEqual(status, "FAIL", lines)
            self.assertEqual(fields["error"], "language-changed")
            self.assertEqual(entry_of(root, "understand")["state"],
                             "awaiting")
