"""ship pages-hash: the demo's release pages-hash, generalised."""
from __future__ import annotations

import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from gameright.core.cli import main
from gameright.godot.ship.pageshash import pages_hash


def _run(*argv: str) -> tuple[int, str]:
    buf = io.StringIO()
    with redirect_stdout(buf):
        code = main(list(argv))
    return code, buf.getvalue()


class PagesHashTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "project.godot").write_text("config_version=5\n", encoding="utf-8")
        (self.root / "scripts").mkdir()
        (self.root / "scripts" / "a.gd").write_text("extends Node\n", encoding="utf-8")

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_hash_is_stable_and_moves_with_content(self) -> None:
        first = pages_hash(self.root, None)
        self.assertEqual(first.status, "PASS")
        self.assertEqual(first.fields["files"], 2)
        self.assertEqual(pages_hash(self.root, None).fields["game_hash"], first.fields["game_hash"])
        (self.root / "scripts" / "a.gd").write_text("extends Node2D\n", encoding="utf-8")
        self.assertNotEqual(pages_hash(self.root, None).fields["game_hash"], first.fields["game_hash"])

    def test_declared_inputs_and_skip(self) -> None:
        (self.root / "assets").mkdir()
        (self.root / "assets" / "x.png").write_bytes(b"png")
        (self.root / "design").mkdir()
        (self.root / "design" / "pages-hash.toml").write_text('dirs = ["assets"]\nfiles = ["project.godot"]\n', encoding="utf-8")
        self.assertEqual(pages_hash(self.root, None).fields["files"], 2)
        (self.root / "design" / "pages-hash.toml").write_text('dirs = ["assets", "scripts"]\nskip = ["scripts/a.gd"]\n', encoding="utf-8")
        self.assertEqual(pages_hash(self.root, None).fields["files"], 2)

    def test_stamp_file_written(self) -> None:
        stamp = self.root / "stamp.txt"
        code, out = _run("ship", "pages-hash", "--root", str(self.root), "--out", str(stamp))
        self.assertEqual(code, 0, out)
        self.assertEqual(len(stamp.read_text().strip()), 64)

    def test_not_a_godot_tree_fails_plainly(self) -> None:
        (self.root / "project.godot").unlink()
        code, out = _run("ship", "pages-hash", "--root", str(self.root))
        self.assertEqual(code, 1, out)
        self.assertIn("Nothing was hashed", out)

    def test_bad_declaration_fails_plainly(self) -> None:
        (self.root / "design").mkdir()
        (self.root / "design" / "pages-hash.toml").write_text("dirs = 3\n", encoding="utf-8")
        found = pages_hash(self.root, None)
        self.assertEqual(found.status, "FAIL")
        self.assertIn("Nothing was hashed", "\n".join(found.lines))


if __name__ == "__main__":
    unittest.main()
