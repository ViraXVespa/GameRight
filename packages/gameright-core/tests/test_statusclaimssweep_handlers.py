from statusclaimssweepkit import *  # noqa: F401,F403
import io
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock
from gameright.core import definitions, mcp, statusactive, statusclaims
from gameright.core import statusclaimssweep as sweep_mod
from gameright.core.cli import Context
from gameright.core.contract import Reporter
from gameright.core.found import GhLedger
from gameright.core.registry import Registry


class ConfigTests(unittest.TestCase):
    def test_the_flat_file_reads(self):
        cfg = sweep_mod.parse_config("label: held-by\n")
        self.assertEqual(cfg["label"], "held-by")
        self.assertEqual(cfg["active_label"], "active")

    def test_the_pair_reads_from_the_file(self):
        cfg = sweep_mod.parse_config(
            "label: held-by\nactive_label: working\n"
        )
        self.assertEqual(cfg["label"], "held-by")
        self.assertEqual(cfg["active_label"], "working")

    def test_an_empty_label_refuses(self):
        with self.assertRaises(ValueError):
            sweep_mod.parse_config("label:\n")

    def test_an_empty_active_label_refuses(self):
        with self.assertRaises(ValueError):
            sweep_mod.parse_config("active_label:\n")


class HandlerTests(unittest.TestCase):
    def run_handler(self, handler, args, env, event=None):
        registry = Registry()
        definitions.register(registry)
        out = Reporter(io.StringIO())
        name = "claims-sweep" if handler is sweep_mod.claims_sweep else "claims-event"
        ctx = Context(registry.get("status", name), args, out, registry)
        full_env = dict(env)
        if event is not None:
            full_env.update(event)
        with mock.patch.dict(os.environ, full_env, clear=True):
            status, fields = handler(ctx)
        return status, fields, out.buffered

    def test_no_repo_refuses(self):
        args = SimpleNamespace(repo="", root="", dry_run=False)
        status, fields, lines = self.run_handler(
            sweep_mod.claims_sweep, args, {}
        )
        self.assertEqual((status, fields["error"]), ("FAIL", "no-repo"))
        self.assertTrue(any("Nothing was swept" in line for line in lines))

    def test_no_token_refuses(self):
        args = SimpleNamespace(repo="owner/repo", root="", dry_run=False)
        status, fields, _ = self.run_handler(sweep_mod.claims_sweep, args, {})
        self.assertEqual((status, fields["error"]), ("FAIL", "no-token"))

    def test_a_bad_settings_file_refuses(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = Path(tmp) / ".github" / "claims-sweep.yml"
            config.parent.mkdir(parents=True)
            config.write_text("label:\n", encoding="utf-8")
            args = SimpleNamespace(repo="owner/repo", root=tmp, dry_run=False)
            status, fields, _ = self.run_handler(
                sweep_mod.claims_sweep, args, {"GITHUB_TOKEN": "x"}
            )
        self.assertEqual((status, fields["error"]), ("FAIL", "bad-config"))

    def test_an_off_board_is_named_off_and_nothing_is_swept(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = Path(tmp) / "design" / "status.yaml"
            config.parent.mkdir(parents=True)
            config.write_text("claims_mode: off\n", encoding="utf-8")
            args = SimpleNamespace(repo="owner/repo", root=tmp, dry_run=False)
            status, fields, lines = self.run_handler(
                sweep_mod.claims_sweep, args, {"GITHUB_TOKEN": "x"}
            )
        self.assertEqual((status, fields["state"]), ("PASS", "off"))
        self.assertTrue(any("claims mode is off" in line for line in lines))

    def test_the_event_handler_refuses_without_an_event(self):
        args = SimpleNamespace(repo="owner/repo", root="")
        status, fields, _ = self.run_handler(
            sweep_mod.claims_event, args, {"GITHUB_TOKEN": "x"}
        )
        self.assertEqual((status, fields["error"]), ("FAIL", "no-event"))


class RegistrationTests(unittest.TestCase):
    def test_both_commands_register_as_writes(self):
        registry = Registry()
        definitions.register(registry)
        sweep = registry.get("status", "claims-sweep")
        event = registry.get("status", "claims-event")
        self.assertEqual(mcp.ACCESS["status claims-sweep"], "write")
        self.assertEqual(mcp.ACCESS["status claims-event"], "write")


class ClientShapeTests(unittest.TestCase):
    def test_reads_normalize_to_the_ledgers_shapes(self):
        with mock.patch.dict(os.environ, {"GITHUB_TOKEN": "token"}):
            client = sweep_mod.ClaimsClient("owner/repo")
        payload = [{
            "number": 7, "state": "open",
            "labels": [{"name": "claimed"}],
            "user": {"login": "vira"},
        }]
        comments = [{
            "id": 1, "user": {"login": "vira"}, "body": "/claim",
            "created_at": "2026-12-16T10:00:00Z",
        }]
        with mock.patch.object(
            GhLedger, "_pages", side_effect=[payload, comments]
        ):
            records = client.open_issues()
        self.assertEqual(records[0]["labels"], ["claimed"])
        self.assertEqual(
            records[0]["comments"][0]["createdAt"], "2026-12-16T10:00:00Z"
        )


if __name__ == "__main__":
    unittest.main()
