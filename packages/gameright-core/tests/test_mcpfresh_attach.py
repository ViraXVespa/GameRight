"""Attach a stale serve and read the setup or walk act (issue #1665).

The serve is a process this test starts over a temp checkout. It is
not a house serve, and it does not fetch.
"""

from __future__ import annotations

import subprocess
import sys
import unittest
from argparse import Namespace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.core import __version__, mcpfresh, mcpfreshcmd
from gameright.core.registry import Context, load_registry
from test_mcpfresh import FreshnessTests

_SERVER = """\
import sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
checkout = Path(sys.argv[2])
from gameright.core import mcpfresh
from gameright.core.mcp import serve
from gameright.core.registry import load_registry
mcpfresh.serve_checkout = lambda: checkout
raise SystemExit(serve(load_registry()))
"""

_OLD = """\
import json, sys
for line in sys.stdin:
    line = line.strip()
    if not line:
        continue
    msg = json.loads(line)
    if "id" not in msg:
        continue
    if msg.get("method") == "tools/call":
        info = {"name": "gameright", "version": "0.3.2", "surface": "roots-actions", "roots": []}
        result = {"content": [{"type": "text", "text": json.dumps(info)}]}
    else:
        result = {"protocolVersion": "2024-11-05", "capabilities": {},
                  "serverInfo": {"name": "gameright", "version": "0.3.2"}}
    sys.stdout.write(json.dumps({"jsonrpc": "2.0", "id": msg["id"], "result": result}) + "\\n")
    sys.stdout.flush()
"""


class _Out:
    def __init__(self) -> None:
        self.lines: list[str] = []

    def line(self, text: str = "") -> None:
        self.lines.append(str(text))

    def extend(self, lines) -> None:
        for text in lines:
            self.line(text)


def _quote(arg: str) -> str:
    return '"' + arg.replace('"', '\\"') + '"'


class AttachTests(FreshnessTests):
    def _command(self, form, server, root, refresh=False):
        registry = load_registry()
        out = _Out()
        ctx = Context(
            registry.get("doc", "mcp-fresh"),
            Namespace(form=form, refresh=refresh, server=server, root=str(root)),
            out, registry,
        )
        return (*mcpfreshcmd.mcp_fresh(ctx), out.lines)

    def _serve(self, checkout: Path) -> str:
        script = Path(self.tmp.name) / f"serve-{self.n}.py"
        script.write_text(_SERVER, encoding="utf-8", newline="\n")
        src = str(Path(mcpfresh.__file__).resolve().parents[2])
        argv = [sys.executable, str(script), src, str(checkout)]
        return " ".join(_quote(part) for part in argv)

    def test_attached_setup_and_walk_refuse_without_moving_head(self) -> None:
        root = self._repo("stale")
        before = self._head(root)
        server = self._serve(root)
        for form in ("setup", "walk"):
            status, fields, lines = self._command(form, server, root)
            self.assertEqual(status, "FAIL", lines)
            self.assertEqual(lines[0], f"{form}: refused")
            self.assertEqual(fields["stale"], "true")
            self.assertEqual(fields["behind"], 1)
            self.assertEqual(fields["proceed"], "false")
            self.assertEqual(fields["version"], __version__)
            self.assertIn("behind 1", lines[1])
        self.assertEqual(self._head(root), before)

    def test_attached_setup_refresh_names_the_refresh(self) -> None:
        root = self._repo("stale")
        before = self._head(root)
        status, fields, lines = self._command("setup", self._serve(root), root, refresh=True)
        self.assertEqual(status, "INFO", lines)
        self.assertEqual(lines[0], "setup: refreshed")
        self.assertEqual(fields["act"], "refreshed")
        self.assertEqual(fields["proceed"], "false")
        self.assertIn("still carries", "\n".join(lines))
        self.assertNotEqual(self._head(root), before)
        origin = subprocess.check_output(
            ["git", "-C", str(root), "rev-parse", "origin/main"], text=True
        ).strip()
        self.assertEqual(self._head(root), origin)

    def test_a_version_without_a_distance_is_refused(self) -> None:
        script = Path(self.tmp.name) / "old.py"
        script.write_text(_OLD, encoding="utf-8", newline="\n")
        server = " ".join(_quote(part) for part in (sys.executable, str(script)))
        status, fields, lines = self._command("setup", server, Path(self.tmp.name))
        self.assertEqual(status, "FAIL", lines)
        self.assertEqual(lines[0], "setup: refused")
        self.assertEqual(fields["stale"], "unread")
        self.assertEqual(fields["proceed"], "false")
        self.assertIn("distance", "\n".join(lines))


if __name__ == "__main__":
    unittest.main()
