from statusgatecheckkit import *  # noqa: F401,F403
import io
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from gameright.core import definitions, statusgatecheck, statusgates
from gameright.core.contract import Reporter
from gameright.core.registry import Context, Registry
from statusgatecheckkit import SCOPED, write_registry


class HandlerTests(unittest.TestCase):
    def dispatch(self, args):
        registry = Registry()
        definitions.register(registry)
        command = registry.get("status", "gate-check")
        stream = io.StringIO()
        out = Reporter(stream)
        ctx = Context(command, args, out, registry)
        status, fields = statusgatecheck.gate_check(ctx)
        return status, fields, out.buffered

    def base_args(self, **overrides):
        args = SimpleNamespace(
            root="", requester="", registry="", act="", term=[]
        )
        for key, value in overrides.items():
            setattr(args, key, value)
        return args

    def test_the_registry_override_runs_without_a_config(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = write_registry(Path(tmp), SCOPED)
            status, fields, _lines = self.dispatch(
                self.base_args(registry=str(path), term=["print"])
            )
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["state"], "blocked")

    def test_an_act_stating_no_terms_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = write_registry(Path(tmp), SCOPED)
            status, fields, lines = self.dispatch(
                self.base_args(registry=str(path), term=[])
            )
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["error"], "no-terms")
        self.assertIn("states no scope terms", "\n".join(lines))

    def test_the_default_is_gates_md_at_the_root(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_registry(root, SCOPED)
            status, fields, _lines = self.dispatch(
                self.base_args(root=str(root), term=["ferry"])
            )
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["state"], "clear")
        self.assertEqual(fields["gates"], 2)


if __name__ == "__main__":
    unittest.main()
