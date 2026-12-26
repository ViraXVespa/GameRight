from judgekit import *  # noqa: F401,F403
import sys
import tempfile
import unittest
from pathlib import Path
from gameright.core import __version__, cli, judge
from gameright.core.registry import Command, Registry
from judgekit import _StubDist, _record


class DerivationTests(unittest.TestCase):
    """judge_for over fixtured distribution records and a real
    fixture module on disk."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        pkg = self.root / "fakepkg"
        pkg.mkdir()
        (pkg / "__init__.py").write_text("", encoding="utf-8")
        (pkg / "checks.py").write_text("VALUE = 1\n", encoding="utf-8")
        sys.path.insert(0, str(self.root))
        self.addCleanup(lambda: sys.path.remove(str(self.root)))
        self.addCleanup(lambda: sys.modules.pop("fakepkg.checks", None))
        self.addCleanup(lambda: sys.modules.pop("fakepkg", None))

    def test_installed_dist_carrying_the_module_is_the_judge(self):
        records = [_record("gameright-fake", files={"fakepkg/checks.py"})]
        found = judge.judge_for("fakepkg.checks", records=records)
        self.assertIsNotNone(found)
        self.assertEqual(found.dist, "gameright-fake")
        self.assertEqual(found.version, "1.2.3")
        self.assertEqual(found.via, "installed")
        self.assertEqual(found.where.name, "checks.py")

    def test_editable_dist_whose_checkout_holds_the_module_is_the_judge(self):
        records = [_record("gameright-fake", editable_root=self.root)]
        found = judge.judge_for("fakepkg.checks", records=records)
        self.assertIsNotNone(found)
        self.assertEqual(found.via, "editable")

    def test_editable_claim_wins_over_a_recorded_file_elsewhere(self):
        # An editable install's recorded files name its finder
        # machinery, never its sources; when both shapes could
        # claim a module, the checkout it was imported from speaks.
        records = [
            _record("gameright-other", files={"fakepkg/checks.py"}),
            _record("gameright-fake", editable_root=self.root),
        ]
        found = judge.judge_for("fakepkg.checks", records=records)
        self.assertEqual(found.dist, "gameright-fake")
        self.assertEqual(found.via, "editable")

    def test_deepest_editable_root_is_the_provider(self):
        # A whole-tree editable install (the metapackage at the
        # checkout root) contains every module in the tree; the
        # distribution that provides the module is the one whose
        # own package dir roots it — the deepest claim.
        pkg_root = self.root / "fakepkg"
        records = [
            _record("gameright", editable_root=self.root),
            _record("gameright-fake", editable_root=pkg_root),
        ]
        found = judge.judge_for("fakepkg.checks", records=records)
        self.assertEqual(found.dist, "gameright-fake")
        self.assertEqual(found.via, "editable")

    def test_no_distribution_carrying_the_module_means_no_judge(self):
        # The install-lacking-the-surface shape: a distribution is
        # installed and nameable, but its recorded files do not
        # carry the module the verdict would come from.
        records = [_record("gameright-fake", files={"fakepkg/other.py"})]
        self.assertIsNone(judge.judge_for("fakepkg.checks", records=records))

    def test_no_distributions_at_all_means_no_judge(self):
        self.assertIsNone(judge.judge_for("fakepkg.checks", records=[]))


class EditableRootUrlTests(unittest.TestCase):
    """The editable root is read through the platform's own
    URL-to-path conversion (issue #946's W1 witness): a Windows
    file URL's path is /C:/... — a spelling that never equals the
    checkout it names — so the bare parsed path named no judge
    for any editable install on Windows."""

    def _root(self, url):
        import json as _json

        text = _json.dumps({"url": url, "dir_info": {"editable": True}})
        return judge._editable_root(_StubDist(text))

    def test_posix_file_url_names_its_path(self):
        found = self._root("file:///home/someone/tree")
        self.assertIsNotNone(found)
        self.assertEqual(
            [p for p in found.parts if p not in ("/", "\\")][-3:],
            ["home", "someone", "tree"],
        )

    def test_windows_drive_file_url_names_the_drives_path(self):
        found = self._root("file:///C:/Users/Vira/tree")
        self.assertIsNotNone(found)
        self.assertEqual(found.parts[-3:], ("Users", "Vira", "tree"))
        import os

        if os.name == "nt":
            self.assertEqual(found.drive, "C:")
            under = found / "packages" / "x.py"
            self.assertTrue(judge._is_under(under, found))

    def test_non_editable_and_non_file_urls_name_no_root(self):
        import json as _json

        plain = _json.dumps({"url": "file:///home/someone/tree"})
        self.assertIsNone(judge._editable_root(_StubDist(plain)))
        self.assertIsNone(self._root("https://example.invalid/tree"))


class GateShapeTests(unittest.TestCase):
    def test_prove_commands_are_verdicts_but_the_about_listing_is_not(self):
        check = Command(
            name="contracts", group="prove", help="",
            handler="gameright.prove.prove:contracts",
        )
        about = Command(
            name="about", group="prove", help="",
            handler="gameright.core.definitions:about",
        )
        other_group = Command(
            name="roadmap", group="doc", help="",
            handler="gameright.doc.roadmap:roadmap",
        )
        self.assertTrue(judge.is_verdict_command(check))
        self.assertFalse(judge.is_verdict_command(about))
        self.assertFalse(judge.is_verdict_command(other_group))

    def test_refusal_names_the_command_the_module_and_the_fix(self):
        command = Command(
            name="contracts", group="prove", help="",
            handler="gameright.prove.prove:contracts",
        )
        refusal = judge.unnamed_refusal(command, "gameright.prove.prove")
        self.assertEqual(refusal.status, "FAIL")
        self.assertEqual(refusal.fields["error"], "judge-unnamed")
        text = "\n".join(refusal.lines)
        self.assertIn("prove contracts", text)
        self.assertIn("gameright.prove.prove", text)
        self.assertIn("pip install", text)
