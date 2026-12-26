from flowrunkit import *  # noqa: F401,F403
import hashlib
import tempfile
import unittest
from pathlib import Path
from unittest import mock
from gameright.core import cli, definitions, flowcheck, flowrun, mcp
from gameright.core.flowrun import assemble_packet, derive_targets, execute_gather
from flowrunkit import ASSEMBLY, GATHER_COMMAND, GATHER_OFF, NO_GATHER, TASK, fake_builder, gather_entry, run_gather, write_tree


class DeriveTargetsTests(unittest.TestCase):
    def derive(self, task: str, **kwargs):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), None, **kwargs)
            return derive_targets(root, task)

    def test_an_area_named_in_the_task_is_the_target(self):
        targets = self.derive(TASK)
        self.assertEqual(targets, [("receipts gate", "code-map area")])

    def test_an_area_matched_by_its_words_not_its_phrase(self):
        # The task names the area's words out of order: the
        # declared name is the target, where a keyword gather
        # over the task text would chase scattered words.
        targets = self.derive("the gate for receipts lost its watermark")
        self.assertEqual(targets, [("receipts gate", "code-map area")])

    def test_a_route_named_in_the_task_is_a_target(self):
        targets = self.derive("route the prove cases door properly")
        self.assertIn(("prove", "route"), targets)

    def test_no_declared_name_matched_falls_back_to_the_task(self):
        targets = self.derive("polish the onboarding copy")
        self.assertEqual(
            targets, [("polish the onboarding copy", "the task text itself")]
        )

    def test_targets_are_capped_in_declaration_order(self):
        codemap = "# Code map\n\n| System | Files |\n| --- | --- |\n" + "".join(
            f"| {word} — the {word} system | `src/{word}.py` |\n"
            for word in ("alpha", "beta", "gamma", "delta", "epsilon", "zeta")
        )
        targets = self.derive(
            "alpha beta gamma delta epsilon zeta", codemap=codemap, routes=None
        )
        self.assertEqual(len(targets), flowrun.MAX_TARGETS)
        self.assertEqual(targets[0][0], "alpha")
        self.assertEqual(targets[-1][0], "epsilon")


class AssemblePacketTests(unittest.TestCase):
    def assemble(self, task: str = TASK, builder=fake_builder):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), None)
            return assemble_packet(root, task, None, builder)

    def test_deterministic_over_the_same_tree_and_task(self):
        first, _t, _m, problem = self.assemble()
        second, _t, _m, _p = self.assemble()
        self.assertEqual(problem, "")
        self.assertEqual(first, second)

    def test_the_packet_names_its_targets_and_missing_sources(self):
        text, targets, missing, problem = self.assemble()
        self.assertEqual(problem, "")
        self.assertEqual(targets, [("receipts gate", "code-map area")])
        self.assertIn("targets: receipts gate (code-map area)", text)
        self.assertIn("sources missing: README.md", text)
        self.assertIn("# Context packet: receipts gate", text)

    def test_a_failing_builder_is_a_problem_naming_the_target(self):
        def broken(root, target, registry):
            raise RuntimeError("kaput")

        _text, _t, _m, problem = self.assemble(builder=broken)
        self.assertIn("receipts gate", problem)
        self.assertIn("kaput", problem)

    def test_a_missing_builder_is_a_problem_naming_the_toolset(self):
        with mock.patch.object(flowrun.flow_runs_rel, "_look_builder", return_value=None):
            _text, _t, _m, problem = self.assemble(builder=None)
        self.assertIn("gameright-look", problem)


class AssemblyRunTests(unittest.TestCase):
    def test_the_run_writes_the_packet_and_the_record(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), ASSEMBLY)
            status, lines, fields, _record = run_gather(root, ASSEMBLY)
            self.assertEqual(status, "PASS", lines)
            self.assertEqual(fields["state"], "done")
            self.assertEqual(fields["arm"], "assembly")
            packet_path = root / "flow-runs" / "run1" / "packet.md"
            data = packet_path.read_bytes()
            self.assertEqual(fields["sha256"], hashlib.sha256(data).hexdigest())
            entry = gather_entry(root)
            self.assertEqual(entry["state"], "done")
            self.assertEqual(entry["arm"], "assembly")
            self.assertEqual(entry["targets"], ["receipts gate"])
            self.assertEqual(
                entry["artefacts"]["packet"]["sha256"],
                hashlib.sha256(data).hexdigest(),
            )

    def test_two_runs_over_one_tree_assemble_identical_packets(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), ASSEMBLY)
            first_status, _l, first_fields, _r = run_gather(root, ASSEMBLY)
            second_status, _l, second_fields, _r = run_gather(
                root, ASSEMBLY, run_id="run2"
            )
            self.assertEqual(first_status, "PASS")
            self.assertEqual(second_status, "PASS")
            self.assertEqual(first_fields["sha256"], second_fields["sha256"])

    def test_a_missing_builder_records_a_failed_step(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), ASSEMBLY)
            with mock.patch.object(flowrun.flow_runs_rel, "_look_builder", return_value=None):
                status, lines, fields, _r = run_gather(
                    root, ASSEMBLY, packet_builder=None
                )
            self.assertEqual(status, "FAIL", lines)
            self.assertEqual(fields["state"], "failed")
            entry = gather_entry(root)
            self.assertEqual(entry["state"], "failed")
            self.assertIn("gameright-look", entry["detail"])
            self.assertFalse(
                (root / "flow-runs" / "run1" / "packet.md").exists()
            )


class SkipAndRefusalTests(unittest.TestCase):
    def test_a_disabled_gather_is_a_recorded_skip_with_its_why(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), GATHER_OFF)
            status, lines, fields, _r = run_gather(root, GATHER_OFF)
            self.assertEqual(status, "PASS", lines)
            self.assertEqual(fields["state"], "skipped")
            entry = gather_entry(root)
            self.assertEqual(entry["state"], "skipped")
            self.assertIn("no-gather control arm", entry["detail"])
            self.assertFalse(
                (root / "flow-runs" / "run1" / "packet.md").exists()
            )

    def test_a_gather_with_no_core_arm_is_refused_and_writes_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), GATHER_COMMAND)
            status, lines, fields, record = run_gather(root, GATHER_COMMAND)
            self.assertEqual(status, "FAIL", lines)
            self.assertEqual(fields["error"], "no-g-arm")
            self.assertIsNone(record)
            self.assertFalse((root / "flow-runs").exists())

    def test_no_gather_step_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), NO_GATHER)
            status, lines, fields, _r = run_gather(root, NO_GATHER)
            self.assertEqual(status, "FAIL", lines)
            self.assertEqual(fields["error"], "no-gather-step")

    def test_a_defective_declaration_runs_nothing(self):
        broken = ASSEMBLY.replace("kind: harness", "kind: wizard")
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), broken)
            status, lines, fields, _r = run_gather(root, broken)
            self.assertEqual(status, "FAIL", lines)
            self.assertEqual(fields["error"], "defective-declaration")
            self.assertFalse((root / "flow-runs").exists())

    def test_a_bad_run_id_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), ASSEMBLY)
            status, lines, fields, _r = run_gather(
                root, ASSEMBLY, run_id="../escape"
            )
            self.assertEqual(status, "FAIL", lines)
            self.assertEqual(fields["error"], "bad-run-id")
