"""The deps proof's stood-down read (issue #2844): a program
the run's provisioning derivation stood down is reported as
stood down on the derivation, never counted missing — the
CI tests job passes the derivation's set, so a run opening
the apt chain without a Godot consumer does not fail on the
dep no running suite consumes. Unnamed, the proof judges
exactly as it always has.
"""
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from depskit import *  # noqa: F401,F403
from gameright.core import deps
from depskit import PLANT_TEXT, PYTHON_ONLY_TEXT, _FakeOut


class _StoodDownCtx:
    """A handler ctx carrying --root and --stood-down (the
    CLI's shape, the derivation's naming standing in the
    second)."""

    def __init__(self, root, stood_down=""):
        self.out = _FakeOut()
        self.args = type(
            "Args", (), {"root": root, "stood_down": stood_down}
        )()


class StoodDownTests(unittest.TestCase):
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
        self.tree = self.base / "tree"
        self.tree.mkdir()
        (self.tree / deps.MANIFEST_NAME).write_text(
            PLANT_TEXT, encoding="utf-8"
        )

    def test_a_stood_down_program_reads_stood_down_not_missing(self):
        ctx = _StoodDownCtx(
            str(self.tree), stood_down="planted-missing-program-zzz"
        )
        status, fields = deps.deps(ctx)
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["missing_required"], 0)
        self.assertEqual(fields["stood_down"], 1)
        self.assertTrue(
            any(
                line.startswith("stood down  planted-missing-program-zzz")
                for line in ctx.out.lines
            ),
            ctx.out.lines,
        )

    def test_unnamed_the_same_program_fails_as_it_always_has(self):
        ctx = _StoodDownCtx(str(self.tree))
        status, fields = deps.deps(ctx)
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["missing_required"], 1)
        self.assertEqual(fields["stood_down"], 0)


if __name__ == "__main__":
    unittest.main()
