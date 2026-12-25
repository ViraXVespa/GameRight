from depskit import *  # noqa: F401,F403
import tempfile
import unittest
from pathlib import Path
from gameright.core import cli, deps
from depskit import MANIFEST, ROOT, fake_seams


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


class CheckTests(unittest.TestCase):
    def setUp(self):
        self.manifest = deps.parse_manifest(MANIFEST)

    def statuses(self, **overrides):
        return {
            s.dep.name: s
            for s in deps.check_all(self.manifest, **fake_seams(**overrides))
        }

    def test_found_on_path_with_version(self):
        git = self.statuses()["git"]
        self.assertTrue(git.found)
        self.assertEqual(git.version, "2.43.0")
        self.assertIn("PATH", git.where)

    def test_env_var_wins_over_path(self):
        godot = self.statuses()["godot"]
        self.assertTrue(godot.found)
        self.assertEqual(godot.version, "4.7.2")
        self.assertIn("GODOT_BIN", godot.where)

    def test_pinned_home_install_is_the_fallback(self):
        godot = self.statuses(
            environ={},
            glob_home=lambda pattern: ["/home/u/.local/share/godot/Godot_v4.7.2-stable_linux.x86_64"],
            exists=lambda path: path.startswith("/home/u/"),
            probe=lambda argv: "4.7.2.stable.official.abc",
        )["godot"]
        self.assertTrue(godot.found)
        self.assertIn("pinned install", godot.where)

    def test_missing_optional_is_reported_not_fatal(self):
        by_name = self.statuses()
        self.assertFalse(by_name["xvfb-run"].found)
        self.assertFalse(by_name["pillow"].found)

    def test_python_floor(self):
        self.assertTrue(self.statuses()["python"].found)
        old = self.statuses(python_version=(3, 10, 0))["python"]
        self.assertFalse(old.found)
        self.assertIn("3.11", old.problem)

    def test_module_found(self):
        pillow = self.statuses(module_version=lambda m: "10.2.0")["pillow"]
        self.assertTrue(pillow.found)
        self.assertEqual(pillow.version, "10.2.0")

    def test_program_below_min_version_counts_as_missing(self):
        text = MANIFEST.replace(
            'version_args = ["--version"]\nneeded_by = "tests"\nget = "Install git."',
            'version_args = ["--version"]\nmin_version = "99"\nneeded_by = "tests"\nget = "Install git."',
            1,
        )
        self.assertIn('min_version = "99"', text)
        manifest = deps.parse_manifest(text)
        git = {s.dep.name: s for s in deps.check_all(manifest, **fake_seams())}["git"]
        self.assertFalse(git.found)
        self.assertIn("below", git.problem)
