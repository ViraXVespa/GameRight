"""Prove static-check tests for the half that stays in the root
distribution until step 5: script-cap and the group's dispatch
surface.

The generic half's tests (contracts, catalogs, load-graph, docs-size,
selftests, the prove umbrella) live in packages/gameright-prove/tests,
mirroring the step-4 split; the gates' tests are in test_gates.py and
the godot-qa bridges' in test_godot_qa_package.py."""
import io
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "packages" / "gameright-core" / "src"))

from gameright.core import cli
from wdbtools.prove import script_cap

REPO_ROOT = Path(__file__).resolve().parents[1]


def write(root: Path, rel: str, text: str) -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


class ScriptCapTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)

    def test_clean_tree_passes(self):
        write(self.root, "scripts/a.gd", "extends Node\n")
        write(self.root, "scripts/deep/b.gd", "extends Node\n")
        found = script_cap(self.root)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["checked"], 2)

    def test_duplicate_basename_any_casing_fails(self):
        write(self.root, "scripts/x/foo.gd", "extends Node\n")
        write(self.root, "scripts/y/FOO.gd", "extends Node\n")
        found = script_cap(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["dupes"], 1)
        self.assertTrue(any(line.startswith("DUPE") for line in found.lines))

    def test_stray_outside_scripts_fails_but_tools_is_fine(self):
        write(self.root, "scripts/a.gd", "extends Node\n")
        write(self.root, "tools/util.gd", "extends Node\n")
        write(self.root, "scenes/door.gd", "extends Node\n")
        found = script_cap(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["stray"], 1)
        self.assertTrue(any("scenes/door.gd" in line for line in found.lines))

    def test_oversize_fails_and_a_bigger_limit_passes(self):
        write(self.root, "scripts/big.gd", "#" * 10_000)
        found = script_cap(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["over"], 1)
        self.assertEqual(script_cap(self.root, limit=20_000).status, "PASS")

    def test_vendored_addons_are_not_capped_or_duped(self):
        write(self.root, "scripts/a.gd", "extends Node\n")
        write(self.root, "addons/plugin/big.gd", "#" * 20_000)
        write(self.root, "addons/plugin/a.gd", "extends Node\n")
        found = script_cap(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["vendored"], 2)
        self.assertEqual(found.fields["checked"], 1)

    def test_no_scripts_degrades_to_info(self):
        write(self.root, "README.md", "hi\n")
        self.assertEqual(script_cap(self.root).status, "INFO")

    def test_missing_root_degrades_to_info(self):
        self.assertEqual(script_cap(self.root / "gone").status, "INFO")


class DispatchTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.log_root = self._tmp.name
        self.tree = Path(self._tmp.name) / "tree"
        self.tree.mkdir()
        write(self.tree, "scripts/a.gd", "extends Node\n")

    def run_cli(self, argv):
        stream = io.StringIO()
        code = cli.main(argv, stream=stream, log_root=Path(self.log_root))
        return code, stream.getvalue().splitlines()

    def test_prove_group_lists_the_new_commands(self):
        code, lines = self.run_cli(["prove"])
        self.assertEqual(code, 0)
        for name in ("contracts", "catalogs", "script-cap", "load-graph",
                     "docs-size", "selftests", "prove"):
            self.assertTrue(any(f"gameright prove {name}" in line for line in lines), name)

    def test_script_cap_dispatches_and_passes(self):
        code, lines = self.run_cli(["prove", "script-cap", "--root", str(self.tree)])
        self.assertEqual(code, 0)
        self.assertTrue(lines[-1].startswith("RESULT PASS"))

    def test_failing_check_exits_1(self):
        write(self.tree, "scripts/A.gd", "extends Node\n")
        code, lines = self.run_cli(["prove", "script-cap", "--root", str(self.tree)])
        self.assertEqual(code, 1)
        self.assertTrue(lines[-1].startswith("RESULT FAIL"))


if __name__ == "__main__":
    unittest.main()
