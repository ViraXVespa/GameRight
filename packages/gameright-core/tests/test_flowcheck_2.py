from flowcheckkit import *  # noqa: F401,F403
import tempfile
import unittest
from pathlib import Path
from gameright.core import definitions, flowcheck, mcp
from gameright.core.registry import Context, Registry, load_registry
from flowcheckkit import LANGUAGES, SHIPPED, read, write_tree


class CoherenceTests(unittest.TestCase):
    def check(self, declaration: str, languages=LANGUAGES):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), declaration, languages)
            return read(root)

    def test_shipped_pipeline_is_coherent(self):
        found, detail = self.check(SHIPPED)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["state"], "coherent")
        self.assertEqual(found.fields["steps"], 4)
        plan = {e["step"]["name"]: e for e in detail["plan"]}
        self.assertEqual(plan["understand"]["sources"]["packet"], "gather")
        self.assertEqual(plan["prove"]["sources"]["diff"], "implement")

    def test_gather_off_records_packet_as_none(self):
        found, detail = self.check(SHIPPED.replace(
            "    impl: assembly\n", "    impl: assembly\n    enabled: false\n"
        ))
        self.assertEqual(found.status, "PASS", found.lines)
        plan = {e["step"]["name"]: e for e in detail["plan"]}
        self.assertTrue(plan["gather"]["skipped"])
        self.assertEqual(
            plan["understand"]["sources"]["packet"], "none (gather off)"
        )
        self.assertTrue(
            any("SKIPPED" in line and "gather" in line for line in found.lines),
            found.lines,
        )

    def test_understand_off_records_approach_as_none(self):
        found, detail = self.check(SHIPPED.replace(
            "    language: flow/understand\n",
            "    language: flow/understand\n    enabled: false\n",
        ))
        self.assertEqual(found.status, "PASS", found.lines)
        plan = {e["step"]["name"]: e for e in detail["plan"]}
        self.assertEqual(
            plan["implement"]["sources"]["approach"], "none (understand off)"
        )

    def test_implement_off_is_a_baseline_capture(self):
        found, detail = self.check(SHIPPED.replace(
            "    language: flow/implement\n",
            "    language: flow/implement\n    enabled: false\n",
        ))
        self.assertEqual(found.status, "PASS", found.lines)
        plan = {e["step"]["name"]: e for e in detail["plan"]}
        self.assertEqual(plan["prove"]["sources"]["diff"], "none (implement off)")

    def test_prove_off_passes_with_the_skip_named(self):
        found, _detail = self.check(SHIPPED.replace(
            "    impl: prove-cases\n",
            "    impl: prove-cases\n    enabled: false\n    why: baseline capture\n",
        ))
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["skipped"], 1)
        self.assertTrue(any("why: baseline capture" in line for line in found.lines))

    def test_control_arm_only_implement_enabled(self):
        text = SHIPPED.replace(
            "    impl: assembly\n", "    impl: assembly\n    enabled: false\n"
        ).replace(
            "    language: flow/understand\n",
            "    language: flow/understand\n    enabled: false\n",
        ).replace(
            "    impl: prove-cases\n", "    impl: prove-cases\n    enabled: false\n"
        )
        found, detail = self.check(text)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["enabled"], 1)

    def test_custom_step_needing_approach_with_understand_off_refuses(self):
        # The design's incoherent case (§1): a step outside the
        # shipped four holds no registered tolerance.
        text = SHIPPED.replace(
            "    language: flow/understand\n",
            "    language: flow/understand\n    enabled: false\n",
        ) + (
            "  review:\n    kind: agent\n    language: flow/triage\n"
            "    needs: [approach]\n    produces: [record]\n"
        )
        found, _detail = self.check(text)
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertTrue(
            any("'review'" in line and "'approach'" in line for line in found.lines),
            found.lines,
        )

    def test_seeded_approach_satisfies_the_custom_step(self):
        text = (
            "inputs: [approach]\n"
            "steps:\n"
            "  review:\n    kind: agent\n    language: flow/triage\n"
            "    needs: [approach]\n    produces: [record]\n"
        )
        found, detail = self.check(text)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(detail["plan"][0]["sources"]["approach"], "seed")

    def test_need_with_no_producer_refuses(self):
        text = (
            "steps:\n  review:\n    kind: agent\n    language: flow/triage\n"
            "    needs: [verdicts]\n    produces: [record]\n"
        )
        found, _detail = self.check(text)
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertTrue(any("no step produces" in line for line in found.lines), found.lines)

    def test_need_produced_only_later_refuses(self):
        text = (
            "steps:\n"
            "  review:\n    kind: agent\n    language: flow/triage\n"
            "    needs: [approach]\n    produces: [record]\n"
            "  understand:\n    kind: agent\n    language: flow/understand\n"
            "    needs: [task]\n    produces: [approach]\n"
        )
        found, _detail = self.check(text)
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertTrue(any("only later" in line for line in found.lines), found.lines)

    def test_duplicate_producer_refuses(self):
        text = (
            "steps:\n"
            "  a:\n    kind: command\n    run: x\n    produces: [record]\n"
            "  b:\n    kind: command\n    run: y\n    produces: [record]\n"
        )
        found, _detail = self.check(text)
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertTrue(any("two producers" in line for line in found.lines), found.lines)

    def test_project_step_routed_beside_the_harness_steps(self):
        text = SHIPPED + (
            "  pr-policy:\n    kind: command\n    owner: project\n"
            "    run: ./tools/pr-policy.sh\n"
            "    needs: [verdicts]\n    produces: [record]\n"
        )
        found, _detail = self.check(text)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["project"], 1)
        self.assertTrue(
            any("pr-policy" in line and "project step" in line for line in found.lines),
            found.lines,
        )


class SurfaceTests(unittest.TestCase):

    def test_flow_commands_are_read_classified(self):
        # The S1 posture was reads all the way down; S3's
        # gather executes a step and writes the run record,
        # so it classifies as write — the reads keep theirs.
        # S4's runners execute steps and write the record the
        # same way, so they classify as write beside it.
        # S5's prove runner executes the prove step — it
        # runs the tree's cases, writes their verdicts to
        # the ledger and the step's entry to the record —
        # a write the same way. The review runner executes
        # the review act and writes the record beside it.
        registry = load_registry()
        for command in registry.commands("flow"):
            if command.id in (
                "flow gather",
                "flow implement",
                "flow prove",
                "flow review",
                "flow understand",
            ):
                self.assertTrue(
                    mcp.command_writes(command, {}),
                    f"{command.id} must classify as write",
                )
            else:
                self.assertFalse(
                    mcp.command_writes(command, {}),
                    f"{command.id} must classify as read",
                )
