"""``gameright setup warm-venv`` (issue #1480): the
shared warm tree-venv — the fingerprint that keys a
template (interpreter and extras move it, the tree's
own code does not), the repo key read from the tree's
root pyproject, the materialization's prefix rewrite
(the copy's scripts name the copy, never the
template), the refusals (an --out that stands, no
--out named), and a full materialization over a
fabricated template whose python stands in for the
real one — the copy, the rewrite, the editable loop
and the proof all execute. The real template build is
exercised live by the seat that lands the command;
its spans stand in that seat's record.
"""
import io
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.core import definitions, setupwarm
from gameright.core.cli import Context
from gameright.core.contract import Reporter
from gameright.core.registry import Registry


def make_ctx(command, **args):
    out = Reporter(io.StringIO())
    return Context(command, SimpleNamespace(**args), out, Registry()), out


class WarmVenvTests(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.tree = self.dir / "tree"
        (self.tree / "packages" / "gameright-core").mkdir(parents=True)
        (self.tree / "pyproject.toml").write_text(
            '[project]\nname = "gameright"\n', encoding="utf-8"
        )
        (self.tree / "packages" / "gameright-core" / "pyproject.toml").write_text(
            '[project]\nname = "gameright-core"\n', encoding="utf-8"
        )
        self.warm_home = self.dir / "warm"
        registry = Registry()
        definitions.register(registry)
        self.command = registry.get("setup", "warm-venv")

    def fabricate_template(self, extras=("Pillow",)):
        repo = setupwarm._repo_key(self.tree)
        fingerprint = setupwarm._fingerprint(repo, list(extras))
        template = self.warm_home / f"{repo}-{fingerprint[:12]}"
        scripts = template / "bin"
        scripts.mkdir(parents=True)
        (scripts / "python").write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
        (scripts / "python").chmod(0o755)
        (scripts / "gameright").write_text(
            f"#!{template}/bin/python\n", encoding="utf-8"
        )
        (scripts / "gameright").chmod(0o755)
        (scripts / "activate").write_text(
            f'VIRTUAL_ENV="{template}"\n', encoding="utf-8"
        )
        (template / "pyvenv.cfg").write_text(
            f"home = /usr/bin\ncommand = {template}\n", encoding="utf-8"
        )
        (template / setupwarm.MARKER).write_text(
            fingerprint + "\n", encoding="utf-8"
        )
        return template, fingerprint

    def run_warm(self, **over):
        args = dict(root=str(self.tree), out="", extra=None, rebuild=False)
        args.update(over)
        ctx, out = make_ctx(self.command, **args)
        with mock.patch.object(setupwarm, "WARM_HOME", self.warm_home):
            status, fields = setupwarm.warm_venv(ctx)
        return status, fields, out.buffered

    def test_repo_key_and_fingerprint(self):
        self.assertEqual(setupwarm._repo_key(self.tree), "gameright")
        base = setupwarm._fingerprint("gameright", ["Pillow"])
        self.assertEqual(base, setupwarm._fingerprint("gameright", ["pillow"]))
        self.assertNotEqual(
            base, setupwarm._fingerprint("gameright", ["Pillow", "numpy"])
        )
        self.assertNotEqual(
            base, setupwarm._fingerprint("other", ["Pillow"])
        )

    def test_materialize_reuses_template_and_rewrites_paths(self):
        template, fingerprint = self.fabricate_template()
        out = self.dir / "seat-venv"
        status, fields, lines = self.run_warm(out=str(out))
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["template_action"], "reused")
        self.assertEqual(fields["fingerprint"], fingerprint[:12])
        activate = (out / "bin" / "activate").read_text(encoding="utf-8")
        self.assertIn(str(out), activate)
        self.assertNotIn(str(template), activate)
        script = (out / "bin" / "gameright").read_text(encoding="utf-8")
        self.assertIn(str(out), script)
        self.assertTrue(any("template reused" in line for line in lines))

    def test_out_that_stands_refuses(self):
        self.fabricate_template()
        out = self.dir / "seat-venv"
        out.mkdir()
        status, fields, _ = self.run_warm(out=str(out))
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["error"], "out-stands")

    def test_no_out_refuses(self):
        status, fields, _ = self.run_warm()
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["error"], "no-out")

    def test_prefix_rewrite_counts_and_skips_binaries(self):
        source = self.dir / "tpl"
        target = self.dir / "copy"
        scripts = target / "bin"
        scripts.mkdir(parents=True)
        (scripts / "tool").write_text(f"#!{source}/bin/python\n", encoding="utf-8")
        (scripts / "blob").write_bytes(b"\xff\xfe" + str(source).encode())
        rewritten = setupwarm._rewrite_prefix(source, target)
        self.assertEqual(rewritten, 1)
        self.assertIn(str(target), (scripts / "tool").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
