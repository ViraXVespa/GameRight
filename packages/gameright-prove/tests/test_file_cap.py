"""Prove file-cap tests (issue #101): the file_types config parser,
the per-type cap builder, and the prove umbrella's selection.

file-cap is the generic surface beside the Godot toolset's
script-cap: a tree declares its file types (name, extensions, an
independent limit per type) in design/routes.yaml, and the check
caps those types' files under the tree's code roots. script-cap's
own tests live with the Godot toolset; these cover the generic
half only."""
import io
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))

from gameright.core import cli
from gameright.core.found import FILE_CAP_BYTES, file_types
from gameright.prove.prove import file_cap, prove_diff


def write(root: Path, rel: str, text: str) -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def sized(root: Path, rel: str, size: int) -> Path:
    return write(root, rel, "x" * size)


def git(root: Path, *argv: str) -> None:
    subprocess.run(
        ["git", "-C", str(root), *argv], check=True, capture_output=True, text=True
    )


PY_ROUTES = (
    "code_roots: [src]\n"
    "file_types:\n"
    "  python:\n"
    "    extensions: [.py]\n"
    "    limit: 100\n"
)


class FileTypesConfigTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)

    def _types(self, routes_text: str | None):
        if routes_text is not None:
            write(self.root, "design/routes.yaml", routes_text)
        return file_types(self.root)

    def test_defaults_when_no_routes_file(self):
        types, problem = self._types(None)
        self.assertEqual(problem, "")
        self.assertEqual(
            types,
            [("python", (".py",), FILE_CAP_BYTES),
             ("gdscript", (".gd",), FILE_CAP_BYTES)],
        )

    def test_defaults_when_routes_declare_no_file_types(self):
        types, problem = self._types("code_roots: [src]\n")
        self.assertEqual(problem, "")
        self.assertEqual([name for name, _e, _l in types], ["python", "gdscript"])

    def test_declared_set_replaces_defaults_wholesale(self):
        types, problem = self._types(PY_ROUTES)
        self.assertEqual(problem, "")
        self.assertEqual(types, [("python", (".py",), 100)])

    def test_declared_type_without_limit_gets_the_default(self):
        types, problem = self._types(
            "file_types:\n  rust:\n    extensions: [.rs]\n"
        )
        self.assertEqual(problem, "")
        self.assertEqual(types, [("rust", (".rs",), FILE_CAP_BYTES)])

    def test_unknown_key_refused(self):
        _types, problem = self._types(
            "file_types:\n  python:\n    extensions: [.py]\n    owner: bot\n"
        )
        self.assertIn("unknown key", problem)
        self.assertIn("owner", problem)

    def test_non_numeric_limit_refused(self):
        _types, problem = self._types(
            "file_types:\n  python:\n    extensions: [.py]\n    limit: lots\n"
        )
        self.assertIn("not a number of bytes", problem)

    def test_negative_limit_refused(self):
        _types, problem = self._types(
            "file_types:\n  python:\n    extensions: [.py]\n    limit: -5\n"
        )
        self.assertIn("negative", problem)

    def test_extension_without_a_dot_refused(self):
        _types, problem = self._types(
            "file_types:\n  python:\n    extensions: [py]\n"
        )
        self.assertIn("does not start with a dot", problem)

    def test_duplicate_type_names_refused(self):
        # parse_routes builds a mapping, so the second python would
        # silently replace the first; the declaration is refused
        # instead of the cap running over half of it.
        _types, problem = self._types(
            "file_types:\n"
            "  python:\n"
            "    extensions: [.py]\n"
            "  python:\n"
            "    extensions: [.py]\n"
            "    limit: 5\n"
        )
        self.assertIn("more than once", problem)
        self.assertIn("python", problem)

    def test_scalar_extensions_refused(self):
        _types, problem = self._types(
            "file_types:\n  python:\n    extensions: .py\n"
        )
        self.assertIn("must declare extensions as a list", problem)

    def test_type_that_is_not_a_mapping_refused(self):
        _types, problem = self._types("file_types:\n  python: [.py]\n")
        self.assertIn("must be a mapping", problem)

    def test_unreadable_routes_are_a_problem_not_defaults(self):
        _types, problem = self._types("file_types: [python\n")
        self.assertNotEqual(problem, "")


class FileCapTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)

    def test_python_tree_under_cap_passes(self):
        write(self.root, "design/routes.yaml", PY_ROUTES)
        sized(self.root, "src/small.py", 50)
        found = file_cap(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["checked"], 1)
        self.assertEqual(found.fields["over"], 0)

    def test_over_cap_fails_naming_file_size_and_limit(self):
        write(self.root, "design/routes.yaml", PY_ROUTES)
        sized(self.root, "src/big.py", 5_000)
        found = file_cap(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["over"], 1)
        self.assertTrue(
            any("src/big.py" in line and "5000" in line and "100" in line
                for line in found.lines),
            found.lines,
        )

    def test_independent_limits_per_type(self):
        write(
            self.root,
            "design/routes.yaml",
            "code_roots: [src]\n"
            "file_types:\n"
            "  python:\n"
            "    extensions: [.py]\n"
            "    limit: 100\n"
            "  gdscript:\n"
            "    extensions: [.gd]\n"
            "    limit: 100000\n",
        )
        sized(self.root, "src/mid.py", 500)   # over python's 100
        sized(self.root, "src/mid.gd", 500)   # under gdscript's 100000
        found = file_cap(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["over"], 1)
        self.assertTrue(any("mid.py" in line for line in found.lines))
        self.assertFalse(any("OVER" in line and "mid.gd" in line
                             for line in found.lines))

    def test_duplicate_basenames_within_a_type_fail(self):
        write(self.root, "design/routes.yaml", PY_ROUTES)
        sized(self.root, "src/a/util.py", 10)
        sized(self.root, "src/b/util.py", 10)
        found = file_cap(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["dupes"], 1)
        self.assertTrue(any("DUPE" in line and "util.py" in line
                            for line in found.lines))

    def test_same_basename_in_different_types_is_not_a_dupe(self):
        write(
            self.root,
            "design/routes.yaml",
            "code_roots: [src]\n"
            "file_types:\n"
            "  python:\n"
            "    extensions: [.py]\n"
            "  gdscript:\n"
            "    extensions: [.gd]\n",
        )
        sized(self.root, "src/a/util.py", 10)
        sized(self.root, "src/b/util.gd", 10)
        found = file_cap(self.root)
        self.assertEqual(found.status, "PASS", found.lines)

    def test_default_set_caps_python_and_gdscript_at_10000(self):
        # No routes file at all: the defaults apply, under the
        # default code roots (scripts/, tools/data/).
        sized(self.root, "scripts/small.py", 50)
        sized(self.root, "scripts/big.gd", FILE_CAP_BYTES + 1)
        found = file_cap(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["checked"], 2)
        self.assertTrue(any("big.gd" in line for line in found.lines))
        self.assertFalse(any("OVER" in line and "small.py" in line
                             for line in found.lines))

    def test_declared_set_replaces_defaults_for_the_check(self):
        # Only python declared, with a generous limit: the huge .gd
        # file is not capped at all — declaring file_types replaces
        # the default set wholesale.
        write(
            self.root,
            "design/routes.yaml",
            "code_roots: [src]\n"
            "file_types:\n"
            "  python:\n"
            "    extensions: [.py]\n"
            "    limit: 100000\n",
        )
        sized(self.root, "src/small.py", 50)
        sized(self.root, "src/huge.gd", 50_000)
        found = file_cap(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["checked"], 1)

    def test_files_outside_the_code_roots_are_not_checked(self):
        # The universe is the code roots, full stop: no stray rule,
        # and nothing outside them is capped either.
        write(self.root, "design/routes.yaml", PY_ROUTES)
        sized(self.root, "src/small.py", 50)
        sized(self.root, "elsewhere/big.py", 50_000)
        found = file_cap(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["checked"], 1)

    def test_empty_universe_is_info_never_a_vacuous_pass(self):
        write(self.root, "design/routes.yaml", PY_ROUTES)
        write(self.root, "src/readme.txt", "no code here\n")
        found = file_cap(self.root)
        self.assertEqual(found.status, "INFO")
        self.assertEqual(found.fields["checked"], 0)
        self.assertTrue(any("examined nothing" in line for line in found.lines))

    def test_a_type_with_no_files_contributes_nothing(self):
        write(
            self.root,
            "design/routes.yaml",
            "code_roots: [src]\n"
            "file_types:\n"
            "  python:\n"
            "    extensions: [.py]\n"
            "    limit: 100\n"
            "  rust:\n"
            "    extensions: [.rs]\n",
        )
        sized(self.root, "src/small.py", 50)
        found = file_cap(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["types"], 2)
        self.assertEqual(found.fields["checked"], 1)

    def test_type_flag_limits_the_run_to_one_type(self):
        write(
            self.root,
            "design/routes.yaml",
            "code_roots: [src]\n"
            "file_types:\n"
            "  python:\n"
            "    extensions: [.py]\n"
            "    limit: 100\n"
            "  gdscript:\n"
            "    extensions: [.gd]\n"
            "    limit: 100\n",
        )
        sized(self.root, "src/small.py", 50)
        sized(self.root, "src/big.gd", 5_000)
        found = file_cap(self.root, type_name="python")
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["checked"], 1)
        # Control: the unfiltered run fails on the .gd file.
        self.assertEqual(file_cap(self.root).status, "FAIL")

    def test_unknown_type_flag_refused(self):
        write(self.root, "design/routes.yaml", PY_ROUTES)
        found = file_cap(self.root, type_name="rust")
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "unknown-type")
        self.assertTrue(any("python" in line for line in found.lines))

    def test_limit_overrides_the_selected_types_cap(self):
        write(self.root, "design/routes.yaml", PY_ROUTES)
        sized(self.root, "src/mid.py", 500)
        self.assertEqual(file_cap(self.root).status, "FAIL")
        found = file_cap(self.root, type_name="python", limit=1_000)
        self.assertEqual(found.status, "PASS", found.lines)
        found = file_cap(self.root, type_name="python", limit=200)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("cap 200" in line for line in found.lines))

    def test_limit_without_type_is_refused(self):
        write(self.root, "design/routes.yaml", PY_ROUTES)
        sized(self.root, "src/small.py", 50)
        found = file_cap(self.root, limit=1_000)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "limit-without-type")
        self.assertIn("--type", found.lines[0])

    def test_negative_limit_is_refused(self):
        write(self.root, "design/routes.yaml", PY_ROUTES)
        found = file_cap(self.root, type_name="python", limit=-1)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "negative-limit")

    def test_malformed_config_fails_before_any_checking(self):
        write(
            self.root,
            "design/routes.yaml",
            "code_roots: [src]\n"
            "file_types:\n"
            "  python:\n"
            "    extensions: [py]\n",
        )
        sized(self.root, "src/big.py", 50_000)
        found = file_cap(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "file-types-unreadable")
        self.assertEqual(found.fields["checked"], 0)

    def test_missing_root_degrades_to_info(self):
        self.assertEqual(file_cap(self.root / "gone").status, "INFO")


class ProveDiffFileCapTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        git(self.root, "init", "-q")
        git(self.root, "config", "user.email", "test@example.com")
        git(self.root, "config", "user.name", "Test")
        write(self.root, ".gitignore", "__pycache__/\n")

    def _commit_base(self, routes: str) -> None:
        write(self.root, "design/routes.yaml", routes)
        sized(self.root, "src/base.py", 10)
        git(self.root, "add", "-A")
        git(self.root, "commit", "-qm", "base")

    def test_configured_extension_change_selects_file_cap(self):
        self._commit_base(PY_ROUTES)
        sized(self.root, "src/big.py", 5_000)
        found = prove_diff(self.root, timeout=60)
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertTrue(any("check file-cap: FAIL" in line for line in found.lines))

    def test_python_change_under_the_default_types_selects_file_cap(self):
        # No file_types declared: the defaults make .py a configured
        # extension, so a .py change selects file-cap (and it passes
        # on a small file under the default roots — the tree's code
        # lives in scripts/ here, the default root).
        write(self.root, ".gitignore", "__pycache__/\n")
        sized(self.root, "scripts/base.py", 10)
        git(self.root, "add", "-A")
        git(self.root, "commit", "-qm", "base")
        sized(self.root, "scripts/new.py", 20)
        found = prove_diff(self.root, timeout=60)
        self.assertTrue(any("check file-cap: PASS" in line for line in found.lines),
                        found.lines)

    def test_gd_change_is_not_double_run_by_file_cap(self):
        # The .gd overlap is script-cap's selection (the Godot
        # toolset's, reached or degraded in the umbrella); file-cap
        # does not also run on it — here the .gd file is over the
        # default cap, so a file-cap run would FAIL the umbrella,
        # while script-cap (stubbed absent via the working tree
        # carrying no Godot side in this fixture's registry view)
        # must be the only cap verdict.
        write(self.root, "design/routes.yaml", "code_roots: [scripts]\n")
        sized(self.root, "scripts/base.gd", 10)
        git(self.root, "add", "-A")
        git(self.root, "commit", "-qm", "base")
        sized(self.root, "scripts/big.gd", FILE_CAP_BYTES + 1)
        found = prove_diff(self.root, timeout=60)
        self.assertFalse(
            any("check file-cap" in line for line in found.lines), found.lines
        )


class DispatchTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.log_root = self._tmp.name
        self.tree = Path(self._tmp.name) / "tree"
        write(self.tree, "design/routes.yaml", PY_ROUTES)
        sized(self.tree, "src/small.py", 50)

    def run_cli(self, argv):
        stream = io.StringIO()
        code = cli.main(argv, stream=stream, log_root=Path(self.log_root))
        return code, stream.getvalue().splitlines()

    def test_file_cap_dispatches_and_passes(self):
        code, lines = self.run_cli(
            ["prove", "file-cap", "--root", str(self.tree)]
        )
        self.assertEqual(code, 0, lines)
        self.assertTrue(lines[-1].startswith("RESULT PASS"), lines)

    def test_limit_without_type_dispatches_to_a_refusal(self):
        code, lines = self.run_cli(
            ["prove", "file-cap", "--root", str(self.tree), "--limit", "10"]
        )
        self.assertEqual(code, 1, lines)
        self.assertTrue(lines[-1].startswith("RESULT FAIL"), lines)


if __name__ == "__main__":
    unittest.main()
