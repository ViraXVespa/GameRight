"""The code-map rows' database form (GR #3065), at the seam:
the family's row, sweep, patch and sync acts stand on the
design database's typed rows where the database form stands
for the tree, and on the file forms where it does not. The
seam is dbrows.open_rows — one standing test (the DSN
resolves, the database answers, the family stands populated,
the head text is this tree's) — so the tests substitute it:
a fake session carrying composed text, or None.

The pinned behaviour: row and sweep read the database's rows
with no file read behind them; a patch on the database form
writes through the row-write route (a superseding row, the
render following), creates an unstanding system's row whole,
and retires by the terminal standing; a patch with no
database form stands on the file form entire, retirement
included — the system's fragment leaves the tree.
"""
from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.doc.codemap import dbrows, patch, row, sweep  # noqa: E402
from gameright.doc.codemapsync import build as sync_build  # noqa: E402

HEAD = "# Code-map rows\n\n| System | Live |\n| --- | --- |\n"
COMPOSED = (
    HEAD
    + "| alpha system — the first | `src/a.py` |\n"
    + "| beta | `src/c.py` |\n"
)


class FakeSession:
    """dbrows.open_rows' return, without a database: the
    composed text and its parsed rows, a close that records
    itself."""

    def __init__(self, text):
        self.text = text
        self.rows = dbrows.parse_rows(text)
        self.closed = False

    def close(self):
        self.closed = True


def _tree(tmp: str, *, fragments: bool = True) -> Path:
    root = Path(tmp)
    (root / "design").mkdir(parents=True, exist_ok=True)
    (root / "design/code-map-rows.md").write_text(HEAD, encoding="utf-8")
    if fragments:
        frag = root / "design/code-map-rows.d"
        frag.mkdir()
        (frag / "alpha-system.md").write_text(
            "| alpha system — the first | `src/a.py` |\n",
            encoding="utf-8",
        )
        (frag / "beta.md").write_text(
            "| beta | `src/c.py` |\n", encoding="utf-8"
        )
    return root


class CodemapDbRowsTests(unittest.TestCase):
    def test_row_and_sweep_read_the_database_form(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = _tree(tmp)
            (root / "src").mkdir()
            (root / "src/a.py").write_text("a = 1\n", encoding="utf-8")
            (root / "src/c.py").write_text("c = 1\n", encoding="utf-8")
            session = FakeSession(COMPOSED)
            with mock.patch.object(
                dbrows, "open_rows", return_value=session
            ):
                found = row.build_row(root, "src/a.py")
                swept = sweep.build_sweep(root, "beta")
            self.assertEqual(found.status, "PASS")
            self.assertTrue(
                any("alpha system" in line for line in found.lines),
                found.lines,
            )
            self.assertEqual(swept.status, "PASS")

    def test_patch_writes_through_the_row_route(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = _tree(tmp)
            session = FakeSession(COMPOSED)
            with mock.patch.object(
                dbrows, "open_rows", return_value=session
            ), mock.patch.object(dbrows, "write_row") as write:
                write.return_value = {"slug": "beta"}
                found = patch.build_patch(
                    root, "beta", ["src/d.py"], [], []
                )
            self.assertEqual(found.status, "PASS")
            self.assertEqual(found.fields["changed"], 1)
            args = write.call_args
            self.assertEqual(args.args[2], "beta")
            # The standing grammar's sibling form: a file added
            # beside a listed sibling rides as ` + `name``.
            self.assertEqual(args.args[3], "`src/c.py` + `d.py`")
            # The file form stands untouched behind the seam.
            self.assertEqual(
                (root / "design/code-map-rows.d/beta.md").read_text(
                    encoding="utf-8"
                ),
                "| beta | `src/c.py` |\n",
            )

    def test_patch_creates_an_unstanding_system(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = _tree(tmp)
            session = FakeSession(COMPOSED)
            with mock.patch.object(
                dbrows, "open_rows", return_value=session
            ), mock.patch.object(dbrows, "write_row") as write:
                write.return_value = {"slug": "gamma"}
                found = patch.build_patch(
                    root, "gamma — new", ["src/g.py"], [], []
                )
            self.assertEqual(found.status, "PASS")
            self.assertTrue(
                any(line.startswith("created:") for line in found.lines),
                found.lines,
            )
            self.assertEqual(write.call_args.args[3], "`src/g.py`")

    def test_patch_retires_through_the_row_route(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = _tree(tmp)
            session = FakeSession(COMPOSED)
            with mock.patch.object(
                dbrows, "open_rows", return_value=session
            ), mock.patch.object(dbrows, "retire_row") as retire:
                retire.return_value = {"slug": "beta"}
                found = patch.build_patch(
                    root, "beta", [], [], [], retire=True
                )
            self.assertEqual(found.status, "PASS")
            retire.assert_called_once()
            with mock.patch.object(
                dbrows, "open_rows", return_value=session
            ):
                refused = patch.build_patch(
                    root, "beta", ["src/x.py"], [], [], retire=True
                )
            self.assertEqual(refused.status, "FAIL")
            self.assertEqual(
                refused.fields["error"], "retire-with-ops"
            )

    def test_file_form_retire_removes_the_fragment(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = _tree(tmp)
            with mock.patch.object(dbrows, "open_rows", return_value=None):
                found = patch.build_patch(
                    root, "beta", [], [], [], retire=True
                )
            self.assertEqual(found.status, "PASS")
            self.assertFalse(
                (root / "design/code-map-rows.d/beta.md").exists()
            )
            self.assertTrue(
                (root / "design/code-map-rows.d/alpha-system.md").exists()
            )

    def test_sync_renders_from_the_database_form(self):
        composed = (
            HEAD
            + "| alpha system — the first | `scripts/a.py` |\n"
            + "| beta | `scripts/c.py` |\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            root = _tree(tmp)
            (root / "scripts").mkdir()
            (root / "scripts/a.py").write_text("a = 1\n", encoding="utf-8")
            (root / "scripts/c.py").write_text("c = 1\n", encoding="utf-8")
            loaded = (dbrows.parse_rows(composed), composed)
            with mock.patch.object(
                dbrows, "load_rows", return_value=loaded
            ):
                found = sync_build.build_sync(root)
            self.assertEqual(found.status, "PASS", found.lines)
            self.assertEqual(found.fields["added"], 0)
            self.assertEqual(found.fields["removed"], 0)
            written = (root / "design/code-map.md").read_text(
                encoding="utf-8"
            )
            self.assertIn(
                "| alpha system — the first | `scripts/a.py` |", written
            )
            self.assertIn("| beta | `scripts/c.py` |", written)


if __name__ == "__main__":
    unittest.main()
