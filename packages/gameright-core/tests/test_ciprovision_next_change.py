"""The change-scoped provisioning derivation (issue #2844):
one run's provisioning set, derived from its change set and
its selection — Godot earned only by a selected suite under
a toolset declaring the program required, the exercise
scoped to the change's sets, the apt chain opened only by a
consumer standing in the run, and the full form standing
whenever no selection stands to derive from.

The fixture tree: alpha declares one set (heavy, over the
third-party wobble) and bundles deps manifests declaring
godot required and ffmpeg required; beta bundles godot
optional and declares no set. Alpha's engine test imports
wobble, so it is gated on alpha's set.
"""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(
    0, str(Path(__file__).resolve().parents[3] / "packages" / "gameright-prove" / "src")
)

from gameright.core.ciprovision.change import read_change_provisioning


def write(root: Path, rel: str, text: str) -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def pyproject(name: str, extras: str = "") -> str:
    text = f'[project]\nname = "{name}"\nversion = "0.1"\n'
    if extras:
        text += f"[project.optional-dependencies]\n{extras}\n"
    return text


def dep(name: str, required: bool) -> str:
    return (
        f"[{name}]\n"
        'kind = "program"\n'
        f"required = {'true' if required else 'false'}\n"
        f'find = ["{name}"]\n'
        f'needed_by = "the tests of {name}"\n'
        f'get = "Install {name}."\n'
    )


def make_tree(root: Path) -> Path:
    write(root, "pyproject.toml", pyproject("fixture-meta"))
    write(root, "deps/godot.toml", dep("godot", False))
    write(root, "tests/test_root.py", "")
    write(
        root,
        "packages/alpha/pyproject.toml",
        pyproject("fixture-alpha", extras='heavy = ["wobble>=1"]'),
    )
    write(root, "packages/alpha/src/alpha/__init__.py", "")
    write(
        root,
        "packages/alpha/src/alpha/engine.py",
        "def load():\n    import wobble\n    return wobble\n",
    )
    write(
        root,
        "packages/alpha/src/alpha/data/deps/godot.toml",
        dep("godot", True),
    )
    write(
        root,
        "packages/alpha/src/alpha/data/deps/ffmpeg.toml",
        dep("ffmpeg", True),
    )
    write(root, "packages/alpha/tests/test_engine.py", "import wobble\n")
    write(root, "packages/beta/pyproject.toml", pyproject("fixture-beta"))
    write(root, "packages/beta/src/beta/__init__.py", "")
    write(
        root,
        "packages/beta/src/beta/data/deps/godot.toml",
        dep("godot", False),
    )
    write(root, "packages/beta/tests/test_beta.py", "")
    return root


class ChangeProvisioningTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = make_tree(Path(self._tmp.name))

    def test_a_selection_under_no_required_owner_stands_godot_down(self):
        # The card's specimen form: a change whose selection
        # names none of the godot consumers pays no fetch,
        # no chain, and no exercise beyond its own sets —
        # and the proof's stood-down read names the program.
        prov = read_change_provisioning(
            self.root,
            ["packages/beta/src/beta/__init__.py"],
            {"packages/beta/tests"},
        )
        self.assertFalse(prov.godot)
        self.assertEqual(prov.stood_down, ("godot",))
        self.assertFalse(prov.apt)
        self.assertEqual(prov.exercise_sets, ())

    def test_a_godot_suite_in_the_selection_provisions_the_fetch(self):
        prov = read_change_provisioning(
            self.root,
            ["packages/alpha/src/alpha/engine.py"],
            {"packages/alpha/tests"},
        )
        self.assertTrue(prov.godot)
        self.assertEqual(prov.stood_down, ())
        # Alpha's suite consumes ffmpeg, an apt-provided
        # program, so the chain opens on the same read.
        self.assertTrue(prov.apt)
        # The exercise covers the set the selection's
        # gated suite names — alpha's heavy set alone.
        self.assertEqual(prov.exercise_sets, ("fixture-alpha[heavy]",))

    def test_a_touched_declaration_opens_its_own_sets(self):
        prov = read_change_provisioning(
            self.root,
            ["packages/alpha/pyproject.toml"],
            {"packages/beta/tests"},
        )
        self.assertEqual(prov.exercise_sets, ("fixture-alpha[heavy]",))
        self.assertFalse(prov.godot)

    def test_the_machinery_opens_every_set(self):
        prov = read_change_provisioning(
            self.root,
            ["packages/gameright-prove/src/gameright/prove/conddeps/scan.py"],
            {"packages/beta/tests"},
        )
        self.assertIsNone(prov.exercise_sets)

    def test_no_selection_provisions_in_full(self):
        # The push / dispatch form: no selection stands, so
        # the derivation returns the full form it always ran.
        prov = read_change_provisioning(self.root, None, None)
        self.assertTrue(prov.godot)
        self.assertTrue(prov.apt)
        self.assertIsNone(prov.exercise_sets)
        self.assertEqual(prov.stood_down, ())

    def test_an_unreadable_tree_provisions_in_full(self):
        prov = read_change_provisioning(
            self.root / "no-such-tree",
            ["packages/beta/src/beta/__init__.py"],
            {"packages/beta/tests"},
        )
        self.assertTrue(prov.godot)
        self.assertTrue(prov.apt)
        self.assertIsNone(prov.exercise_sets)
        self.assertIn("could not read", prov.lines[0])


if __name__ == "__main__":
    unittest.main()
