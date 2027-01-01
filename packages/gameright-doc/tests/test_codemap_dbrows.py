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

The check's reversal (GR #3066) stands at the same seam:
where the database form stands, the check judges the tree
against the table itself — a planted tree-side divergence is
caught with the tree's render file left untouched, a retired
row does not cover, and the record's provenance names the
database; where the seam does not stand (its None is also
its answer for a tree whose head differs from the
database's), the file form judges whole and says so.
"""
from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.doc.codemap import (  # noqa: E402
    build_check,
    build_check_sets,
    dbrows,
    patch,
    row,
    sweep,
)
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


def _check_tree(tmp: str, file_rows: str) -> Path:
    """A tree whose rows file (the render form) carries
    file_rows under the standing head, with no fragments."""
    root = Path(tmp)
    (root / "design").mkdir(parents=True, exist_ok=True)
    (root / "design/code-map-rows.md").write_text(
        HEAD + file_rows, encoding="utf-8"
    )
    return root


def _script(root: Path, rel: str) -> None:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("x = 1\n", encoding="utf-8")


def _finding_lines(found) -> list[str]:
    return [
        line
        for line in found.lines
        if line.startswith(
            ("UNMAPPED ", "MISSING ", "DUPLICATE ", "AMBIGUOUS ")
        )
    ]


class CodemapDbCheckTests(unittest.TestCase):
    """The drift check reversed (GR #3066): the database is
    the authored side, the tree the checked side."""

    def test_planted_divergence_is_caught_against_the_table(self):
        # The render (the file rows) is clean against the
        # tree; the table lists a file the tree does not
        # carry, and a script stands planted in a folder no
        # standing row claims. Both findings judge from the
        # rows — the render's cleanness proves the authored
        # side was the table — and the render file is left
        # byte as it stood.
        file_rows = (
            "| alpha | `scripts/a.py` |\n"
            "| beta | `scripts/c.py` |\n"
        )
        db_text = HEAD + (
            "| alpha | `scripts/a.py`, `scripts/gone.py` |\n"
            "| beta | `scripts/c.py` |\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            root = _check_tree(tmp, file_rows)
            _script(root, "scripts/a.py")
            _script(root, "scripts/c.py")
            _script(root, "scripts/orphan/deep.py")
            render_before = (
                root / "design/code-map-rows.md"
            ).read_bytes()
            session = FakeSession(db_text)
            with mock.patch.object(
                dbrows, "open_rows", return_value=session
            ):
                found, unplaceable, _ambiguous = build_check_sets(root)
            self.assertEqual(found.status, "FAIL")
            self.assertEqual(found.fields["source"], "database")
            self.assertIn("the design database", found.lines[0])
            self.assertIn("MISSING scripts/gone.py", found.lines)
            self.assertEqual(
                unplaceable, frozenset({"scripts/orphan/deep.py"})
            )
            self.assertEqual(
                (root / "design/code-map-rows.md").read_bytes(),
                render_before,
            )

    def test_table_drift_reads_as_notes_where_the_file_form_is_clean(self):
        # Against the table, an unlisted script in a claimed
        # folder and a listed file the tree lacks are
        # regeneration notes (PASS); the file form over the
        # same tree produces neither finding — the judgment
        # differed because the authored side did.
        file_rows = (
            "| alpha | `scripts/a.py` |\n"
            "| beta | `scripts/c.py` |\n"
        )
        db_text = HEAD + "| alpha | `scripts/a.py`, `scripts/gone.py` |\n"
        with tempfile.TemporaryDirectory() as tmp:
            root = _check_tree(tmp, file_rows)
            _script(root, "scripts/a.py")
            _script(root, "scripts/c.py")
            session = FakeSession(db_text)
            with mock.patch.object(
                dbrows, "open_rows", return_value=session
            ):
                judged = build_check(root)
            self.assertEqual(judged.status, "PASS")
            self.assertEqual(judged.fields["source"], "database")
            self.assertIn("UNMAPPED scripts/c.py", judged.lines)
            self.assertIn("MISSING scripts/gone.py", judged.lines)
            with mock.patch.object(dbrows, "open_rows", return_value=None):
                filed = build_check(root)
            self.assertEqual(filed.status, "PASS")
            self.assertEqual(filed.fields["source"], "file")
            self.assertEqual(_finding_lines(filed), [])

    def test_a_retired_row_does_not_cover(self):
        # The composed text is read_codemap's composition:
        # a retired row never stands in it, so the script
        # only it claimed reads UNMAPPED — in a folder no
        # standing row claims, so the check fails it.
        db_text = HEAD + "| alpha | `scripts/a.py` |\n"
        with tempfile.TemporaryDirectory() as tmp:
            root = _check_tree(tmp, "| alpha | `scripts/a.py` |\n")
            _script(root, "scripts/a.py")
            _script(root, "scripts/old/x.py")
            session = FakeSession(db_text)
            with mock.patch.object(
                dbrows, "open_rows", return_value=session
            ):
                found, unplaceable, _ambiguous = build_check_sets(root)
            self.assertEqual(found.status, "FAIL")
            self.assertIn("UNMAPPED scripts/old/x.py", found.lines)
            self.assertEqual(
                unplaceable, frozenset({"scripts/old/x.py"})
            )

    def test_the_two_forms_agree_finding_for_finding(self):
        # Where the render stands current, the reversal
        # changes the source, not the judgment: same finding
        # lines, same counts, same status — the provenance
        # the only difference in the record.
        rows_text = "| alpha | `scripts/a.py` |\n"
        composed = HEAD + rows_text
        counts = (
            "rows", "scripts", "mapped", "unmapped",
            "unplaceable", "ambiguous", "missing", "duplicate",
        )
        with tempfile.TemporaryDirectory() as tmp:
            root = _check_tree(tmp, rows_text)
            _script(root, "scripts/a.py")
            _script(root, "scripts/extra.py")
            session = FakeSession(composed)
            with mock.patch.object(
                dbrows, "open_rows", return_value=session
            ):
                judged = build_check(root)
            with mock.patch.object(dbrows, "open_rows", return_value=None):
                filed = build_check(root)
            self.assertEqual(judged.status, filed.status)
            self.assertEqual(
                _finding_lines(judged), _finding_lines(filed)
            )
            for key in counts:
                self.assertEqual(
                    judged.fields[key], filed.fields[key], key
                )
            self.assertEqual(judged.fields["source"], "database")
            self.assertEqual(filed.fields["source"], "file")

    def test_a_head_differing_tree_is_judged_in_the_file_form(self):
        # The seam's None is its answer where the tree's head
        # differs from the database's (a checkout at another
        # corpus state): the file form judges whole, and the
        # record's provenance states the file was the source.
        file_rows = "| alpha | `scripts/a.py`, `scripts/gone.py` |\n"
        with tempfile.TemporaryDirectory() as tmp:
            root = _check_tree(tmp, file_rows)
            _script(root, "scripts/a.py")
            with mock.patch.object(dbrows, "open_rows", return_value=None):
                found = build_check(root)
            self.assertEqual(found.status, "PASS")
            self.assertEqual(found.fields["source"], "file")
            self.assertIn("MISSING scripts/gone.py", found.lines)
            self.assertIn("design/code-map-rows.md", found.lines[0])


if __name__ == "__main__":
    unittest.main()
