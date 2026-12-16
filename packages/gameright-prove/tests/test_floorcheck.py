"""``gameright prove floor-check`` (issue #843): the
declared language-version floors, honored per surface.
Fixture trees in temp dirs: a floor honored, grammar
newer than the floor, a catalogued name and kwarg, a
per-package floor, a CI pin below the lowest floor, a
Godot pin below its floor, an unreadable declaration,
and the undeclared tree's INFO. No test touches the
network or a real interpreter beyond the host's parser.
"""
import io
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))

from gameright.core import cli
from gameright.prove.floorcheck import check_source, floor_check, godot_floor, python_floor


def make_tree(files: dict[str, str]) -> tempfile.TemporaryDirectory:
    tmp = tempfile.TemporaryDirectory()
    root = Path(tmp.name)
    for rel, text in files.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return tmp


PYPROJECT = '[project]\nname = "x"\nrequires-python = ">=3.11"\n'


class DeclarationTests(unittest.TestCase):
    def test_python_floor_reads_the_greater_equal(self):
        self.assertEqual(python_floor(PYPROJECT), ((3, 11), True))

    def test_python_floor_names_a_declaration_without_one(self):
        floor, declared = python_floor('[project]\nrequires-python = "~=3.11"\n')
        self.assertEqual((floor, declared), (None, True))

    def test_no_requires_python_is_no_declaration(self):
        self.assertEqual(python_floor('[project]\nname = "x"\n'), (None, False))

    def test_godot_floor_reads_the_feature_version(self):
        text = 'config/features=PackedStringArray("4.2", "GL Compatibility")\n'
        self.assertEqual(godot_floor(text), (4, 2))
        self.assertIsNone(godot_floor("config_version=5\n"))


class SourceTests(unittest.TestCase):
    def test_grammar_newer_than_the_floor_fails(self):
        problems = check_source("type Alias = int\n", "x.py", (3, 11))
        self.assertEqual(len(problems), 1)
        self.assertIn("grammar", problems[0])

    def test_a_catalogued_name_fails(self):
        problems = check_source(
            "import itertools\n\nx = itertools.batched([1, 2], 2)\n", "x.py", (3, 11)
        )
        self.assertTrue(any("itertools.batched" in p for p in problems))

    def test_a_catalogued_name_passes_at_its_own_version(self):
        problems = check_source(
            "import itertools\n\nx = itertools.batched([1, 2], 2)\n", "x.py", (3, 12)
        )
        self.assertEqual(problems, [])

    def test_a_catalogued_kwarg_fails(self):
        problems = check_source(
            "from pathlib import Path\n\nt = Path('a').read_text(newline='')\n",
            "x.py", (3, 12),
        )
        self.assertTrue(any("read_text" in p and "3.13" in p for p in problems))

    def test_a_local_name_spelling_the_same_is_not_flagged(self):
        problems = check_source(
            "batched = [1, 2]\nprint(batched)\n", "x.py", (3, 11)
        )
        self.assertEqual(problems, [])


class TreeTests(unittest.TestCase):
    def test_a_tree_honoring_its_floor_passes(self):
        files = {
            "pyproject.toml": PYPROJECT,
            "src/tool.py": "import itertools\nprint(list(itertools.chain([1])))\n",
        }
        with make_tree(files) as root:
            found = floor_check(Path(root))
        self.assertEqual(found.status, "PASS", found.lines)

    def test_a_violation_names_its_surface_and_file(self):
        files = {
            "pyproject.toml": PYPROJECT,
            "src/tool.py": "import itertools\nx = itertools.batched([1], 1)\n",
        }
        with make_tree(files) as root:
            found = floor_check(Path(root))
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("src/tool.py" in line for line in found.lines))

    def test_a_package_floor_judges_its_own_subtree(self):
        files = {
            "pyproject.toml": '[project]\nname = "root"\nrequires-python = ">=3.12"\n',
            "root_tool.py": "import itertools\nx = itertools.batched([1], 1)\n",
            "packages/old/pyproject.toml":
                '[project]\nname = "old"\nrequires-python = ">=3.11"\n',
            "packages/old/tool.py":
                "import itertools\nx = itertools.batched([1], 1)\n",
        }
        with make_tree(files) as root:
            found = floor_check(Path(root))
        self.assertEqual(found.status, "FAIL")
        named = [line for line in found.lines if "tool.py" in line or "root_tool" in line]
        self.assertEqual(len(named), 1)
        self.assertIn("packages/old/tool.py", named[0])

    def test_a_ci_pin_below_the_lowest_floor_fails(self):
        files = {
            "pyproject.toml": PYPROJECT,
            "tool.py": "print('hi')\n",
            ".github/workflows/ci.yml":
                "jobs:\n  t:\n    steps:\n      - uses: actions/setup-python@v5\n"
                "        with:\n          python-version: \"3.10\"\n",
        }
        with make_tree(files) as root:
            found = floor_check(Path(root))
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("ci.yml" in line and "3.10" in line for line in found.lines))

    def test_a_ci_matrix_at_the_floor_passes(self):
        files = {
            "pyproject.toml": PYPROJECT,
            "tool.py": "print('hi')\n",
            ".github/workflows/ci.yml":
                "jobs:\n  t:\n    steps:\n      - uses: actions/setup-python@v5\n"
                "        with:\n          python-version: \"3.11\"\n",
        }
        with make_tree(files) as root:
            found = floor_check(Path(root))
        self.assertEqual(found.status, "PASS", found.lines)

    def test_a_godot_pin_below_its_floor_fails(self):
        files = {
            "project.godot": 'config/features=PackedStringArray("4.3", "GL")\n',
            ".github/workflows/ci.yml":
                "env:\n  GODOT_VERSION: \"4.1\"\njobs: {}\n",
        }
        with make_tree(files) as root:
            found = floor_check(Path(root))
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("Godot pin" in line for line in found.lines))

    def test_an_unreadable_floor_declaration_is_named(self):
        files = {
            "pyproject.toml": '[project]\nrequires-python = "~=3.11"\n',
            "tool.py": "print('hi')\n",
        }
        with make_tree(files) as root:
            found = floor_check(Path(root))
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("cannot be honored" in line for line in found.lines))

    def test_no_declaration_anywhere_is_info(self):
        with make_tree({"tool.py": "print('hi')\n"}) as root:
            found = floor_check(Path(root))
        self.assertEqual(found.status, "INFO")
        self.assertEqual(found.fields["state"], "undeclared")


class DispatchTests(unittest.TestCase):
    def run_cli(self, argv):
        with tempfile.TemporaryDirectory() as log_root:
            stream = io.StringIO()
            code = cli.main(argv, stream=stream, log_root=Path(log_root))
        return code, stream.getvalue().splitlines()

    def test_floor_check_dispatches(self):
        files = {"pyproject.toml": PYPROJECT, "tool.py": "print('hi')\n"}
        with make_tree(files) as root:
            code, lines = self.run_cli(
                ["prove", "floor-check", "--root", root]
            )
        self.assertEqual(code, 0)
        self.assertTrue(lines[-1].startswith("RESULT PASS"))


if __name__ == "__main__":
    unittest.main()
