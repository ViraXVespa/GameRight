"""prove unused chunk flags and prove chunk-finish, restored from the demo."""
from __future__ import annotations

import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from gameright.core.cli import main
from godot_qa.unusedchunk import view
from godot_qa.unusedchunk.globs import glob_re, in_chunk


def _run(*argv: str) -> tuple[int, str]:
    buf = io.StringIO()
    with redirect_stdout(buf):
        code = main(list(argv))
    return code, buf.getvalue()


def _tree(root: Path) -> None:
    (root / "pkg").mkdir()
    (root / "pkg" / "a.py").write_text("def used_one():\n    return 1\n\n\ndef lonely_helper():\n    return 2\n", encoding="utf-8")
    (root / "pkg" / "b.py").write_text("from pkg.a import used_one\n\nprint(used_one())\n", encoding="utf-8")


class ChunkView(unittest.TestCase):
    def test_globs_follow_the_demo(self) -> None:
        rx = glob_re(["scripts/ui", "pkg/x*.py"])
        self.assertTrue(in_chunk(rx, "scripts/ui/a.gd"))
        self.assertFalse(in_chunk(rx, "scripts/uix/a.gd"))
        self.assertTrue(in_chunk(rx, "pkg/xy.py"))

    def test_python_chunk_rows_baseline_and_plan(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _tree(root)
            code, out = _run("prove", "unused", "--root", tmp, "--paths", "pkg")
            self.assertEqual(code, 0, out)
            self.assertIn("lonely_helper", out)
            self.assertNotIn("used_one\t", out)
            saved = root / "_logs/unused-funcs/unused-chunk.json"
            self.assertTrue(saved.is_file())
            code, out = _run("prove", "unused", "--root", tmp, "--paths", "pkg", "--baseline", str(saved))
            self.assertIn("no change", out)
            code, out = _run("prove", "unused", "--root", tmp, "--paths", "pkg", "--plan-out", "plan.md", "--chunk", "4")
            self.assertEqual(code, 0, out)
            self.assertIn("<!-- unused-chunk 4 -->", (root / "plan.md").read_text())
            _run("prove", "unused", "--root", tmp, "--paths", "pkg", "--plan-out", "plan.md", "--chunk", "4")
            self.assertEqual((root / "plan.md").read_text().count("<!-- unused-chunk 4 -->"), 1)

    def test_flags_without_paths_fail_plainly(self) -> None:
        code, out = _run("prove", "unused", "--baseline", "b.json")
        self.assertNotEqual(code, 0)
        self.assertIn("need --paths", out)
        code, out = _run("prove", "unused", "--paths", "pkg", "--baseline", "missing.json")
        self.assertNotEqual(code, 0)
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "bad.json"
            bad.write_text("not json", encoding="utf-8")
            code, out = _run("prove", "unused", "--root", tmp, "--paths", "pkg", "--baseline", str(bad))
            self.assertNotEqual(code, 0)
            self.assertIn("not a saved chunk view", out)

    def test_plan_block_replaces_in_place(self) -> None:
        ch = {"globs": ["pkg"], "files": [], "tip": "abc", "dirty": False, "counts": {}, "rows": {}}
        with tempfile.TemporaryDirectory() as tmp:
            plan = Path(tmp) / "p.md"
            self.assertEqual(view.write_plan(plan, view.plan_md(ch, "1"), "1"), "appended")
            self.assertEqual(view.write_plan(plan, view.plan_md(ch, "1"), "1"), "replaced")


class ChunkFinish(unittest.TestCase):
    def test_plan_out_needs_chunk_and_paths(self) -> None:
        code, out = _run("prove", "chunk-finish", "--plan-out", "p.md", "--no-prove")
        self.assertNotEqual(code, 0)
        self.assertIn("needs --chunk N and --paths", out)

    def test_phases_follow_the_changed_set(self) -> None:
        from gameright.godot.prove.chunkfinish import phases

        root = Path(".")
        names = [n for n, _c in phases(root, "HEAD", ["README.md"], None, None, True)]
        self.assertEqual(names, ["sweep"])


if __name__ == "__main__":
    unittest.main()
