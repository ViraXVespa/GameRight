from changelogkit import *  # noqa: F401,F403
import tempfile
import unittest
from pathlib import Path
from gameright.core import changelog as cl
from changelogkit import ENTRY_MINOR_SHIP, ENTRY_PATCH_QUIET, ENTRY_RESET, make_repo
from test_changelog_7 import Assemble_part2  # noqa: F401


class AssembleTests(unittest.TestCase, Assemble_part2):
    def test_assemble_writes_section_deletes_entries_stamps_versions(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_repo(
                Path(tmp),
                {
                    "0.2.0-context-command.md": ENTRY_MINOR_SHIP,
                    "0.1.1-small-fix.md": ENTRY_PATCH_QUIET,
                },
            )
            version, ships, count, _section = cl.assemble(
                root, "2026-12-07", version=cl.Version(0, 2, 0)
            )
            self.assertEqual(version, cl.Version(0, 2, 0))
            self.assertTrue(ships)
            self.assertEqual(count, 2)
            text = (root / "CHANGELOG.md").read_text(encoding="utf-8")
            self.assertLess(
                text.index("## [0.2.0] - 2026-12-07"), text.index("## 0.1.0")
            )
            self.assertLess(
                text.index("## [Unreleased]"), text.index("## [0.2.0]")
            )
            self.assertIn("### Added", text)
            self.assertIn("- A new thing landed.", text)
            self.assertIn("### Fixed", text)
            self.assertIn("- A small internal fix.", text)
            unreleased = root / "changelog" / "unreleased"
            self.assertEqual(
                [p.name for p in unreleased.iterdir()], [".gitkeep"]
            )
            init_text = (root / "src" / "wdbtools" / "__init__.py").read_text("utf-8")
            self.assertIn('__version__ = "0.2.0"', init_text)
            self.assertIn(
                'version = "0.2.0"', (root / "pyproject.toml").read_text("utf-8")
            )

    def test_assemble_with_declared_reset_restarts_the_line(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_repo(
                Path(tmp),
                {
                    "0.2.1-pending-work.md": ENTRY_PATCH_QUIET,
                    "0.1.0-gameright-rename.md": ENTRY_RESET,
                },
            )
            # The fixture changelog already heads a 0.1.0 section (the
            # old lineage); a fresh name would refuse the version as
            # taken, but the declared reset restarts the line there —
            # and the releaser's name agrees with the declaration.
            version, _ships, count, _section = cl.assemble(
                root, "2026-12-07", version=cl.Version(0, 1, 0)
            )
            self.assertEqual(version, cl.Version(0, 1, 0))
            self.assertEqual(count, 2)
            text = (root / "CHANGELOG.md").read_text(encoding="utf-8")
            # The restart's new section stands in the assembled
            # Keep-a-Changelog form; the superseded lineage's own
            # 0.1.0 section keeps its historical heading, unrewritten.
            self.assertEqual(text.count("## [0.1.0] - 2026-12-07"), 1)
            self.assertEqual(text.count("## 0.1.0 — 2026-12-07"), 1)
            self.assertIn("- The version line restarts.", text)
            init_text = (root / "src" / "wdbtools" / "__init__.py").read_text("utf-8")
            self.assertIn('__version__ = "0.1.0"', init_text)

    def test_assemble_takes_the_releasers_name_over_the_pool(self):
        # Issue #1192, the assemble half of the specimen pair: the
        # pool's entries derive 0.2.0, the releaser names 0.3.0, and
        # the release assembles under the name — section, stamps and
        # all — with no derivation consulted.
        with tempfile.TemporaryDirectory() as tmp:
            root = make_repo(
                Path(tmp),
                {
                    "0.2.0-context-command.md": ENTRY_MINOR_SHIP,
                    "0.1.1-small-fix.md": ENTRY_PATCH_QUIET,
                },
            )
            version, _ships, count, section = cl.assemble(
                root, "2026-12-07", version=cl.Version(0, 3, 0)
            )
            self.assertEqual(version, cl.Version(0, 3, 0))
            self.assertEqual(count, 2)
            self.assertIn("## [0.3.0] - 2026-12-07", section)
            text = (root / "CHANGELOG.md").read_text(encoding="utf-8")
            self.assertIn("## [0.3.0] - 2026-12-07", text)
            self.assertIn(
                'version = "0.3.0"', (root / "pyproject.toml").read_text("utf-8")
            )

    def test_assemble_refuses_a_name_the_pool_declares_otherwise(self):
        # The pool-carried form of the name — a reset declaration —
        # must agree with the releaser's stated name; a disagreement
        # refuses before anything is written or deleted.
        with tempfile.TemporaryDirectory() as tmp:
            root = make_repo(
                Path(tmp),
                {
                    "0.2.1-pending-work.md": ENTRY_PATCH_QUIET,
                    "0.1.0-gameright-rename.md": ENTRY_RESET,
                },
            )
            before = (root / "CHANGELOG.md").read_text(encoding="utf-8")
            with self.assertRaises(cl.EntryError) as caught:
                cl.assemble(root, "2026-12-07", version=cl.Version(0, 2, 0))
            self.assertIn("declares a restart to 0.1.0", str(caught.exception))
            self.assertIn("named 0.2.0", str(caught.exception))
            self.assertEqual(
                (root / "CHANGELOG.md").read_text(encoding="utf-8"), before
            )
            self.assertTrue(
                (root / "changelog" / "unreleased" / "0.1.0-gameright-rename.md").exists()
            )

    def test_assemble_dry_run_writes_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_repo(Path(tmp), {"0.1.1-small-fix.md": ENTRY_PATCH_QUIET})
            version, ships, _count, section = cl.assemble(
                root, "2026-12-07", version=cl.Version(0, 1, 1), dry_run=True
            )
            self.assertEqual(version, cl.Version(0, 1, 1))
            self.assertFalse(ships)
            self.assertIn("## [0.1.1] - 2026-12-07", section)
            self.assertTrue((root / "changelog" / "unreleased" / "0.1.1-small-fix.md").exists())
            self.assertNotIn("0.1.1", (root / "CHANGELOG.md").read_text("utf-8"))

    def test_assemble_with_nothing_pending_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_repo(Path(tmp))
            with self.assertRaises(cl.EntryError):
                cl.assemble(root, "2026-12-07", version=cl.Version(0, 1, 1))

    def test_assemble_with_a_garbage_date_fails_and_writes_nothing(self):
        # The date is written verbatim into the permanent release
        # heading in the same pass that deletes the entry files, so
        # an unvalidated --date ("bogus", "2026-13-45", "2026-1-1")
        # was baked into the record with no undo. Each bad shape
        # refuses before anything is written or deleted.
        for bad in ("bogus", "2026-13-45", "2026-1-1", "2026-02-30", "20261207"):
            with tempfile.TemporaryDirectory() as tmp:
                root = make_repo(
                    Path(tmp), {"0.1.1-small-fix.md": ENTRY_PATCH_QUIET}
                )
                before = (root / "CHANGELOG.md").read_text(encoding="utf-8")
                with self.assertRaises(cl.EntryError, msg=bad) as caught:
                    cl.assemble(root, bad, version=cl.Version(0, 1, 1))
                self.assertIn("not a YYYY-MM-DD calendar date", str(caught.exception))
                self.assertEqual(
                    (root / "CHANGELOG.md").read_text(encoding="utf-8"), before
                )
                self.assertTrue(
                    (root / "changelog" / "unreleased" / "0.1.1-small-fix.md").exists(),
                    bad,
                )
        # Control: a real calendar date assembles the same repo fine.
        with tempfile.TemporaryDirectory() as tmp:
            root = make_repo(Path(tmp), {"0.1.1-small-fix.md": ENTRY_PATCH_QUIET})
            version, _ships, _count, section = cl.assemble(
                root, "2026-02-28", version=cl.Version(0, 1, 1)
            )
            self.assertEqual(version, cl.Version(0, 1, 1))
            self.assertIn("## [0.1.1] - 2026-02-28", section)
