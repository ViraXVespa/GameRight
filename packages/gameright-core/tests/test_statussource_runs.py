from statussourcekit import *  # noqa: F401,F403
import hashlib
import io
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from gameright.core import definitions, statussource
from gameright.core.contract import Reporter
from gameright.core.registry import Context, Registry
from gameright.core.statussource import (
    Read,
    parse_claims,
    run_source_check,
    source_check,
)
from statussourcekit import NOW, RunCase, stub_fetch


class RunShapeTests(RunCase):
    def test_no_claims_is_unverifiable_never_a_pass(self):
        found, section, _ = self.run_claims("# only a comment\n")
        self.assertEqual(section["state"], "unverifiable")
        self.assertEqual(found.status, "FAIL")

    def test_a_missing_claims_file_is_unverifiable(self):
        with tempfile.TemporaryDirectory() as tmp:
            found, section = run_source_check(
                Path(tmp) / "absent.txt", fetch=stub_fetch({}), now=NOW
            )
        self.assertEqual(section["state"], "unverifiable")
        self.assertIn("is not a file", section["claims_problem"])

    def test_a_malformed_line_fails_the_run_and_is_named(self):
        found, section, base = self.run_claims(
            "count: value = 1, roots = one\nnot a claim\n",
            files={"one/a.txt": "x\n"},
        )
        self.assertEqual(section["state"], "refuted")
        self.assertTrue(
            any("malformed claim (line 2)" in line for line in found.lines),
            found.lines,
        )

    def test_the_check_writes_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            (base / "tree").mkdir()
            (base / "tree" / "a.py").write_text("x\n", encoding="utf-8")
            (base / "record.md").write_text(
                "the quick brown fox\n", encoding="utf-8"
            )
            claims = base / "claims.txt"
            claims.write_text(
                f"count: value = 1, roots = {base}/tree\n"
                "quote: source = record.md, text = the quick brown fox\n",
                encoding="utf-8",
            )

            def snapshot():
                return {
                    str(path.relative_to(base)): hashlib.sha256(
                        path.read_bytes()
                    ).hexdigest()
                    for path in sorted(base.rglob("*"))
                    if path.is_file()
                }

            before = snapshot()
            found, section = run_source_check(
                claims, fetch=stub_fetch({}), now=NOW
            )
            self.assertEqual(section["state"], "verified")
            self.assertEqual(snapshot(), before)


class HandlerTests(unittest.TestCase):
    def ctx(self, **args):
        return SimpleNamespace(args=SimpleNamespace(**args), out=[])

    def test_no_claims_is_a_plain_words_refusal(self):
        ctx = self.ctx(claims="", document="")
        status, fields = source_check(ctx)
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["error"], "no-claims")
        self.assertIn("name the claims", ctx.out[0])

    def test_the_command_dispatches_under_its_registered_id(self):
        registry = Registry()
        definitions.register(registry)
        command = registry.get("status", "source-check")
        self.assertEqual(command.id, "status source-check")
        with tempfile.TemporaryDirectory() as tmp:
            claims = Path(tmp) / "claims.txt"
            claims.write_text("count: value = 5\n", encoding="utf-8")
            stream = io.StringIO()
            out = Reporter(stream)
            args = SimpleNamespace(claims=str(claims), document="")
            ctx = Context(command, args, out, registry)
            status, fields = source_check(ctx)
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["state"], "unverifiable")
        self.assertTrue(
            any("no method stated" in line for line in out.buffered),
            out.buffered,
        )

    def test_the_handler_runs_the_local_classes(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            tree = base / "tree"
            tree.mkdir()
            (tree / "a.txt").write_text("x\n", encoding="utf-8")
            claims = base / "claims.txt"
            claims.write_text(
                f"count: value = 1, roots = {tree}\n", encoding="utf-8"
            )
            ctx = self.ctx(claims=str(claims), document="")
            status, fields = source_check(ctx)
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["state"], "verified")
        self.assertTrue(any("verified" in line for line in ctx.out))


if __name__ == "__main__":
    unittest.main()
