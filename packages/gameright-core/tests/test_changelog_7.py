from changelogkit import *  # noqa: F401,F403
import tempfile
from pathlib import Path
from gameright.core import changelog as cl
from changelogkit import BRACKETED_CHANGELOG, ENTRY_PATCH_QUIET, make_repo


class Assemble_part2:
    def test_assemble_on_bracketed_changelog_inserts_at_the_top(self):
        # Issue #65's placement symptom: on a Keep-a-Changelog file
        # the first assemble used to append the new section at the
        # end of the file, below the old record, because no heading
        # was recognized. Bracketed headings are recognized now, so
        # the section lands before the newest one — and the foreign
        # headings stay exactly as written (recognition is read-only).
        with tempfile.TemporaryDirectory() as tmp:
            root = make_repo(Path(tmp), {"0.3.1-small-fix.md": ENTRY_PATCH_QUIET})
            (root / "CHANGELOG.md").write_text(
                BRACKETED_CHANGELOG, encoding="utf-8"
            )
            version, _ships, _count, _section = cl.assemble(
                root, "2026-12-08", version=cl.Version(0, 3, 1)
            )
            self.assertEqual(version, cl.Version(0, 3, 1))
            text = (root / "CHANGELOG.md").read_text(encoding="utf-8")
            self.assertLess(
                text.index("## [0.3.1] - 2026-12-08"), text.index("## [0.3.0]")
            )
            self.assertIn("## [0.3.0] - 2026-11-20", text)
            self.assertIn("## [Unreleased]", text)

    def test_assemble_refuses_unparseable_headings_and_writes_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_repo(Path(tmp), {"0.1.1-small-fix.md": ENTRY_PATCH_QUIET})
            broken = "# Changelog\n\n## 1.2\n\nNotes.\n"
            (root / "CHANGELOG.md").write_text(broken, encoding="utf-8")
            with self.assertRaises(cl.EntryError) as caught:
                cl.assemble(root, "2026-12-08", version=cl.Version(0, 1, 1))
            self.assertIn("## 1.2", str(caught.exception))
            self.assertEqual(
                (root / "CHANGELOG.md").read_text(encoding="utf-8"), broken
            )
            self.assertTrue(
                (root / "changelog" / "unreleased" / "0.1.1-small-fix.md").exists()
            )
