"""A stale MCP serve is read, then the setup or walk refuses or refreshes.

The serve is a process this test starts. It is not a house serve.
The checkout it reports is a temp git repo one commit behind
``origin/main``. Nothing here fetches, and nothing prints a token.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.core import __version__, mcp, mcpfresh
from gameright.core.registry import load_registry


def _call_tool(server, name, arguments):
    line = json.dumps({
        "jsonrpc": "2.0", "id": 1, "method": "tools/call",
        "params": {"name": name, "arguments": arguments},
    })
    reply = json.loads(server.handle(line))
    return json.loads(reply["result"]["content"][0]["text"])


class FreshnessTests(unittest.TestCase):
    def setUp(self) -> None:
        self._env = {k: os.environ.pop(k) for k in list(os.environ) if k.startswith("GIT_")}
        self._prior = mcpfresh.serve_checkout
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.addCleanup(self._restore)
        self.hooks = Path(self.tmp.name) / "no-hooks"
        self.hooks.mkdir()
        self.n = 0

    def _restore(self) -> None:
        mcpfresh.serve_checkout = self._prior
        os.environ.update(self._env)

    def _git(self, root: Path, *args: str) -> None:
        subprocess.run(
            ["git", "-C", str(root),
             "-c", "user.name=Specimen",
             "-c", "user.email=specimen@example.com",
             "-c", "commit.gpgsign=false",
             "-c", f"core.hooksPath={self.hooks}",
             *args],
            check=True, capture_output=True, text=True,
        )

    def _commit(self, root: Path, body: str) -> None:
        (root / "f.txt").write_text(body, encoding="utf-8", newline="\n")
        self._git(root, "add", "f.txt")
        self._git(root, "commit", "-m", body.strip())

    def _repo(self, kind: str) -> Path:
        self.n += 1
        root = Path(self.tmp.name) / f"{kind}-{self.n}"
        root.mkdir()
        subprocess.run(
            ["git", "init", "-b", "main", str(root)],
            check=True, capture_output=True,
        )
        self._commit(root, "one\n")
        if kind == "missing":
            return root
        if kind == "ahead":
            self._git(root, "update-ref", "refs/remotes/origin/main", "HEAD")
            self._commit(root, "two\n")
            return root
        self._commit(root, "two\n")
        self._git(root, "update-ref", "refs/remotes/origin/main", "HEAD")
        if kind == "stale":
            self._git(root, "reset", "--hard", "HEAD~1")
        return root

    def _head(self, root: Path) -> str:
        return subprocess.check_output(
            ["git", "-C", str(root), "rev-parse", "HEAD"], text=True
        ).strip()

    def _read(self, root: Path | None) -> dict:
        mcpfresh.serve_checkout = lambda: root
        return mcpfresh.read_serve()

    def test_checkout_behind_main_is_stale(self) -> None:
        record = self._read(self._repo("stale"))
        self.assertEqual(record["version"], __version__)
        self.assertTrue(record["read"])
        self.assertEqual(record["basis"], "checkout")
        self.assertEqual(record["distance"], "commits")
        self.assertTrue(record["stale"])
        self.assertEqual(record["behind"], 1)
        self.assertEqual(record["ahead"], 0)

    def test_ahead_only_is_not_stale(self) -> None:
        record = self._read(self._repo("ahead"))
        self.assertFalse(record["stale"])
        self.assertEqual(record["behind"], 0)
        self.assertEqual(record["ahead"], 1)
        status, lines, fields = mcpfresh.apply_form(record, "walk", refresh=True, refresher=mcpfresh.fast_forward)
        self.assertEqual(status, "PASS")
        self.assertEqual(lines[0], "walk: read")
        self.assertEqual(fields["act"], "read")
        self.assertEqual(fields["proceed"], "true")

    def test_unreadable_distance_refuses(self) -> None:
        record = self._read(self._repo("missing"))
        self.assertEqual(record["distance"], "unread")
        self.assertIsNone(record["stale"])
        status, lines, fields = mcpfresh.apply_form(record, "setup")
        self.assertEqual(status, "FAIL")
        self.assertEqual(lines[0], "setup: refused")
        self.assertEqual(fields["proceed"], "false")
        self.assertIn("distance", lines[1])

    def test_install_provenance_may_proceed(self) -> None:
        record = self._read(None)
        self.assertEqual(record["basis"], "install")
        self.assertEqual(record["distance"], "provenance")
        self.assertFalse(record["stale"])
        self.assertEqual(record["version"], __version__)
        self.assertIn(record["provenance"]["via"], ("editable", "installed", "absent"))
        status, lines, fields = mcpfresh.apply_form(record, "setup")
        self.assertEqual(status, "PASS")
        self.assertEqual(lines[0], "setup: read")
        self.assertEqual(fields["proceed"], "true")

    def test_forms_refuse_a_stale_read_and_a_failed_refresh(self) -> None:
        record = self._read(self._repo("stale"))
        for form in ("setup", "walk"):
            status, lines, fields = mcpfresh.apply_form(record, form)
            self.assertEqual((status, lines[0], fields["proceed"]), ("FAIL", f"{form}: refused", "false"))
        status, lines, fields = mcpfresh.apply_form(
            record, "walk", refresh=True, refresher=lambda _r: (False, "not a fast-forward")
        )
        self.assertEqual(lines[0], "walk: refused")
        self.assertIn("did not land", lines[2])
        status, lines, _fields = mcpfresh.apply_form(mcpfresh._blank(), "setup")
        self.assertEqual(lines[0], "setup: refused")
        self.assertIn("version was not read", lines[1])
        status, lines, _fields = mcpfresh.apply_form(record, "side")
        self.assertEqual(lines[0], "side: refused")

    def test_refresh_fast_forwards_and_does_not_proceed(self) -> None:
        root = self._repo("stale")
        before = self._head(root)
        record = self._read(root)
        status, lines, fields = mcpfresh.apply_form(
            record, "setup", refresh=True, refresher=mcpfresh.fast_forward
        )
        self.assertEqual(status, "INFO")
        self.assertEqual(lines[0], "setup: refreshed")
        self.assertEqual(fields["proceed"], "false")
        self.assertIn("still carries", lines[-1])
        self.assertNotEqual(self._head(root), before)

    def test_server_info_is_the_one_call(self) -> None:
        root = self._repo("stale")
        mcpfresh.serve_checkout = lambda: root
        info = _call_tool(mcp.Server(load_registry()), "gameright_server", {"op": "server_info"})
        fresh = info["freshness"]
        self.assertEqual(info["name"], "gameright")
        self.assertEqual(info["version"], __version__)
        self.assertEqual(fresh["version"], __version__)
        self.assertTrue(fresh["stale"])
        self.assertEqual(fresh["behind"], 1)
        self.assertEqual(fresh["distance"], "commits")
