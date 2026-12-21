"""A labelled entry's slug rename (issue #1294).

The removed and added names carry the same label and count as
the one entry. A rename that drops or changes the label still
fails. No second changelog format is introduced.
"""
import io
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from gameright.core import changelog as cl
from gameright.core import cli

OLD = "bump: patch\nship: no\nkind: changed\n\nThe old slug.\n"
NEW = "bump: patch\nship: no\nkind: changed\n\nThe slug and the text moved.\n"


def entry(name: str, text: str) -> cl.Entry:
    return cl.parse_entry(name, text)


def changeset(**overrides) -> cl.ChangeSet:
    cs = cl.ChangeSet(base=cl.Version(0, 1, 0), base_versions=[cl.Version(0, 1, 0)])
    for key, value in overrides.items():
        setattr(cs, key, value)
    return cs


def rename_cs(old_name: str, new_name: str, text: str = NEW, **overrides) -> cl.ChangeSet:
    old = entry(old_name, OLD)
    new = entry(new_name, text)
    cs = changeset(
        removed=[old],
        touched=[new],
        added_names={new.name},
        pending=[new],
        base_pending=[old],
        other_paths=["src/wdbtools/cli.py"],
    )
    for key, value in overrides.items():
        setattr(cs, key, value)
    return cs


class SlugRenameTests(unittest.TestCase):
    def test_a_preserved_label_is_one_entry_and_not_a_deletion(self):
        verdict = cl.check_changeset(
            rename_cs("0.1.1-old-word.md", "0.1.1-new-word.md")
        )
        self.assertTrue(verdict.ok, verdict.problems)
        self.assertEqual(verdict.mode, "entry")
        self.assertFalse(any("deleted" in p for p in verdict.problems))
        self.assertEqual(verdict.positions, {})

    def test_an_unchanged_body_still_counts_as_the_one_entry(self):
        verdict = cl.check_changeset(
            rename_cs("0.1.1-old-word.md", "0.1.1-new-word.md", text=OLD)
        )
        self.assertTrue(verdict.ok, verdict.problems)
        self.assertEqual(verdict.mode, "entry")

    def test_a_changed_label_still_fails(self):
        verdict = cl.check_changeset(
            rename_cs("0.1.1-old-word.md", "0.1.2-new-word.md")
        )
        self.assertFalse(verdict.ok)
        self.assertEqual(verdict.mode, "invalid")
        self.assertTrue(any("deleted" in p for p in verdict.problems))

    def test_a_dropped_label_still_fails(self):
        verdict = cl.check_changeset(
            rename_cs("0.1.1-old-word.md", "next-new-word.md")
        )
        self.assertFalse(verdict.ok)
        self.assertEqual(verdict.mode, "invalid")
        self.assertTrue(any("deleted" in p for p in verdict.problems))

    def test_a_second_deletion_is_not_the_shape(self):
        extra = entry("0.1.1-other.md", OLD)
        verdict = cl.check_changeset(
            rename_cs(
                "0.1.1-old-word.md",
                "0.1.1-new-word.md",
                removed=[entry("0.1.1-old-word.md", OLD), extra],
                base_pending=[entry("0.1.1-old-word.md", OLD), extra],
            )
        )
        self.assertFalse(verdict.ok)
        self.assertEqual(verdict.mode, "invalid")

    def test_two_renames_count_as_two_entries(self):
        first = entry("0.1.1-aaa.md", NEW)
        second = entry("0.1.1-bbb.md", NEW)
        verdict = cl.check_changeset(
            changeset(
                removed=[entry("0.1.1-old-a.md", OLD), entry("0.1.1-old-b.md", OLD)],
                touched=[first, second],
                added_names={first.name, second.name},
                pending=[first, second],
            )
        )
        self.assertFalse(verdict.ok)
        self.assertEqual(verdict.mode, "entry")
        self.assertTrue(any("more than one" in p for p in verdict.problems))
        self.assertFalse(any("deleted" in p for p in verdict.problems))

    def test_labelled_mode_keeps_the_landed_label(self):
        verdict = cl.check_changeset(
            rename_cs("0.1.1-old-word.md", "0.1.1-new-word.md", derivation="labelled")
        )
        self.assertTrue(verdict.ok, verdict.problems)
        self.assertEqual(verdict.positions, {})


def git(root: Path, *args: str) -> str:
    proc = subprocess.run(
        ["git", "-C", str(root), *args], check=True, capture_output=True, text=True
    )
    return proc.stdout


class SlugRenameCommandTests(unittest.TestCase):
    def test_the_check_passes_on_one_renamed_filename(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            unreleased = root / "changelog" / "unreleased"
            unreleased.mkdir(parents=True)
            (root / "CHANGELOG.md").write_text(
                "# Changelog\n\n## 0.1.0 — 2026-12-07\n\nFoundation.\n",
                encoding="utf-8",
            )
            (root / "changelog" / "mode").write_text("mode: pooled\n", encoding="utf-8")
            (unreleased / "0.19.13-old-word.md").write_text(OLD, encoding="utf-8")
            (root / "pyproject.toml").write_text(
                '[project]\nname = "wdbtools"\nversion = "0.1.0"\n',
                encoding="utf-8",
            )
            git(root, "init", "-q", "-b", "main")
            git(root, "config", "user.email", "test@example.com")
            git(root, "config", "user.name", "Test")
            git(root, "add", "-A")
            git(root, "commit", "-qm", "base")
            git(root, "checkout", "-q", "-b", "work")
            (unreleased / "0.19.13-old-word.md").unlink()
            (unreleased / "0.19.13-new-word.md").write_text(NEW, encoding="utf-8")
            (root / "src.py").write_text("x = 1\n", encoding="utf-8")
            git(root, "add", "-A")
            git(root, "commit", "-qm", "rename the slug")
            diff = Path(tmp) / "change.diff"
            diff.write_text(
                git(root, "diff", "--name-status", "main...HEAD"), encoding="utf-8"
            )
            stream = io.StringIO()
            code = cli.main(
                [
                    "doc", "changelog", "check",
                    "--root", str(root), "--diff", str(diff), "--base-ref", "main",
                ],
                stream=stream,
            )
            out = stream.getvalue()
            self.assertEqual(code, 0, out)
            self.assertIn("change set ok (entry)", out)
            self.assertNotIn("entries were deleted", out)


if __name__ == "__main__":
    unittest.main()
