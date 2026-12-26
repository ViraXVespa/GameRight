from flowstepskit import *  # noqa: F401,F403
import io
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from gameright.core import cli, definitions, flowrun, flowsteps, mcp
from gameright.core.contract import Reporter
from gameright.core.registry import Context, Registry
from flowstepskit import APPROACH, ASSEMBLY, DIFF, TASK, entry_of, run_gather, write_tree


class HandlerTests(unittest.TestCase):
    def run_handler(self, root: Path, step: str, **arg_overrides):
        registry = Registry()
        definitions.register(registry)
        out = Reporter(io.StringIO())
        args = SimpleNamespace(
            root=str(root), config="", experiment="", task=TASK,
            task_file="", run="run1", approach="", diff="",
        )
        for key, value in arg_overrides.items():
            setattr(args, key, value)
        handler = (flowsteps.flow_understand if step == "understand"
                   else flowsteps.flow_implement)
        ctx = Context(registry.get("flow", step), args, out, registry)
        status, fields = handler(ctx)
        return status, fields, "\n".join(out.buffered)

    def gathered(self, tmp: str) -> Path:
        root = write_tree(Path(tmp), ASSEMBLY)
        run_gather(root)
        return root

    def test_the_handler_prepares_an_understand(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self.gathered(tmp)
            status, fields, out = self.run_handler(root, "understand")
            self.assertEqual(status, "INFO", out)
            self.assertEqual(fields["state"], "awaiting")

    def test_the_handler_completes_the_chain_by_deposits(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self.gathered(tmp)
            self.run_handler(root, "understand")
            approach_file = Path(tmp) / "session-approach.md"
            approach_file.write_text(APPROACH, encoding="utf-8", newline="\n")
            status, fields, out = self.run_handler(
                root, "understand", task="",
                approach=str(approach_file))
            self.assertEqual(status, "PASS", out)
            self.run_handler(root, "implement")
            diff_file = Path(tmp) / "session-change.patch"
            diff_file.write_text(DIFF, encoding="utf-8", newline="\n")
            status, fields, out = self.run_handler(
                root, "implement", task="", diff=str(diff_file))
            self.assertEqual(status, "PASS", out)
            self.assertEqual(fields["state"], "done")

    def test_the_handler_refuses_a_missing_deposit(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self.gathered(tmp)
            status, fields, out = self.run_handler(
                root, "understand",
                approach=str(Path(tmp) / "no-such-approach.md"))
            self.assertEqual(status, "FAIL", out)
            self.assertEqual(entry_of(root, "understand")["state"],
                             "failed")

    def test_the_handler_refuses_without_a_task(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), ASSEMBLY)
            status, fields, out = self.run_handler(
                root, "understand", task="", run="")
            self.assertEqual(status, "FAIL", out)
            self.assertEqual(fields["error"], "no-task")

    def test_the_handler_refuses_with_no_declaration(self):
        with tempfile.TemporaryDirectory() as tmp:
            status, fields, out = self.run_handler(
                Path(tmp), "understand")
            self.assertEqual(status, "FAIL", out)
            self.assertEqual(fields["error"], "no-declaration")

    def test_the_step_commands_are_writes_for_mcp(self):
        registry = Registry()
        definitions.register(registry)
        for name in ("understand", "implement"):
            command = registry.get("flow", name)
            self.assertTrue(mcp.command_writes(command, {}), name)

    def test_the_command_dispatches_through_the_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp) / "tree", ASSEMBLY)
            run_gather(root)
            stream = io.StringIO()
            code = cli.main(
                ["flow", "understand",
                 "--root", str(root),
                 "--task", TASK,
                 "--run", "run1"],
                stream=stream,
                log_root=Path(tmp) / "logs",
            )
            output = stream.getvalue()
            self.assertEqual(code, 0, output)
            self.assertIn("awaiting", output)
            self.assertIn("RESULT", output)


if __name__ == "__main__":
    unittest.main()
