from flowrunkit import *  # noqa: F401,F403
import tempfile
import unittest
from pathlib import Path
from gameright.core.flowrun import assemble_packet, derive_targets, execute_gather
from flowrunkit import AGENT, ASSEMBLY, NOW, gather_entry, run_gather, write_tree


class AgentRunTests(unittest.TestCase):
    def test_prepare_records_the_assignment_and_awaits(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), AGENT)
            status, lines, fields, _r = run_gather(root, AGENT)
            self.assertEqual(status, "INFO", lines)
            self.assertEqual(fields["state"], "awaiting")
            entry = gather_entry(root)
            self.assertEqual(entry["state"], "awaiting")
            self.assertEqual(entry["arm"], "agent")
            assignment = entry["assignment"]
            self.assertEqual(assignment["language"], "flow-gather-agent")
            self.assertIn("Gather — agent", assignment["language_text"])
            self.assertEqual(
                assignment["artefact"], "flow-runs/run1/packet.md"
            )
            self.assertFalse(
                (root / "flow-runs" / "run1" / "packet.md").exists()
            )

    def test_a_stub_session_depositing_a_packet_seals_the_step(self):
        def session(assignment):
            assignment["artefact_path"].write_text(
                "# Gather packet\n\nThe gathered context.\n", encoding="utf-8"
            )

        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), AGENT)
            status, lines, fields, _r = run_gather(
                root, AGENT, agent_executor=session
            )
            self.assertEqual(status, "PASS", lines)
            self.assertEqual(fields["state"], "done")
            entry = gather_entry(root)
            self.assertEqual(entry["state"], "done")
            self.assertEqual(
                entry["artefacts"]["packet"]["sha256"], fields["sha256"]
            )

    def test_a_stub_session_depositing_nothing_records_a_failed_step(self):
        def session(assignment):
            return None

        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), AGENT)
            status, lines, fields, _r = run_gather(
                root, AGENT, agent_executor=session
            )
            self.assertEqual(status, "FAIL", lines)
            entry = gather_entry(root)
            self.assertEqual(entry["state"], "failed")
            self.assertIn("produced no packet artefact", entry["detail"])

    def test_an_empty_packet_records_a_failed_step(self):
        def session(assignment):
            assignment["artefact_path"].write_text("", encoding="utf-8")

        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), AGENT)
            status, _lines, _fields, _r = run_gather(
                root, AGENT, agent_executor=session
            )
            self.assertEqual(status, "FAIL")
            self.assertIn("is empty", gather_entry(root)["detail"])

    def test_a_raising_session_records_a_failed_step_with_its_words(self):
        def session(assignment):
            raise RuntimeError("the session lost its context")

        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), AGENT)
            status, _lines, _fields, _r = run_gather(
                root, AGENT, agent_executor=session
            )
            self.assertEqual(status, "FAIL")
            self.assertIn(
                "the session lost its context", gather_entry(root)["detail"]
            )

    def test_an_awaiting_run_is_completed_by_its_id(self):
        def session(assignment):
            assignment["artefact_path"].write_text(
                "# Gather packet\n", encoding="utf-8"
            )

        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), AGENT)
            status, _l, _f, _r = run_gather(root, AGENT)
            self.assertEqual(status, "INFO")
            status, lines, fields, _r = run_gather(
                root, AGENT, agent_executor=session
            )
            self.assertEqual(status, "PASS", lines)
            self.assertEqual(gather_entry(root)["state"], "done")

    def test_a_terminal_step_is_not_rerun_under_the_same_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), ASSEMBLY)
            status, _l, _f, _r = run_gather(root, ASSEMBLY)
            self.assertEqual(status, "PASS")
            status, lines, fields, _r = run_gather(root, ASSEMBLY)
            self.assertEqual(status, "FAIL", lines)
            self.assertEqual(fields["error"], "already-recorded")

    def test_a_task_mismatch_on_continuation_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), AGENT)
            status, _l, _f, _r = run_gather(root, AGENT)
            self.assertEqual(status, "INFO")
            status, lines, fields, _r = execute_gather(
                root,
                root / "design" / "flow.yaml",
                task="a different task entirely",
                run_id="run1",
                moment=NOW,
            )
            self.assertEqual(status, "FAIL", lines)
            self.assertEqual(fields["error"], "task-mismatch")
