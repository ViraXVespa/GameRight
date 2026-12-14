"""Roadmap-check judging-install tests (issue #515).

The roadmap check is the wrapper-consumed verdict — DepthDriver's
tools/roadmap_check.py locates an install and gates on it — so its
handler applies the judging-installs gate for the check action: a
named install's identity rides the verdict's fields, and code no
installed distribution carries refuses before the check runs. The
other actions are not verdicts and stay ungated. Because the stamp
is the handler's own, the shared dispatch gate (which binds only
the prove group) must never add a second one: the parity pin below
holds both dispatch paths to exactly one stamp (issue #533).
"""
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from gameright.core import cli, contract, judge, mcp
from gameright.core.registry import Command, Registry, load_registry
from gameright.doc import roadmap as roadmap_module
from gameright.doc.roadmap import build_roadmap, roadmap

COMMAND = Command(
    name="roadmap",
    group="doc",
    help="",
    handler="gameright.doc.roadmap:roadmap",
)


def _ctx(root: Path, action: str):
    args = SimpleNamespace(action=action, root=str(root))
    out = contract.Reporter(io.StringIO())
    return SimpleNamespace(
        command=COMMAND, args=args, out=out, registry=Registry()
    )


class RoadmapJudgeTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)

    def test_check_verdict_names_the_real_install(self):
        # This suite runs inside an install of the tree's packages,
        # so the real metadata names gameright-doc as the judge.
        if not any(r.name == "gameright-doc" for r in judge.dist_records()):
            self.skipTest("gameright-doc is not installed in this environment")
        build_roadmap(self.root, "init", {})
        status, fields = roadmap(_ctx(self.root, "check"))
        self.assertNotEqual(fields.get("error"), "judge-unnamed")
        self.assertEqual(fields.get("judged_by"), "gameright-doc")
        self.assertIn("judge_version", fields)
        self.assertIn("judge_via", fields)

    def test_check_refuses_when_no_install_names_the_code(self):
        with mock.patch.object(
            roadmap_module._judge, "judge_for", return_value=None
        ):
            status, fields = roadmap(_ctx(self.root, "check"))
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields.get("error"), "judge-unnamed")
        self.assertEqual(fields.get("action"), "check")

    def test_other_actions_are_not_gated(self):
        with mock.patch.object(
            roadmap_module._judge, "judge_for", return_value=None
        ):
            status, fields = roadmap(_ctx(self.root, "list"))
        self.assertNotEqual(fields.get("error"), "judge-unnamed")
        self.assertNotIn("judged_by", fields)


class RoadmapDispatchParityTests(unittest.TestCase):
    """The roadmap check stamps in-handler, so the dispatch gate
    must never stamp it a second time (issue #533): through both
    dispatch paths — the CLI and the MCP server — the verdict is
    byte-identical and carries judged_by exactly once."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        if not any(r.name == "gameright-doc" for r in judge.dist_records()):
            self.skipTest("gameright-doc is not installed in this environment")
        build_roadmap(self.root, "init", {})

    def test_check_stamped_exactly_once_by_either_door(self):
        stream = io.StringIO()
        cli_code = cli.main(
            ["doc", "roadmap", "check", "--root", str(self.root)],
            stream=stream,
            log_root=self.root,
        )
        cli_text = stream.getvalue()
        server = mcp.Server(load_registry())
        line = json.dumps(
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "tools/call",
                "params": {
                    "name": "gameright_doc",
                    "arguments": {
                        "op": "roadmap",
                        "action": "check",
                        "root": str(self.root),
                    },
                },
            }
        )
        result = json.loads(server.handle(line))["result"]
        mcp_text = result["content"][0]["text"]
        self.assertEqual(cli_code, 0, cli_text)
        self.assertNotIn("isError", result, mcp_text)
        self.assertEqual(cli_text, mcp_text)
        for text in (cli_text, mcp_text):
            self.assertEqual(text.count("judged_by="), 1, text)
            self.assertIn("judged_by=gameright-doc", text)


if __name__ == "__main__":
    unittest.main()
