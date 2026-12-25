from statusverifykit import *  # noqa: F401,F403
import io
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock
from gameright.core import definitions, mcp, statusverify
from gameright.core.contract import Reporter
from gameright.core.registry import Context, Registry
from statusverifykit import CLOSED_ISSUE_GH, rendered_issue_claim


class HandlerTests(unittest.TestCase):
    def dispatch(self, args):
        registry = Registry()
        definitions.register(registry)
        command = registry.get("status", "verify-check")
        stream = io.StringIO()
        out = Reporter(stream)
        ctx = Context(command, args, out, registry)
        status, fields = statusverify.verify_check(ctx)
        return status, fields, out.buffered

    def base_args(self, **overrides):
        args = SimpleNamespace(root="", requester="", claims=[])
        for key, value in overrides.items():
            setattr(args, key, value)
        return args

    def test_the_command_is_registered_and_read_only(self):
        registry = Registry()
        definitions.register(registry)
        command = registry.get("status", "verify-check")
        self.assertFalse(mcp.command_writes(command, {}))

    def test_the_claims_override_runs_without_a_config(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "batch.md"
            source.write_text(rendered_issue_claim(), encoding="utf-8")
            with mock.patch.object(
                statusverify.judge, "_gh_json", CLOSED_ISSUE_GH
            ):
                status, fields, _lines = self.dispatch(
                    self.base_args(
                        root=str(root), claims=[str(source)]
                    )
                )
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["state"], "sound")

    def test_the_configured_claims_list_is_read(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "design").mkdir()
            (root / "design" / "status.yaml").write_text(
                "claims:\n  - the-batch.md\n", encoding="utf-8"
            )
            (root / "the-batch.md").write_text(
                rendered_issue_claim(), encoding="utf-8"
            )
            with mock.patch.object(
                statusverify.judge, "_gh_json", CLOSED_ISSUE_GH
            ):
                status, fields, _lines = self.dispatch(
                    self.base_args(root=str(root))
                )
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["claims"], 1)

    def test_the_checkpoint_is_the_default_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "design").mkdir()
            (root / "design" / "status.yaml").write_text(
                "checkpoint: the-checkpoint.md\n", encoding="utf-8"
            )
            (root / "the-checkpoint.md").write_text(
                rendered_issue_claim(), encoding="utf-8"
            )
            with mock.patch.object(
                statusverify.judge, "_gh_json", CLOSED_ISSUE_GH
            ):
                status, fields, _lines = self.dispatch(
                    self.base_args(root=str(root))
                )
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["sources"], 1)

    def test_no_source_named_anywhere_refuses(self):
        with tempfile.TemporaryDirectory() as tmp:
            status, fields, lines = self.dispatch(
                self.base_args(root=tmp)
            )
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["error"], "no-claims-source")
        self.assertTrue(any("refused" in line for line in lines))


if __name__ == "__main__":
    unittest.main()
