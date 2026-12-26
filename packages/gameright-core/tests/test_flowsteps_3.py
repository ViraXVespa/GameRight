from flowstepskit import *  # noqa: F401,F403
import hashlib
import tempfile
import unittest
from pathlib import Path
from flowstepskit import AGENT, APPROACH, APPROACH_CAUSE_NAMED, APPROACH_CAUSE_OPEN, ASSEMBLY, BOTH_OFF, Capture, DIFF, GATHER_OFF, SEEDED_PACKET, SYMPTOM_PACKET, UNDERSTAND_OFF, deposit, entry_of, failing_builder, run_gather, run_step, write_tree


class InputResolutionTests(unittest.TestCase):
    def test_understand_before_the_gather_refuses_and_writes_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), ASSEMBLY)
            status, lines, fields, _record = run_step(root, "understand")
            self.assertEqual(status, "FAIL", lines)
            self.assertEqual(fields["error"], "input-not-standing")
            self.assertFalse((root / "flow-runs").exists())

    def test_an_awaiting_gather_blocks_understand(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), AGENT)
            status, _l, _f, _r = run_gather(root, packet_builder=None)
            self.assertEqual(status, "INFO")
            status, lines, fields, _record = run_step(root, "understand")
            self.assertEqual(status, "FAIL", lines)
            self.assertEqual(fields["error"], "input-not-standing")
            self.assertTrue(
                any("awaiting" in line for line in lines), lines)

    def test_a_failed_gather_blocks_understand(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), ASSEMBLY)
            status, _l, _f, _r = run_gather(
                root, packet_builder=failing_builder)
            self.assertEqual(status, "FAIL")
            status, lines, fields, _record = run_step(root, "understand")
            self.assertEqual(status, "FAIL", lines)
            self.assertEqual(fields["error"], "input-not-standing")
            self.assertTrue(
                any("failed" in line for line in lines), lines)

    def test_a_vanished_packet_records_a_failed_understand(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), ASSEMBLY)
            run_gather(root)
            (root / "flow-runs" / "run1" / "packet.md").unlink()
            status, _lines, _fields, _record = run_step(
                root, "understand", agent_executor=deposit(APPROACH))
            self.assertEqual(status, "FAIL")
            entry = entry_of(root, "understand")
            self.assertEqual(entry["state"], "failed")
            self.assertIn("does not stand in the tree", entry["detail"])

    def test_gather_off_gives_understand_the_recorded_absence(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), GATHER_OFF)
            status, _l, _f, _r = run_gather(root)
            self.assertEqual(status, "PASS")
            capture = Capture(APPROACH)
            status, lines, _fields, _record = run_step(
                root, "understand", agent_executor=capture)
            self.assertEqual(status, "PASS", lines)
            self.assertEqual(
                capture.assignment["inputs"]["packet"]["state"], "none")
            self.assertIsNone(
                capture.assignment["inputs"]["packet"]["text"])
            entry = entry_of(root, "understand")
            self.assertEqual(
                entry["inputs"]["packet"]["note"], "none (gather off)")

    def test_understand_off_gives_implement_the_packet_as_brief(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), UNDERSTAND_OFF)
            run_gather(root)
            status, _l, fields, _r = run_step(root, "understand")
            self.assertEqual(status, "PASS")
            self.assertEqual(fields["state"], "skipped")
            capture = Capture(DIFF)
            status, lines, _fields, _record = run_step(
                root, "implement", agent_executor=capture)
            self.assertEqual(status, "PASS", lines)
            inputs = capture.assignment["inputs"]
            self.assertEqual(inputs["approach"]["state"], "none")
            self.assertEqual(inputs["packet"]["state"], "stands")
            self.assertIn("Context packet", inputs["packet"]["text"])

    def test_both_off_gives_implement_the_task_alone(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), BOTH_OFF)
            run_gather(root)
            run_step(root, "understand")
            capture = Capture(DIFF)
            status, _lines, _fields, _record = run_step(
                root, "implement", agent_executor=capture)
            self.assertEqual(status, "PASS")
            inputs = capture.assignment["inputs"]
            self.assertEqual(inputs["approach"]["state"], "none")
            self.assertEqual(inputs["packet"]["state"], "none")

    def test_implement_before_understand_refuses(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), ASSEMBLY)
            run_gather(root)
            status, lines, fields, _record = run_step(root, "implement")
            self.assertEqual(status, "FAIL", lines)
            self.assertEqual(fields["error"], "input-not-standing")

    def test_a_seeded_packet_is_named_a_seed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), SEEDED_PACKET)
            status, _lines, fields, _record = run_step(root, "understand")
            self.assertEqual(status, "INFO", fields)
            entry = entry_of(root, "understand")
            self.assertEqual(
                entry["assignment"]["inputs"]["packet"]["state"], "seed")


class SymptomCauseFixtureTests(unittest.TestCase):
    """The §8 U fixtures: recorded sessions over a bare
    reproduction. The pins are the harness-side discipline:
    the language the assignment carries states the
    symptom/cause separation, the symptom reaches the
    session unaltered (the harness invents no cause on the
    way), and both honest approach forms complete the step
    and seal byte-exact."""

    def symptom_run(self, tmp: str) -> Path:
        root = write_tree(Path(tmp), AGENT)
        status, _l, _f, _r = run_gather(
            root, packet_builder=None,
            agent_executor=deposit(SYMPTOM_PACKET))
        self.assertEqual(status, "PASS")
        return root

    def test_the_assigned_language_carries_the_discipline(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self.symptom_run(tmp)
            run_step(root, "understand")
            text = entry_of(root, "understand")[
                "assignment"]["language_text"]
            self.assertIn("a reproduction is not evidence of its cause",
                          text)
            self.assertIn("instrumentation", text)

    def test_the_symptom_reaches_the_session_unaltered(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self.symptom_run(tmp)
            capture = Capture(APPROACH_CAUSE_NAMED)
            status, _l, _f, _r = run_step(
                root, "understand", agent_executor=capture)
            self.assertEqual(status, "PASS")
            self.assertEqual(
                capture.assignment["inputs"]["packet"]["text"],
                SYMPTOM_PACKET)

    def test_an_approach_naming_an_instrumented_cause_seals(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self.symptom_run(tmp)
            status, _l, fields, _r = run_step(
                root, "understand",
                agent_executor=deposit(APPROACH_CAUSE_NAMED))
            self.assertEqual(status, "PASS")
            self.assertEqual(
                fields["sha256"],
                hashlib.sha256(
                    APPROACH_CAUSE_NAMED.encode("utf-8")).hexdigest())

    def test_an_approach_reporting_the_cause_open_seals(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self.symptom_run(tmp)
            status, _l, fields, _r = run_step(
                root, "understand",
                agent_executor=deposit(APPROACH_CAUSE_OPEN))
            self.assertEqual(status, "PASS")
            entry = entry_of(root, "understand")
            self.assertEqual(entry["state"], "done")
            self.assertIn("instrumentation",
                          (root / "flow-runs" / "run1"
                           / "approach.md").read_text(encoding="utf-8"))
