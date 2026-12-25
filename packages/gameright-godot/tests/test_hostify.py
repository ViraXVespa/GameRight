"""lint hostify: the demo's lint hostify, restored as an advisory scan."""
from __future__ import annotations

import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from gameright.core.cli import main
from gameright.godot.lint.hostify import hostify_scan

SRC = (
    "extends Node\nfunc f() -> void:\n\tvar host := get_parent()\n\tvar host: Node = null\n"
    "\tfor host in get_children():\n\t\tpass\n\tvar hostile := 1\n\tvar P := load(\"res://p.gd\")\n"
    "\t# var host := commented\n\tvar m := MOTION_MODE_FLOATING\n"
)


def _run(*argv: str) -> tuple[int, str]:
    buf = io.StringIO()
    with redirect_stdout(buf):
        code = main(list(argv))
    return code, buf.getvalue()


class HostifyTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "scripts").mkdir()
        (self.root / "scripts" / "a.gd").write_text(SRC, encoding="utf-8")

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_shadow_host_rows_match_the_demo_selftest(self) -> None:
        found = hostify_scan(self.root)
        self.assertEqual(sum(" SHADOW_HOST " in h for h in found.lines), 3)

    def test_kinds_and_comment_skip(self) -> None:
        text = "\n".join(hostify_scan(self.root).lines)
        self.assertIn("INFER_LOAD", text)
        self.assertIn("MOTION_UNQUALIFIED", text)
        self.assertNotIn("commented", text)

    def test_cli_is_advisory_info(self) -> None:
        code, out = _run("lint", "hostify", "--root", str(self.root))
        self.assertEqual(code, 0, out)
        self.assertIn("RESULT INFO", out)
        self.assertIn("files=1", out)
        self.assertNotIn("RESULT PASS", out)

    def test_no_live_gd_says_so(self) -> None:
        empty = self.root / "empty"
        empty.mkdir()
        found = hostify_scan(empty)
        self.assertIn("Nothing was scanned", found.lines[0])
        self.assertNotEqual(found.status, "PASS")

    def test_broken_code_roots_says_so(self) -> None:
        (self.root / "design").mkdir()
        (self.root / "design" / "routes.yaml").write_text("code_roots: 7\n", encoding="utf-8")
        found = hostify_scan(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertIn("Nothing was scanned", "\n".join(found.lines))


if __name__ == "__main__":
    unittest.main()
