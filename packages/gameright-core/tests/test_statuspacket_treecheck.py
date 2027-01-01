"""The packet route's tree precondition (GR #3038): the handler
refuses on the standing of the tree its code stands in — stale,
dirty, or baseless — before the build's first read, so a refused
run writes nothing and moves no watermark; a tree standing at
its recorded origin/main, clean, runs whole.

The code tree is a fixture: a clone of a bare origin, so its
recorded origin/main is real git state the specimens move
deliberately. The seam is ``treecheck._code_tree``, patched to
the fixture; the handler's other seams are the kit's.
"""
from statuspacketkit import *  # noqa: F401,F403
import io
import subprocess
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock
from gameright.core import statuspacket
from gameright.core.cli import Context
from gameright.core.contract import Reporter
from gameright.core.registry import Registry
from gameright.core.statuspacket import treecheck
from statuspacketkit import (
    _current_published,
    _git,
    clean_gh,
    make_tree,
    read_state,
    seed_state,
)


def _run(*args):
    return subprocess.run(
        ["git", *args], capture_output=True, text=True, check=True
    ).stdout.strip()


def make_code_tree(base):
    """A clone standing at its recorded origin/main, clean —
    plus the seed repo the specimens advance the origin from.
    Returns (clone, seed)."""
    origin = base / "origin.git"
    _run("init", "--bare", "-b", "main", str(origin))
    seed = base / "seed"
    seed.mkdir()
    _git(seed, "init", "-b", "main")
    (seed / "code.txt").write_text("one\n", encoding="utf-8")
    _git(seed, "add", "code.txt")
    _git(seed, "commit", "-m", "one")
    _git(seed, "remote", "add", "origin", str(origin))
    _git(seed, "push", "origin", "main")
    clone = base / "code-tree"
    _run("clone", str(origin), str(clone))
    return clone, seed


def advance_origin(seed):
    """Move the origin one commit past the clone's head, and let
    the clone record it — its HEAD now stands behind its base."""
    (seed / "code.txt").write_text("two\n", encoding="utf-8")
    _git(seed, "add", "code.txt")
    _git(seed, "commit", "-m", "two")
    _git(seed, "push", "origin", "main")


class TreeCheckHandlerTests(unittest.TestCase):
    def setUp(self):
        self.tmp, self.root = make_tree()
        self.addCleanup(self.tmp.cleanup)
        self.clone, self.seed = make_code_tree(self.root / "trees")
        seed_state(self.root, {"default": {"acme/widgets": T0}})

    def run_handler(self, **arg_overrides):
        args = SimpleNamespace(
            root=str(self.root),
            requester="",
            repo=["acme/widgets"],
            mode="",
            read="",
            dry_run=False,
        )
        for key, value in arg_overrides.items():
            setattr(args, key, value)
        registry = Registry()
        definitions.register(registry)
        out = Reporter(io.StringIO())
        ctx = Context(registry.get("status", "packet"), args, out, registry)
        with mock.patch.object(
            treecheck, "_code_tree", lambda: self.clone
        ), mock.patch.object(found, "_gh", clean_gh()), mock.patch.object(
            statuspacket.ghseam, "_gh_on_path", lambda: True
        ), mock.patch.object(
            statustool, "_pypi_read", _current_published
        ):
            status, fields = statuspacket.packet(ctx)
        return status, fields, out.buffered

    def test_standing_tree_runs_whole(self):
        status, _fields, _lines = self.run_handler()
        self.assertEqual(status, "PASS")
        self.assertTrue((self.root / "status-packet.json").is_file())
        marks = read_state(self.root)
        self.assertNotEqual(marks["default"]["acme/widgets"], T0)

    def test_stale_tree_refuses_and_moves_nothing(self):
        advance_origin(self.seed)
        _run("-C", str(self.clone), "fetch", "origin")
        status, fields, lines = self.run_handler()
        self.assertEqual((status, fields["error"]), ("FAIL", "stale-tree"))
        self.assertTrue(any("stale" in line for line in lines), lines)
        self.assertTrue(
            any("Nothing was written" in line for line in lines), lines
        )
        self.assertFalse((self.root / "status-packet.json").exists())
        self.assertEqual(
            read_state(self.root), {"default": {"acme/widgets": T0}}
        )

    def test_dirty_tree_refuses_and_moves_nothing(self):
        (self.clone / "code.txt").write_text("wip\n", encoding="utf-8")
        status, fields, lines = self.run_handler()
        self.assertEqual((status, fields["error"]), ("FAIL", "dirty-tree"))
        self.assertTrue(any("not clean" in line for line in lines), lines)
        self.assertFalse((self.root / "status-packet.json").exists())
        self.assertEqual(
            read_state(self.root), {"default": {"acme/widgets": T0}}
        )

    def test_baseless_tree_refuses_and_moves_nothing(self):
        plain = self.root / "baseless"
        plain.mkdir()
        _git(plain, "init", "-b", "main")
        (plain / "code.txt").write_text("one\n", encoding="utf-8")
        _git(plain, "add", "code.txt")
        _git(plain, "commit", "-m", "one")
        self.clone = plain
        status, fields, lines = self.run_handler()
        self.assertEqual((status, fields["error"]), ("FAIL", "no-base"))
        self.assertTrue(
            any("records no origin/main" in line for line in lines), lines
        )
        self.assertFalse((self.root / "status-packet.json").exists())
        self.assertEqual(
            read_state(self.root), {"default": {"acme/widgets": T0}}
        )

    def test_dry_run_refuses_on_a_stale_tree_too(self):
        advance_origin(self.seed)
        _run("-C", str(self.clone), "fetch", "origin")
        status, fields, _lines = self.run_handler(dry_run=True)
        self.assertEqual((status, fields["error"]), ("FAIL", "stale-tree"))
        self.assertEqual(
            read_state(self.root), {"default": {"acme/widgets": T0}}
        )


class CodeTreeDerivationTests(unittest.TestCase):
    """The derivation reads the module's own place: a source-layout
    path inside a checkout names that checkout; any other shape —
    a packaged install's site-packages above all — names none, so
    the gate has no object and the run proceeds."""

    def setUp(self):
        self.tmp, self.root = make_tree()
        self.addCleanup(self.tmp.cleanup)

    def derive_from(self, file_path):
        with mock.patch.object(treecheck, "__file__", str(file_path)):
            return treecheck._code_tree()

    def test_source_layout_in_a_checkout_names_the_tree(self):
        tree = self.root / "coupled"
        module = (
            tree
            / "packages" / "gameright-core" / "src" / "gameright"
            / "core" / "statuspacket" / "treecheck.py"
        )
        module.parent.mkdir(parents=True)
        (tree / ".git").mkdir()
        self.assertEqual(self.derive_from(module), tree)

    def test_source_layout_without_a_git_entry_names_none(self):
        tree = self.root / "plain"
        module = (
            tree
            / "packages" / "gameright-core" / "src" / "gameright"
            / "core" / "statuspacket" / "treecheck.py"
        )
        module.parent.mkdir(parents=True)
        self.assertIsNone(self.derive_from(module))

    def test_a_packaged_install_names_none(self):
        module = (
            self.root
            / "venv" / "lib" / "python3.12" / "site-packages"
            / "gameright" / "core" / "statuspacket" / "treecheck.py"
        )
        module.parent.mkdir(parents=True)
        self.assertIsNone(self.derive_from(module))


if __name__ == "__main__":
    unittest.main()
