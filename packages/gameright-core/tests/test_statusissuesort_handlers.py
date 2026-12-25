from statusissuesortkit import *  # noqa: F401,F403
import io
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock
from gameright.core import definitions, mcp, statusrows
from gameright.core import statusissuesort as sort_mod
from gameright.core.cli import Context
from gameright.core.contract import Reporter
from gameright.core.registry import Registry
from statusissuesortkit import CODEMAP, FakeGh, ROUTES, record


class HandlerTests(unittest.TestCase):
    def run_handler(self, handler, name, args, env, gh=None):
        registry = Registry()
        definitions.register(registry)
        out = Reporter(io.StringIO())
        ctx = Context(registry.get("status", name), args, out, registry)
        with mock.patch.dict(os.environ, env, clear=True):
            if gh is not None:
                with mock.patch.object(
                    sort_mod.gh, "Gh", lambda repo, token, api=None: gh
                ):
                    status, fields = handler(ctx)
            else:
                status, fields = handler(ctx)
        return status, fields, out.buffered

    def test_sort_no_repo_refuses(self):
        args = SimpleNamespace(repo="", root="", dry_run=False)
        status, fields, lines = self.run_handler(
            sort_mod.issue_sort, "issue-sort", args, {}
        )
        self.assertEqual((status, fields["error"]), ("FAIL", "no-repo"))
        self.assertTrue(any("Nothing was sorted" in line for line in lines))

    def test_sort_no_token_refuses(self):
        args = SimpleNamespace(repo="owner/repo", root="", dry_run=False)
        status, fields, _lines = self.run_handler(
            sort_mod.issue_sort, "issue-sort", args, {}
        )
        self.assertEqual((status, fields["error"]), ("FAIL", "no-token"))

    def test_bad_settings_file_refuses(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = Path(tmp) / ".github" / "issue-sort.yml"
            config.parent.mkdir(parents=True)
            config.write_text("default_desk: hq\ndesks: pool\n")
            args = SimpleNamespace(repo="owner/repo", root=tmp, dry_run=False)
            status, fields, lines = self.run_handler(
                sort_mod.issue_sort, "issue-sort", args,
                {"GITHUB_TOKEN": "t"},
            )
            self.assertEqual(
                (status, fields["error"]), ("FAIL", "bad-config")
            )
            self.assertTrue(
                any("is not one of the declared desks" in line for line in lines)
            )

    def test_sort_handler_sorts_through_the_fake(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = Path(tmp) / ".github" / "issue-sort.yml"
            config.parent.mkdir(parents=True)
            config.write_text(
                "default_desk: pool\ndesks: hq, pool\n"
            )
            gh = FakeGh(
                [record(1, "Row (predicted): smoke")],
                files={
                    "design/code-map.md": CODEMAP,
                    "design/routes.yaml": ROUTES,
                },
            )
            args = SimpleNamespace(repo="owner/repo", root=tmp, dry_run=False)
            status, fields, lines = self.run_handler(
                sort_mod.issue_sort, "issue-sort", args,
                {"GITHUB_TOKEN": "t"}, gh=gh,
            )
            self.assertEqual(status, "PASS")
            self.assertEqual(fields["acted"], 1)
            self.assertTrue(
                any(
                    line.startswith("#1: row-labelled+desk-defaulted")
                    for line in lines
                )
            )
            self.assertIn("row:smoke", gh.issues[1]["labels"])

    def test_route_refusals(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = Path(tmp) / ".github" / "issue-sort.yml"
            config.parent.mkdir(parents=True)
            config.write_text("desks: hq, pool\n")
            base = dict(
                repo="owner/repo", root=tmp, row="", door="", state="",
                desk="", needs="", to_desk="", execute=False,
            )
            status, fields, _ = self.run_handler(
                sort_mod.issue_route, "issue-route",
                SimpleNamespace(**base), {"GITHUB_TOKEN": "t"},
            )
            self.assertEqual(fields["error"], "no-destination")
            base["to_desk"] = "hq"
            status, fields, _ = self.run_handler(
                sort_mod.issue_route, "issue-route",
                SimpleNamespace(**base), {"GITHUB_TOKEN": "t"},
            )
            self.assertEqual(fields["error"], "no-selection")
            base["state"] = "sideways"
            status, fields, _ = self.run_handler(
                sort_mod.issue_route, "issue-route",
                SimpleNamespace(**base), {"GITHUB_TOKEN": "t"},
            )
            self.assertEqual(fields["error"], "unknown-state")
            base["state"] = ""
            base["to_desk"] = "cellar"
            status, fields, _ = self.run_handler(
                sort_mod.issue_route, "issue-route",
                SimpleNamespace(**base), {"GITHUB_TOKEN": "t"},
            )
            self.assertEqual(fields["error"], "unknown-desk")


class RegistrationTests(unittest.TestCase):
    def test_all_three_commands_register_as_writes(self):
        registry = Registry()
        definitions.register(registry)
        sort_cmd = registry.get("status", "issue-sort")
        event = registry.get("status", "issue-event")
        route = registry.get("status", "issue-route")
        self.assertEqual(mcp.ACCESS["status issue-sort"], "write")
        self.assertEqual(mcp.ACCESS["status issue-event"], "write")
        self.assertEqual(mcp.ACCESS["status issue-route"], "write")


if __name__ == "__main__":
    unittest.main()
