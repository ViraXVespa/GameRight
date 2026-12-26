"""Unit tests for GameRight's dogfooded .grok/hooks/bin/gameright-pretool.py."""
from __future__ import annotations

import importlib.util
import os
import unittest
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[1]
HOOK_PATH = REPO_ROOT / ".grok" / "hooks" / "bin" / "gameright-pretool.py"


def _load_hook():
    spec = importlib.util.spec_from_file_location("gameright_pretool", HOOK_PATH)
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    return mod


class PretoolHookTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.hook = _load_hook()

    def _event(self, tool_name: str, tool_input: dict) -> dict:
        return {
            "cwd": str(REPO_ROOT),
            "workspaceRoot": str(REPO_ROOT),
            "toolName": tool_name,
            "toolInput": tool_input,
        }

    def test_denies_directory_grep_allows_single_file_grep(self):
        dec, reason = self.hook.decide(self._event("Grep", {"path": "packages/gameright-core"}))
        self.assertEqual(dec, "deny")
        self.assertIn("gameright look xref", reason)

        dec2, _ = self.hook.decide(self._event("Grep", {"path": "design/routes.yaml"}))
        self.assertEqual(dec2, "allow")

    def test_denies_tree_glob_and_root_list(self):
        dec, reason = self.hook.decide(self._event("Glob", {"path": "design"}))
        self.assertEqual(dec, "deny")
        self.assertIn("gameright look xref", reason)

        dec2, reason2 = self.hook.decide(self._event("ListDir", {"target_directory": "."}))
        self.assertEqual(dec2, "deny")
        self.assertIn("gameright look route", reason2)

    def test_denies_shell_git_status_rg_and_python_c(self):
        for cmd, expected in [
            ("git status", "gameright look changed"),
            ("rg foo packages/", "gameright look xref"),
            ("python -c 'print(1)'", "gameright look stat"),
        ]:
            dec, reason = self.hook.decide(self._event("Shell", {"command": cmd}))
            self.assertEqual(dec, "deny", cmd)
            self.assertIn(expected, reason)

    def test_allows_gameright_cli_and_pytest_in_shell(self):
        for cmd in ["gameright prove load-graph", "pytest tests/test_grok_pretool_hook.py"]:
            dec, _ = self.hook.decide(self._event("Shell", {"command": cmd}))
            self.assertEqual(dec, "allow", cmd)

    def test_gather_role_restricts_writes_and_shell_chaining(self):
        with mock.patch.dict(os.environ, {"GAMERIGHT_ROLE": "gather"}):
            dec, _ = self.hook.decide(self._event("Edit", {"path": "design/routes.yaml"}))
            self.assertEqual(dec, "deny")

            dec2, _ = self.hook.decide(self._event("Shell", {"command": "gameright look xref foo && ls"}))
            self.assertEqual(dec2, "deny")

            dec3, _ = self.hook.decide(self._event("Shell", {"command": "gameright look xref foo"}))
            self.assertEqual(dec3, "allow")


if __name__ == "__main__":
    unittest.main()
