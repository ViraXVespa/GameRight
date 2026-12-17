"""Judging-install tests (issue #515): a verdict names its install.

The gate's pins: the derivation names the distribution that
provides a handler module from the installed distribution metadata
(installed via its recorded files, editable via its direct_url
checkout); a module no distribution carries has no judge; the CLI
refuses a gated verdict whose judge cannot be named — in plain
words, before the handler runs — and a gated verdict that runs
carries judged_by / judge_version / judge_via on its RESULT line.
"""
import io
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from gameright.core import __version__, cli, judge
from gameright.core import registry as registry_module
from gameright.core.registry import Command, Registry


def _record(name, version="1.2.3", files=(), editable_root=None):
    return judge.DistRecord(
        name=name,
        version=version,
        files=frozenset(files),
        editable_root=editable_root,
    )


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


class _StubDist:
    """A distribution reduced to its direct_url.json text."""

    def __init__(self, text):
        self._text = text

    def read_text(self, name):
        if name != "direct_url.json" or self._text is None:
            raise OSError("no such metadata")
        return self._text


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
        self.assertEqual(found.parts[-4:], ("C:", "Users", "Vira", "tree"))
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


HANDLER_SOURCE = """
RAN = []

def handler(ctx):
    RAN.append(True)
    ctx.out.line("the check ran")
    return "PASS", {"checked": 1}
"""


def _fake_prove_provider():
    def register(registry: Registry) -> None:
        registry.register(
            Command(
                name="fixture-check",
                group="prove",
                help="A fixture check command.",
                handler="fake_checks:handler",
            )
        )
        # The group's about listing, registered the way every real
        # toolset registers it: the shared about handler.
        registry.register(
            Command(
                name="about",
                group="prove",
                help="Describe the prove phase group and list its commands.",
                handler="gameright.core.definitions:about",
            )
        )

    return register


class DispatchGateTests(unittest.TestCase):
    """The CLI gate over a fixture prove command, with the metadata
    seam fixtured both ways."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        (self.root / "fake_checks.py").write_text(HANDLER_SOURCE, encoding="utf-8")
        sys.path.insert(0, str(self.root))
        self.addCleanup(lambda: sys.path.remove(str(self.root)))
        self.addCleanup(lambda: sys.modules.pop("fake_checks", None))

    def run_cli(self, argv, records):
        stream = io.StringIO()
        with mock.patch.object(
            registry_module, "_provider_registrars",
            return_value=[_fake_prove_provider()],
        ), mock.patch.object(judge, "dist_records", return_value=records):
            code = cli.main(argv, stream=stream, log_root=self.root)
        return code, stream.getvalue().splitlines()

    def test_named_judge_runs_and_the_verdict_carries_it(self):
        import fake_checks

        records = [_record("gameright-fake", files={"fake_checks.py"})]
        code, lines = self.run_cli(["prove", "fixture-check"], records)
        self.assertEqual(code, 0, lines)
        self.assertEqual(fake_checks.RAN, [True])
        self.assertEqual(
            lines[-1],
            "RESULT PASS checked=1 judged_by=gameright-fake "
            "judge_version=1.2.3 judge_via=installed",
        )

    def test_unnamed_judge_refuses_before_the_handler_runs(self):
        # The roadmap_check exhibit's shape, as a test: code a
        # wrapper located and ran, under no nameable install — the
        # gate fails loud and the check never runs, so no PASS can
        # be minted by code nobody can name.
        import fake_checks

        code, lines = self.run_cli(["prove", "fixture-check"], records=[])
        self.assertEqual(code, 1, lines)
        self.assertEqual(fake_checks.RAN, [])
        self.assertTrue(
            any("no installed GameRight distribution carries" in line
                for line in lines),
            lines,
        )
        self.assertTrue(lines[-1].startswith("RESULT FAIL"), lines)
        self.assertIn("error=judge-unnamed", lines[-1])

    def test_about_listing_is_not_gated(self):
        code, lines = self.run_cli(["prove", "about"], records=[])
        self.assertEqual(code, 0, lines)
        self.assertEqual(lines[-1], "RESULT INFO group=prove")


class RealInstallTests(unittest.TestCase):
    """The CI-shaped run: this suite executes inside an install of
    the tree's packages, so the real metadata names gameright-core
    as the judge of its own prove verdict — no seam fixtured."""

    def test_prove_deps_verdict_names_the_real_install(self):
        stream = io.StringIO()
        with tempfile.TemporaryDirectory() as tmp:
            code = cli.main(["prove", "deps"], stream=stream, log_root=Path(tmp))
        lines = stream.getvalue().splitlines()
        self.assertEqual(code, 0, lines)
        last = lines[-1]
        self.assertTrue(last.startswith("RESULT PASS"), last)
        self.assertIn("judged_by=gameright-core", last)
        self.assertIn(f"judge_version={__version__}", last)
        self.assertIn("judge_via=", last)


if __name__ == "__main__":
    unittest.main()
