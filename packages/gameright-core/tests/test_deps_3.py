from depskit import *  # noqa: F401,F403
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock
from gameright.core import cli, deps
from depskit import CARRIED_GIT_TEXT, CORE_TEXT, MANIFEST, PLANT_TEXT, PYTHON_ONLY_TEXT, ROOT, _RootedCtx


class CarriedHandlerTests(unittest.TestCase):
    """The command judging a carried manifest (issue #856's plant,
    as tests): the file setup ci detects and the DEPS_NOTE points
    at prove deps for is finally in the check's universe."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.base = Path(self._tmp.name)
        self.aggregate = self.base / "aggregate.toml"
        self.aggregate.write_text(PYTHON_ONLY_TEXT, encoding="utf-8")
        self._sources = mock.patch.object(
            deps,
            "manifest_sources",
            return_value=[(deps.CORE_OWNER, self.aggregate)],
        )
        self._sources.start()
        self.addCleanup(self._sources.stop)

    def tree(self, text: str) -> Path:
        root = self.base / f"tree-{len(list(self.base.iterdir()))}"
        root.mkdir()
        (root / deps.MANIFEST_NAME).write_text(text, encoding="utf-8")
        return root

    def test_the_plant_fails_by_name(self):
        # The issue's plant: a carried deps.toml declaring a
        # required program that does not exist. Before the fix the
        # command answered PASS over the toolsets' universe alone,
        # the planted dep nowhere in the report.
        root = self.tree(PLANT_TEXT)
        ctx = _RootedCtx(str(root))
        status, fields = deps.deps(ctx)
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["checked"], 2)
        self.assertEqual(fields["missing_required"], 1)
        self.assertEqual(
            Path(fields["carried_manifest"]).resolve(),
            (root / deps.MANIFEST_NAME).resolve(),
        )
        self.assertTrue(
            any(
                line.startswith("MISSING  planted-missing-program-zzz")
                for line in ctx.out.lines
            ),
            ctx.out.lines,
        )

    def test_the_plant_fails_by_name_from_the_working_directory(self):
        # The plant as the issue ran it: no --root, the command run
        # in the directory carrying the deps.toml.
        root = self.tree(PLANT_TEXT)
        previous = Path.cwd()
        self.addCleanup(os.chdir, previous)
        os.chdir(root)
        ctx = _RootedCtx(None)
        status, _fields = deps.deps(ctx)
        self.assertEqual(status, "FAIL")
        self.assertTrue(
            any(
                "planted-missing-program-zzz" in line
                for line in ctx.out.lines
            ),
            ctx.out.lines,
        )

    def test_a_carried_dep_that_exists_passes_and_is_checked(self):
        ctx = _RootedCtx(str(self.tree(CARRIED_GIT_TEXT)))
        status, fields = deps.deps(ctx)
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["checked"], 2)
        self.assertTrue(
            any(line.startswith("ok       git") for line in ctx.out.lines),
            ctx.out.lines,
        )
        self.assertTrue(
            any("Also judging" in line for line in ctx.out.lines),
            ctx.out.lines,
        )

    def test_no_carried_manifest_is_byte_identical_to_before(self):
        # A tree carrying no deps.toml: the source set is the
        # aggregate alone, and the report is the report the command
        # has always printed over it.
        empty = self.base / "empty-tree"
        empty.mkdir()
        with_carried_check = _RootedCtx(str(empty))
        status_a, fields_a = deps.deps(with_carried_check)
        with mock.patch.object(deps, "_carried_source", return_value=None):
            without = _RootedCtx(str(empty))
            status_b, fields_b = deps.deps(without)
        self.assertEqual(status_a, status_b)
        self.assertEqual(fields_a, fields_b)
        self.assertEqual(with_carried_check.out.lines, without.out.lines)
        self.assertNotIn("carried_manifest", fields_a)

    def test_a_structural_disagreement_refuses_by_name(self):
        # The carried manifest declares git with a different find
        # than the aggregate's: the merge refuses, naming the dep
        # and both declarers — never a silent merge.
        self.aggregate.write_text(CORE_TEXT, encoding="utf-8")
        clash = CARRIED_GIT_TEXT.replace(
            'find = ["git"]', 'find = ["git", "git.exe"]'
        )
        ctx = _RootedCtx(str(self.tree(clash)))
        status, fields = deps.deps(ctx)
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields, {"manifest": "unreadable"})
        refusal = "\n".join(ctx.out.lines)
        self.assertIn("'git'", refusal)
        self.assertIn("this tree", refusal)


class ManifestPathTests(unittest.TestCase):
    """Where manifest_path() finds the manifest: a checkout's own
    deps.toml wins; a bare installed distribution (no checkout around
    the installed file) falls back to the copy bundled in the package
    — the resolution that makes `prove deps` work for installed users
    at all (it previously always ended manifest=unreadable for them).
    """

    def setUp(self):
        import tempfile

        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.base = Path(self._tmp.name)
        self._real_file = deps.__file__
        self.addCleanup(setattr, deps, "__file__", self._real_file)

    def fake_installed_file(self, site: Path) -> Path:
        """A deps.py path in a fake installed layout under ``site``."""
        core = site / "gameright" / "core"
        core.mkdir(parents=True)
        return core / "deps.py"

    def point_module_at(self, fake_file: Path):
        deps.__file__ = str(fake_file)

    def test_installed_layout_resolves_the_bundled_copy(self):
        site = self.base / "venv" / "lib" / "site-packages"
        fake = self.fake_installed_file(site)
        bundle = fake.parent / "data" / deps.MANIFEST_NAME
        bundle.parent.mkdir()
        bundle.write_text(MANIFEST, encoding="utf-8")
        self.point_module_at(fake)
        self.assertEqual(deps.manifest_path(), bundle.resolve())
        # And the resolution is usable end to end: the manifest loads.
        names = {d.name for d in deps.parse_manifest(deps.manifest_path().read_text(encoding="utf-8"))}
        self.assertIn("godot", names)

    def test_checkout_manifest_wins_over_the_bundle(self):
        checkout = self.base / "checkout"
        site = checkout / "venv" / "lib" / "site-packages"
        fake = self.fake_installed_file(site)
        bundle = fake.parent / "data" / deps.MANIFEST_NAME
        bundle.parent.mkdir()
        bundle.write_text(MANIFEST, encoding="utf-8")
        own = checkout / deps.MANIFEST_NAME
        own.write_text(MANIFEST, encoding="utf-8")
        self.point_module_at(fake)
        self.assertEqual(deps.manifest_path(), own.resolve())

    def test_missing_bundle_keeps_the_historical_answer(self):
        # A broken install (no checkout manifest, no bundle) still
        # resolves to the walk-up path, so the failure names the
        # expected site-packages/deps.toml rather than a new place.
        site = self.base / "venv" / "lib" / "site-packages"
        fake = self.fake_installed_file(site)
        self.point_module_at(fake)
        self.assertEqual(deps.manifest_path(), (site / deps.MANIFEST_NAME).resolve())

    def test_bundled_copy_is_identical_to_the_checkout_manifest(self):
        # The bundle is a copy of the one declaration, not a second
        # declaration: the two must never drift. In a single-package
        # context (no checkout around the tests) there is nothing to
        # compare against, so skip with the reason stated.
        checkout_manifest = ROOT / deps.MANIFEST_NAME
        if not checkout_manifest.is_file():
            self.skipTest(
                "no checkout manifest beside the tests "
                "(single-package context)"
            )
        bundled = (
            Path(deps.__file__).resolve().parent.parent / "data" / deps.MANIFEST_NAME
        )
        self.assertTrue(
            bundled.is_file(),
            "the bundled manifest copy is missing from the package",
        )
        self.assertEqual(
            bundled.read_bytes(),
            checkout_manifest.read_bytes(),
            "packages/gameright-core/src/gameright/core/data/deps.toml "
            "has drifted from the repo-root deps.toml — copy the "
            "declaration over; the bundle must stay identical",
        )
