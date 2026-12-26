from flowreviewkit import *  # noqa: F401,F403
import io
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from gameright.core import cli, definitions, flowreview, mcp
from gameright.core.contract import Reporter
from gameright.core.registry import Context, Registry
from flowreviewkit import APPROVE, built_tree, review_of


class SurfaceTests(unittest.TestCase):
    def run_handler(self, root: Path, **arg_overrides):
        registry = Registry()
        definitions.register(registry)
        out = Reporter(io.StringIO())
        args = SimpleNamespace(
            root=str(root), task="", task_file="", run="run1",
            builder="local-builder", verdict="",
        )
        for key, value in arg_overrides.items():
            setattr(args, key, value)
        ctx = Context(registry.get("flow", "review"), args, out, registry)
        status, fields = flowreview.flow_review(ctx)
        return status, fields, "\n".join(out.buffered)

    def test_the_handler_seats_and_completes_by_deposit(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = built_tree(tmp)
            status, fields, out = self.run_handler(root)
            self.assertEqual(status, "INFO", out)
            self.assertEqual(fields["state"], "awaiting")
            verdict_file = Path(tmp) / "session-review.md"
            verdict_file.write_text(APPROVE, encoding="utf-8", newline="\n")
            status, fields, out = self.run_handler(
                root, builder="", verdict=str(verdict_file))
            self.assertEqual(status, "PASS", out)
            self.assertEqual(fields["verdict"], "approved")
            self.assertEqual(review_of(root)["state"], "done")

    def test_the_handler_refuses_without_a_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = built_tree(tmp)
            status, fields, out = self.run_handler(root, run="")
            self.assertEqual(status, "FAIL", out)
            self.assertEqual(fields["error"], "no-run")

    def test_the_review_command_is_a_write_for_mcp(self):
        registry = Registry()
        definitions.register(registry)
        command = registry.get("flow", "review")
        self.assertTrue(mcp.command_writes(command, {}))
        self.assertEqual(mcp.ACCESS["flow review"], "write")

    def test_the_command_dispatches_through_the_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = built_tree(tmp)
            stream = io.StringIO()
            code = cli.main(
                ["flow", "review",
                 "--root", str(root),
                 "--run", "run1",
                 "--builder", "local-builder"],
                stream=stream,
                log_root=Path(tmp) / "logs",
            )
            output = stream.getvalue()
            self.assertEqual(code, 0, output)
            self.assertIn("awaiting", output)
            self.assertIn("RESULT", output)


if __name__ == "__main__":
    unittest.main()
