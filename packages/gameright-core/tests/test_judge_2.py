from judgekit import *  # noqa: F401,F403
import io
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock
from gameright.core import __version__, cli, judge
from gameright.core import registry as registry_module
from judgekit import HANDLER_SOURCE, _StubDist, _fake_prove_provider, _record, _record_with_source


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


class SourceRootUrlTests(unittest.TestCase):
    """The source root is the direct_url's dir whether or not
    the install is editable (issue #1761): a land-and-review
    install is built from a checkout without being editable,
    and its provenance is that checkout all the same. The
    editable root keeps its narrower meaning — only an
    editable install's dir can claim a module by location."""

    def _roots(self, payload):
        import json as _json

        dist = _StubDist(_json.dumps(payload))
        return judge._editable_root(dist), judge._direct_url_root(dist)

    def test_non_editable_file_url_names_a_source_but_no_editable_root(self):
        editable, source = self._roots({"url": "file:///home/someone/tree"})
        self.assertIsNone(editable)
        self.assertIsNotNone(source)
        self.assertEqual(
            [p for p in source.parts if p not in ("/", "\\")][-3:],
            ["home", "someone", "tree"],
        )

    def test_editable_file_url_names_both_roots(self):
        editable, source = self._roots(
            {"url": "file:///home/someone/tree", "dir_info": {"editable": True}}
        )
        self.assertEqual(editable, source)

    def test_non_file_url_names_no_root(self):
        editable, source = self._roots({"url": "https://example.invalid/tree"})
        self.assertIsNone(editable)
        self.assertIsNone(source)


class JudgeSourceTests(unittest.TestCase):
    """judge_for carries the claiming distribution's recorded
    source onto the Judge (issue #1761)."""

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

    def test_installed_judge_carries_its_recorded_source(self):
        records = [
            _record_with_source(
                "gameright-fake", self.root, files={"fakepkg/checks.py"}
            )
        ]
        found = judge.judge_for("fakepkg.checks", records=records)
        self.assertIsNotNone(found)
        self.assertEqual(found.source, self.root)

    def test_judge_without_a_recorded_source_carries_none(self):
        records = [_record("gameright-fake", files={"fakepkg/checks.py"})]
        found = judge.judge_for("fakepkg.checks", records=records)
        self.assertIsNotNone(found)
        self.assertIsNone(found.source)
