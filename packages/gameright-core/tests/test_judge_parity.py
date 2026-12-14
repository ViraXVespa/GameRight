"""Dispatch-path parity tests for the judging-installs gate
(issues #515, #533).

Both dispatch paths — the CLI and the MCP server — invoke handlers
through the one layer (judge.dispatch), so a gated verdict means
the same thing by either door. The pins: a fixture prove command
dispatched through cli.main and through the MCP server, with the
metadata seam fixtured both ways — the two payloads byte-identical,
the stamp present (exactly once) when a judge is named, the
refusal (and a handler that never ran) when none is.
"""
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from gameright.core import cli, judge, mcp
from gameright.core import registry as registry_module
from gameright.core.registry import Command, Registry


def _record(name, version="1.2.3", files=(), editable_root=None):
    return judge.DistRecord(
        name=name,
        version=version,
        files=frozenset(files),
        editable_root=editable_root,
    )


HANDLER_SOURCE = """
RAN = []

def handler(ctx):
    RAN.append(True)
    ctx.out.line("the check ran")
    return "PASS", {"checked": 1}
"""


def _fake_prove_provider():
    def register(registry: Registry) -> None:
        registry.register(
            Command(
                name="fixture-check",
                group="prove",
                help="A fixture check command.",
                handler="fake_checks:handler",
            )
        )

    return register


class DispatchParityTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        (self.root / "fake_checks.py").write_text(HANDLER_SOURCE, encoding="utf-8")
        sys.path.insert(0, str(self.root))
        self.addCleanup(lambda: sys.path.remove(str(self.root)))
        self.addCleanup(lambda: sys.modules.pop("fake_checks", None))

    def run_both(self, records):
        import fake_checks

        fake_checks.RAN.clear()
        with mock.patch.object(
            registry_module, "_provider_registrars",
            return_value=[_fake_prove_provider()],
        ), mock.patch.object(judge, "dist_records", return_value=records):
            stream = io.StringIO()
            cli_code = cli.main(
                ["prove", "fixture-check"], stream=stream, log_root=self.root
            )
            cli_text = stream.getvalue()
            registry = registry_module.load_registry()
            # The fixture command is unclassified in the ACCESS
            # table, so it counts as writing: serve with write on.
            server = mcp.Server(registry, write=True)
            line = json.dumps(
                {
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "tools/call",
                    "params": {
                        "name": "gameright_prove",
                        "arguments": {"op": "fixture-check"},
                    },
                }
            )
            reply = json.loads(server.handle(line))
        result = reply["result"]
        mcp_text = result["content"][0]["text"]
        mcp_code = 1 if result.get("isError") else 0
        return cli_code, cli_text, mcp_code, mcp_text, fake_checks.RAN

    def test_named_judge_payloads_are_byte_identical(self):
        records = [_record("gameright-fake", files={"fake_checks.py"})]
        cli_code, cli_text, mcp_code, mcp_text, ran = self.run_both(records)
        self.assertEqual(cli_code, 0, cli_text)
        self.assertEqual(mcp_code, 0, mcp_text)
        self.assertEqual(ran, [True, True])  # the handler ran by both doors
        self.assertEqual(cli_text, mcp_text)
        self.assertEqual(cli_text.count("judged_by="), 1)
        self.assertIn(
            "judged_by=gameright-fake judge_version=1.2.3 judge_via=installed",
            cli_text.splitlines()[-1],
        )

    def test_unnamed_judge_refuses_identically_by_both_doors(self):
        cli_code, cli_text, mcp_code, mcp_text, ran = self.run_both(records=[])
        self.assertEqual(cli_code, 1, cli_text)
        self.assertEqual(mcp_code, 1, mcp_text)
        self.assertEqual(ran, [])  # the handler never ran, either door
        self.assertEqual(cli_text, mcp_text)
        self.assertIn("error=judge-unnamed", cli_text.splitlines()[-1])


if __name__ == "__main__":
    unittest.main()
