from changelogkit import *  # noqa: F401,F403
import io
import subprocess
import tempfile
import unittest
from pathlib import Path
from gameright.core import cli
from changelogkit import BRACKETED_CHANGELOG, ENTRY_MINOR_SHIP, ENTRY_PATCH_QUIET, make_repo
from test_changelog_10 import Handler_part2  # noqa: F401


class HandlerTests(unittest.TestCase, Handler_part2):
    def test_assemble_via_cli_requires_the_releasers_name(self):
        # Issue #1192: no name, no assembly — the command refuses in
        # plain words and writes nothing, rather than deriving one.
        with tempfile.TemporaryDirectory() as tmp:
            root = make_repo(Path(tmp), {"0.2.0-context-command.md": ENTRY_MINOR_SHIP})
            stream = io.StringIO()
            code = cli.main(
                ["doc", "changelog", "assemble", "--root", str(root)], stream=stream
            )
            out = stream.getvalue()
            self.assertEqual(code, 1)
            self.assertIn("assemble names its version: --version M.m.p", out)
            self.assertIn("RESULT FAIL", out)
            self.assertTrue(
                (root / "changelog" / "unreleased" / "0.2.0-context-command.md").exists()
            )
            self.assertNotIn(
                "## [0.2.0]", (root / "CHANGELOG.md").read_text(encoding="utf-8")
            )

    def test_assemble_via_cli_named_above_the_suggestion(self):
        # The handler half of the specimen pair: the pool derives
        # 0.2.0, the releaser names 0.3.0, the release assembles as
        # named — and the suggestion stands on the act's face as
        # advice, not a stop.
        with tempfile.TemporaryDirectory() as tmp:
            root = make_repo(Path(tmp), {"0.2.0-context-command.md": ENTRY_MINOR_SHIP})
            stream = io.StringIO()
            code = cli.main(
                [
                    "doc", "changelog", "assemble", "--root", str(root),
                    "--version", "0.3.0",
                ],
                stream=stream,
            )
            out = stream.getvalue()
            self.assertEqual(code, 0, out)
            self.assertIn("assembled 1 entry into CHANGELOG.md as 0.3.0", out)
            self.assertIn("version: 0.3.0 (named by the releaser)", out)
            self.assertIn("suggestion: the pending pool's arithmetic proposes 0.2.0", out)
            self.assertIn("advice only; the release stands as named", out)
            self.assertIn("RESULT PASS", out)
            self.assertIn("version=0.3.0", out)

    def test_next_via_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_repo(Path(tmp), {"0.2.0-context-command.md": ENTRY_MINOR_SHIP})
            stream = io.StringIO()
            code = cli.main(
                ["doc", "changelog", "next", "--root", str(root)], stream=stream
            )
            out = stream.getvalue()
            self.assertEqual(code, 0)
            self.assertIn("suggested next version: 0.2.0", out)
            self.assertIn(
                "advice only: the releaser names the version a release takes",
                out,
            )
            self.assertIn("RESULT INFO", out)
            self.assertIn("version=0.2.0", out)
            self.assertIn("base_from=changelog", out)
            self.assertIn("ships=yes", out)

    def test_next_via_cli_on_bracketed_changelog(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_repo(Path(tmp), {"0.3.1-small-fix.md": ENTRY_PATCH_QUIET})
            (root / "CHANGELOG.md").write_text(
                BRACKETED_CHANGELOG, encoding="utf-8"
            )
            stream = io.StringIO()
            code = cli.main(
                ["doc", "changelog", "next", "--root", str(root)], stream=stream
            )
            out = stream.getvalue()
            self.assertEqual(code, 0, out)
            self.assertIn("base: 0.3.0 (from CHANGELOG.md)", out)
            self.assertIn("base_from=changelog", out)
            self.assertIn("suggested next version: 0.3.1", out)

    def test_next_via_cli_tag_fallback_names_the_tag_in_result(self):
        # A headingless changelog on a tagged repo: the base comes
        # from the tag, and the RESULT line says so (base_from=tag) —
        # the fallback used to be visible only in a body line.
        with tempfile.TemporaryDirectory() as tmp:
            root = make_repo(Path(tmp), {"0.2.1-small-fix.md": ENTRY_PATCH_QUIET})
            (root / "CHANGELOG.md").write_text(
                "# Changelog\n\nNo releases yet.\n", encoding="utf-8"
            )

            def git(*args: str) -> None:
                subprocess.run(
                    ["git", "-C", str(root), *args], check=True, capture_output=True
                )

            git("init", "-q")
            git("add", "-A")
            git(
                "-c", "user.email=test@example.com", "-c", "user.name=Test",
                "commit", "-qm", "fixture",
            )
            git("tag", "v0.2.0")
            stream = io.StringIO()
            code = cli.main(
                ["doc", "changelog", "next", "--root", str(root)], stream=stream
            )
            out = stream.getvalue()
            self.assertEqual(code, 0, out)
            self.assertIn("base_from=tag", out)
            self.assertIn("suggested next version: 0.2.1", out)

    def test_next_via_cli_refuses_unparseable_headings(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_repo(Path(tmp), {"0.1.1-small-fix.md": ENTRY_PATCH_QUIET})
            (root / "CHANGELOG.md").write_text(
                "# Changelog\n\n## 1.2\n\nNotes.\n", encoding="utf-8"
            )
            stream = io.StringIO()
            code = cli.main(
                ["doc", "changelog", "next", "--root", str(root)], stream=stream
            )
            out = stream.getvalue()
            self.assertEqual(code, 1)
            self.assertNotIn("Traceback", out)
            self.assertIn("RESULT FAIL", out)
            self.assertIn("## 1.2", out)

    def test_check_diff_with_unparseable_changelog_headings_fails_plainly(self):
        # The refusal is inherited by check: the change-set gather
        # derives its base from the tree's changelog, so a tree whose
        # headings announce versions none of them parse FAILs plainly
        # instead of checking against a silently tag-derived base.
        with tempfile.TemporaryDirectory() as tmp:
            root = make_repo(Path(tmp), {"0.2.0-context-command.md": ENTRY_MINOR_SHIP})
            (root / "CHANGELOG.md").write_text(
                "# Changelog\n\n## 1.2\n\nNotes.\n", encoding="utf-8"
            )
            diff = Path(tmp) / "change.diff"
            diff.write_text(
                "A\tchangelog/unreleased/0.2.0-context-command.md\n",
                encoding="utf-8",
            )
            code, out = self._check_with_diff(root, diff)
            self.assertEqual(code, 1)
            self.assertNotIn("Traceback", out)
            self.assertIn("RESULT FAIL", out)
            self.assertIn("does not parse as one", out)

    def test_check_via_cli_with_diff(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_repo(
                Path(tmp),
                {
                    "0.2.0-context-command.md": ENTRY_MINOR_SHIP,
                    "0.3.0-changelog-mechanics.md": "bump: minor\nship: no\nkind: added\n\nMechanics.\n",
                },
            )
            diff = Path(tmp) / "change.diff"
            diff.write_text(
                "A\tchangelog/unreleased/0.3.0-changelog-mechanics.md\n"
                "A\tsrc/wdbtools/changelog.py\n",
                encoding="utf-8",
            )
            stream = io.StringIO()
            code = cli.main(
                [
                    "doc", "changelog", "check",
                    "--root", str(root), "--diff", str(diff),
                ],
                stream=stream,
            )
            out = stream.getvalue()
            self.assertEqual(code, 0, out)
            self.assertIn("mode=entry", out)

    def _check_with_diff(self, root: Path, diff: Path):
        stream = io.StringIO()
        code = cli.main(
            ["doc", "changelog", "check", "--root", str(root), "--diff", str(diff)],
            stream=stream,
        )
        return code, stream.getvalue()
