"""prove release: the demo's gate release, generalized, on a fake Godot."""
from __future__ import annotations

import io
import json
import os
import stat
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from gameright.core.cli import main

FAKE = """#!/bin/sh
for a in "$@"; do echo "arg $a" >> "$FAKE_LOG"; done
case " $* " in *" --export-release "*) exit 0;; esac
echo "REL: reached dungeon"
exit 0
"""


def _run(*argv: str) -> tuple[int, str]:
    buf = io.StringIO()
    with redirect_stdout(buf):
        code = main(list(argv))
    return code, buf.getvalue()


class Release(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / "tree"
        self.root.mkdir()
        (self.root / "project.godot").write_text('[autoload]\n\nApp="*res://app.gd"\n', encoding="utf-8")
        (self.root / "drive.gd").write_text("extends Node\n", encoding="utf-8")
        (self.root / "release.json").write_text(json.dumps({"preset": "Release", "drive": "drive.gd",
                                                          "args": ["--release-mode"], "marker": "REL: reached dungeon",
                                                          "timeout": 30}), encoding="utf-8")
        self.godot = Path(self.tmp.name) / "fake-godot"
        self.godot.write_text(FAKE, encoding="utf-8")
        self.godot.chmod(self.godot.stat().st_mode | stat.S_IEXEC)
        self.log = Path(self.tmp.name) / "args.log"
        os.environ["FAKE_LOG"] = str(self.log)

    def tearDown(self) -> None:
        os.environ.pop("FAKE_LOG", None)
        self.tmp.cleanup()

    def _snapshot(self) -> dict:
        return {p.relative_to(self.root).as_posix(): p.read_bytes() for p in self.root.rglob("*") if p.is_file()}

    def test_fake_godot_passes_and_tree_is_untouched(self) -> None:
        before = self._snapshot()
        code, out = _run("prove", "release", "--root", str(self.root), "--config", "release.json", "--godot", str(self.godot))
        self.assertEqual(code, 0, out)
        self.assertIn("marker 'REL: reached dungeon' found", out)
        self.assertEqual(before, self._snapshot())
        log = self.log.read_text()
        self.assertIn("--export-release", log)
        self.assertIn("--release-mode", log)
        self.assertNotIn(str(self.root) + "\n", log)

    def test_missing_marker_fails(self) -> None:
        cfg = self.root / "release.json"
        data = json.loads(cfg.read_text())
        data["marker"] = "REL: never printed"
        cfg.write_text(json.dumps(data))
        code, out = _run("prove", "release", "--root", str(self.root), "--config", "release.json", "--godot", str(self.godot))
        self.assertNotEqual(code, 0)
        self.assertIn("missing", out)

    def test_without_config_or_godot_fails_plainly(self) -> None:
        code, out = _run("prove", "release", "--root", str(self.root))
        self.assertNotEqual(code, 0)
        self.assertIn("Nothing was run", out)
        code, out = _run("prove", "release", "--root", str(self.root), "--config", "release.json", "--godot", "/nonexistent/godot")
        self.assertNotEqual(code, 0)
        self.assertIn("No Godot binary found", out)
        self.assertIn("Nothing was run", out)


if __name__ == "__main__":
    unittest.main()
