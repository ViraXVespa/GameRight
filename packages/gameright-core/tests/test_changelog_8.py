from changelogkit import *  # noqa: F401,F403
import os
import tempfile
import types
import unittest
from pathlib import Path
from gameright.core import changelog as cl
from gameright.core.found import RootRefusal
from changelogkit import ENTRY_PATCH_QUIET, LEGACY_CHANGELOG, make_full_repo, make_repo


class StampDiscoveryTests(unittest.TestCase):
    def test_discovery_finds_every_version_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_full_repo(Path(tmp))
            found = {
                p.relative_to(root).as_posix()
                for p in cl.discover_version_files(root)
            }
            self.assertEqual(
                found,
                {
                    "pyproject.toml",
                    "src/wdbtools/__init__.py",
                    "packages/alpha/pyproject.toml",
                    "packages/alpha/src/alpha/__init__.py",
                    "packages/beta/pyproject.toml",
                },
            )

    def test_assemble_stamps_every_discovered_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_full_repo(
                Path(tmp), {"0.1.1-small-fix.md": ENTRY_PATCH_QUIET}
            )
            version, _ships, _count, _section = cl.assemble(
                root, "2026-12-07", version=cl.Version(0, 1, 1)
            )
            self.assertEqual(version, cl.Version(0, 1, 1))
            lockstep = cl.version_lockstep(root)
            self.assertEqual(set(lockstep.values()), {cl.Version(0, 1, 1)})

    def test_lockstep_reports_a_desync(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_full_repo(Path(tmp))
            stray = root / "packages" / "beta" / "pyproject.toml"
            stray.write_text(
                '[project]\nname = "beta"\nversion = "0.9.9"\n', encoding="utf-8"
            )
            lockstep = cl.version_lockstep(root)
            self.assertGreater(len(set(lockstep.values())), 1)

    def test_assemble_stamps_the_metapackage_pins(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_full_repo(
                Path(tmp), {"0.1.1-small-fix.md": ENTRY_PATCH_QUIET}
            )
            pyproject = root / "pyproject.toml"
            text = pyproject.read_text(encoding="utf-8")
            text = text.replace(
                'version = "0.1.0"',
                'version = "0.1.0"\n'
                'dependencies = ["gameright-alpha==0.1.0", "gameright-beta==0.1.0"]',
            )
            pyproject.write_text(text, encoding="utf-8")
            version, _ships, _count, _section = cl.assemble(
                root, "2026-12-07", version=cl.Version(0, 1, 1)
            )
            self.assertEqual(version, cl.Version(0, 1, 1))
            pins = cl.metapackage_pins(root)
            self.assertEqual(
                pins,
                {
                    "gameright-alpha": cl.Version(0, 1, 1),
                    "gameright-beta": cl.Version(0, 1, 1),
                },
            )
            lockstep = cl.version_lockstep(root)
            self.assertEqual(set(lockstep.values()), {cl.Version(0, 1, 1)})

    def test_pins_carrying_extras_read_and_stamp_whole(self):
        # GR #3076's complete-install form: a pin may carry an
        # extras bracket ("gameright-alpha[postgres]==0.1.0").
        # The pin read names the distribution without the
        # bracket, and the stamper's rewrite moves the version
        # while the bracket stands.
        with tempfile.TemporaryDirectory() as tmp:
            root = make_full_repo(
                Path(tmp), {"0.1.1-small-fix.md": ENTRY_PATCH_QUIET}
            )
            pyproject = root / "pyproject.toml"
            text = pyproject.read_text(encoding="utf-8")
            text = text.replace(
                'version = "0.1.0"',
                'version = "0.1.0"\n'
                'dependencies = ["gameright-alpha[postgres]==0.1.0", '
                '"gameright-beta==0.1.0"]',
            )
            pyproject.write_text(text, encoding="utf-8")
            pins = cl.metapackage_pins(root)
            self.assertEqual(
                pins,
                {
                    "gameright-alpha": cl.Version(0, 1, 0),
                    "gameright-beta": cl.Version(0, 1, 0),
                },
            )
            version, _ships, _count, _section = cl.assemble(
                root, "2026-12-07", version=cl.Version(0, 1, 1)
            )
            self.assertEqual(version, cl.Version(0, 1, 1))
            stamped = pyproject.read_text(encoding="utf-8")
            self.assertIn('"gameright-alpha[postgres]==0.1.1"', stamped)
            self.assertIn('"gameright-beta==0.1.1"', stamped)

    def test_lockstep_reports_a_stale_pin(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_full_repo(Path(tmp))
            pyproject = root / "pyproject.toml"
            text = pyproject.read_text(encoding="utf-8")
            text = text.replace(
                'version = "0.1.0"',
                'version = "0.1.0"\ndependencies = ["gameright-alpha==0.0.9"]',
            )
            pyproject.write_text(text, encoding="utf-8")
            lockstep = cl.version_lockstep(root)
            self.assertEqual(
                lockstep["pyproject.toml#gameright-alpha"], cl.Version(0, 0, 9)
            )
            self.assertGreater(len(set(lockstep.values())), 1)


class RealTreeLockstepTests(unittest.TestCase):
    def test_checkout_versions_agree(self):
        root = Path(__file__).resolve().parents[3]
        lockstep = cl.version_lockstep(root)
        # The version files the old hard-coded stamp list missed —
        # gameright-core's own pyproject among them (step-7 audit).
        for rel in (
            "packages/gameright-core/pyproject.toml",
            # godot-qa folded into gameright-godot in step 5: its
            # pyproject is gone; the import package's __init__ is
            # discovered at its folded home.
            "packages/gameright-godot/pyproject.toml",
            "packages/gameright-godot/src/godot_qa/__init__.py",
            "packages/gameright-img/pyproject.toml",
        ):
            self.assertIn(rel, lockstep)
        self.assertNotIn(None, lockstep.values())
        self.assertEqual(len(set(lockstep.values())), 1, lockstep)

    def test_checkout_metapackage_pins_agree(self):
        root = Path(__file__).resolve().parents[3]
        pins = cl.metapackage_pins(root)
        # Every toolset the metapackage depends on is pinned, and
        # every pin sits on the unified version.
        self.assertEqual(
            set(pins),
            {
                "gameright-core", "gameright-doc", "gameright-media",
                "gameright-look", "gameright-prove", "gameright-img",
                "gameright-godot", "gameright-godot-shot", "gameright-signal",
            },
        )
        lockstep = cl.version_lockstep(root)
        for name, pinned in pins.items():
            self.assertEqual(lockstep[f"pyproject.toml#{name}"], pinned)
        self.assertEqual(len(set(lockstep.values())), 1, lockstep)


class ResolveRootTests(unittest.TestCase):
    """_resolve_root is found._root's resolution now (issue #137):
    the private walk from this file to the changelog layout, with
    its counted-parent fallback, invented a pip install's
    site-packages as the tree. What remains is the shared rule —
    the tree the working directory stands in, or a plain refusal."""

    def ctx(self):
        return types.SimpleNamespace(args=types.SimpleNamespace(root=None))

    def setUp(self):
        self._cwd = os.getcwd()
        self._tmp = tempfile.TemporaryDirectory()
        # Registered in this order, the cleanups run reversed
        # (addCleanup is LIFO): the working directory is
        # restored before the temp tree is removed. The
        # with-block form removed the tree from inside the
        # test, while the process still stood in it — a
        # removal Windows refuses (WinError 32), where the
        # restore registered in setUp came too late.
        self.addCleanup(self._tmp.cleanup)
        self.addCleanup(os.chdir, self._cwd)

    def test_resolves_the_tree_the_working_directory_stands_in(self):
        # make_repo's shape carries no .git and no design/ —
        # the changelog layout itself is the marker.
        root = make_repo(Path(self._tmp.name) / "repo")
        nested = root / "changelog" / "unreleased"
        os.chdir(nested)
        self.assertEqual(cl._resolve_root(self.ctx()), root.resolve())

    def test_refuses_outside_any_tree(self):
        os.chdir(self._tmp.name)
        with self.assertRaises(RootRefusal):
            cl._resolve_root(self.ctx())


class MigrationTests(unittest.TestCase):
    def test_migrated_record_is_not_counted_as_a_new_entry(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_repo(
                Path(tmp),
                {
                    # Summary matches the legacy bullet (normalized).
                    "0.2.0-context-command.md": (
                        "bump: minor\nship: yes\nkind: added\n\n"
                        "A new thing landed.\nIt spans two lines.\n"
                    ),
                    "0.2.0-changelog-mechanics.md": (
                        "bump: minor\nship: no\nkind: added\n\nMechanics.\n"
                    ),
                },
            )
            (root / "CHANGELOG.md").write_text(LEGACY_CHANGELOG, encoding="utf-8")
            diff = (
                "A\tchangelog/unreleased/0.2.0-context-command.md\n"
                "A\tchangelog/unreleased/0.2.0-changelog-mechanics.md\n"
                "M\tCHANGELOG.md\n"
            )
            cs = cl.gather_changeset(root, diff, None)
            self.assertEqual(
                [e.name for e in cs.migrated], ["0.2.0-context-command.md"]
            )
            verdict = cl.check_changeset(cs)
            self.assertTrue(verdict.ok, verdict.problems)
            self.assertEqual(verdict.migrated, 1)
