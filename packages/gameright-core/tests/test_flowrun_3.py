from flowrunkit import *  # noqa: F401,F403
import io
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from gameright.core import cli, definitions, flowcheck, flowrun, mcp
from gameright.core.contract import Reporter
from gameright.core.flowcheck import parse_experiment, parse_experiment_arms, read_flow
from gameright.core.flowrun import assemble_packet, derive_targets, execute_gather
from gameright.core.registry import Context, Registry, load_registry
from flowrunkit import AGENT, ASSEMBLY, NOW, TASK, fake_builder, gather_entry, write_tree


class ArmSelectionTests(unittest.TestCase):
    def read(self, root: Path, experiment):
        return read_flow(root / "design" / "flow.yaml", root, NOW, experiment)

    def test_an_arms_only_descriptor_parses(self):
        overrides, problems = parse_experiment("arms:\n  gather: agent\n")
        self.assertEqual(problems, [])
        self.assertEqual(overrides, {})
        arms, arm_problems = parse_experiment_arms("arms:\n  gather: agent\n")
        self.assertEqual(arm_problems, [])
        self.assertEqual(arms, {"gather": "agent"})

    def test_the_descriptor_flips_the_declaration_to_the_agent_arm(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), ASSEMBLY)
            found, detail = self.read(root, ("exp.yaml", {}, {"gather": "agent"}))
            self.assertEqual(found.status, "PASS", found.lines)
            self.assertEqual(found.fields["arms"], 1)
            gather = detail["steps"][0]
            self.assertEqual(gather["kind"], "agent")
            self.assertEqual(gather["language"], "flow-gather-agent")
            status, lines, fields, _r = execute_gather(
                root,
                root / "design" / "flow.yaml",
                task=TASK,
                run_id="run1",
                moment=NOW,
                experiment=("exp.yaml", {}, {"gather": "agent"}),
            )
            self.assertEqual(status, "INFO", lines)
            self.assertEqual(fields["arm"], "agent")

    def test_the_descriptor_flips_the_declaration_to_the_assembly_arm(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), AGENT)
            status, lines, fields, _r = execute_gather(
                root,
                root / "design" / "flow.yaml",
                task=TASK,
                run_id="run1",
                moment=NOW,
                experiment=("exp.yaml", {}, {"gather": "assembly"}),
                packet_builder=fake_builder,
            )
            self.assertEqual(status, "PASS", lines)
            self.assertEqual(fields["arm"], "assembly")
            self.assertEqual(gather_entry(root)["kind"], "harness")

    def test_the_stretch_arm_is_refused_by_name(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), ASSEMBLY)
            found, _detail = self.read(root, ("exp.yaml", {}, {"gather": "pick"}))
            self.assertEqual(found.status, "FAIL", found.lines)
            joined = "\n".join(found.lines)
            self.assertIn("stretch item", joined)
            self.assertIn("pick", joined)

    def test_arms_on_another_step_are_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), ASSEMBLY)
            found, _detail = self.read(
                root, ("exp.yaml", {}, {"understand": "agent"})
            )
            self.assertEqual(found.status, "FAIL", found.lines)
            self.assertIn("arms belong to the gather step", "\n".join(found.lines))

    def test_an_unknown_arm_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), ASSEMBLY)
            found, _detail = self.read(root, ("exp.yaml", {}, {"gather": "magic"}))
            self.assertEqual(found.status, "FAIL", found.lines)
            self.assertIn("not a G arm", "\n".join(found.lines))

    def test_a_variant_rides_the_flipped_language(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), ASSEMBLY)
            found, detail = self.read(
                root,
                ("exp.yaml", {"gather": "terse"}, {"gather": "agent"}),
            )
            self.assertEqual(found.status, "PASS", found.lines)
            self.assertEqual(
                flowcheck.language_ref(detail["steps"][0]),
                "flow-gather-agent-terse",
            )

    def test_a_steps_own_language_stands_under_a_flip(self):
        custom = AGENT.replace(
            "language: flow-gather-agent", "language: flow/triage"
        )
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), custom)
            language = root / "design" / "flow" / "triage.md"
            language.parent.mkdir(parents=True, exist_ok=True)
            language.write_text("# Triage gather\n", encoding="utf-8")
            found, detail = self.read(
                root, ("exp.yaml", {}, {"gather": "assembly"})
            )
            self.assertEqual(found.status, "PASS", found.lines)
            self.assertTrue(
                any("the step's own language" in line for line in found.lines),
                found.lines,
            )
            self.assertEqual(detail["steps"][0]["language"], "flow/triage")
            self.assertEqual(detail["steps"][0]["kind"], "harness")


class HandlerTests(unittest.TestCase):
    def run_handler(self, root: Path, **arg_overrides):
        registry = Registry()
        definitions.register(registry)
        out = Reporter(io.StringIO())
        args = SimpleNamespace(
            root=str(root),
            config="",
            experiment="",
            task=TASK,
            task_file="",
            run="run1",
            packet="",
        )
        for key, value in arg_overrides.items():
            setattr(args, key, value)
        ctx = Context(registry.get("flow", "gather"), args, out, registry)
        status, fields = flowrun.flow_gather(ctx)
        return status, fields, "\n".join(out.buffered)

    def test_the_handler_prepares_an_agent_gather(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), AGENT)
            status, fields, out = self.run_handler(root)
            self.assertEqual(status, "INFO", out)
            self.assertEqual(fields["state"], "awaiting")
            self.assertIn("awaiting", out)

    def test_the_handler_completes_an_agent_gather_by_deposit(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), AGENT)
            status, _fields, _out = self.run_handler(root)
            self.assertEqual(status, "INFO")
            packet_file = Path(tmp) / "session-packet.md"
            packet_file.write_text("# Gather packet\n", encoding="utf-8")
            status, fields, out = self.run_handler(
                root, task="", packet=str(packet_file)
            )
            self.assertEqual(status, "PASS", out)
            self.assertEqual(fields["state"], "done")

    def test_the_handler_refuses_a_missing_deposit(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), AGENT)
            status, fields, out = self.run_handler(
                root, packet=str(Path(tmp) / "no-such-packet.md")
            )
            self.assertEqual(status, "FAIL", out)
            self.assertEqual(gather_entry(root)["state"], "failed")

    def test_the_handler_refuses_without_a_task(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), ASSEMBLY)
            status, fields, out = self.run_handler(root, task="", run="")
            self.assertEqual(status, "FAIL", out)
            self.assertEqual(fields["error"], "no-task")

    def test_the_handler_refuses_with_no_declaration(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            status, fields, out = self.run_handler(root)
            self.assertEqual(status, "FAIL", out)
            self.assertEqual(fields["error"], "no-declaration")

    def test_flow_gather_is_a_write_for_mcp(self):
        registry = Registry()
        definitions.register(registry)
        command = registry.get("flow", "gather")
        self.assertTrue(mcp.command_writes(command, {}))

    def test_the_command_dispatches_through_the_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp) / "tree", AGENT)
            stream = io.StringIO()
            code = cli.main(
                [
                    "flow", "gather",
                    "--root", str(root),
                    "--task", TASK,
                    "--run", "run1",
                ],
                stream=stream,
                log_root=Path(tmp) / "logs",
            )
            output = stream.getvalue()
            self.assertEqual(code, 0, output)
            self.assertIn("awaiting", output)
            self.assertIn("RESULT", output)


if __name__ == "__main__":
    unittest.main()
