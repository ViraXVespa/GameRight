"""Prove file-cap tests (issue #101): the file_types config parser,
the per-type cap builder, and the prove umbrella's selection.

file-cap is the generic surface beside the Godot toolset's
script-cap: a tree declares its file types (name, extensions, an
independent limit per type) in design/routes.yaml, and the check
caps those types' files under the tree's code roots. script-cap's
own tests live with the Godot toolset; these cover the generic
half only."""
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))

from gameright.core import cli
from gameright.core.contract import format_result
from gameright.core.found import FILE_CAP_BYTES, file_types
from gameright.prove.prove import file_cap, prove_diff


def write(root: Path, rel: str, text: str) -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def sized(root: Path, rel: str, size: int) -> Path:
    return write(root, rel, "x" * size)


def filesystem_is_case_sensitive() -> bool:
    """True when two names differing only by case can stand
    side by side on this host's filesystem — probed from the
    filesystem itself, not inferred from the platform's name
    (the property is the filesystem's, not the OS's)."""
    with tempfile.TemporaryDirectory() as tmp:
        Path(tmp, "CaseProbe.txt").write_text("x", encoding="utf-8")
        return not Path(tmp, "caseprobe.txt").exists()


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
            [("python", (".py",), FILE_CAP_BYTES, "package", (), None),
             ("gdscript", (".gd",), FILE_CAP_BYTES, "roots", (), None)],
        )

    def test_defaults_when_routes_declare_no_file_types(self):
        types, problem = self._types("code_roots: [src]\n")
        self.assertEqual(problem, "")
        self.assertEqual([entry.name for entry in types], ["python", "gdscript"])

    def test_declared_set_replaces_defaults_wholesale(self):
        types, problem = self._types(PY_ROUTES)
        self.assertEqual(problem, "")
        self.assertEqual(types, [("python", (".py",), 100, "package", (), None)])

    def test_declared_type_without_limit_gets_the_default(self):
        types, problem = self._types(
            "file_types:\n  rust:\n    extensions: [.rs]\n"
        )
        self.assertEqual(problem, "")
        self.assertEqual(
            types, [("rust", (".rs",), FILE_CAP_BYTES, "roots", (), None)]
        )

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

    def test_declared_band_parses(self):
        types, problem = self._types(
            "file_types:\n"
            "  python:\n"
            "    extensions: [.py]\n"
            "    limit: 1000\n"
            "    band: 250\n"
        )
        self.assertEqual(problem, "")
        self.assertEqual(types[0].band, 250)

    def test_undeclared_band_is_none(self):
        # None is the undeclared marker: the band floor derives
        # from the limit at check time (half of it).
        types, problem = self._types(PY_ROUTES)
        self.assertEqual(problem, "")
        self.assertIsNone(types[0].band)

    def test_non_numeric_band_refused(self):
        _types, problem = self._types(
            "file_types:\n  python:\n    extensions: [.py]\n    band: lots\n"
        )
        self.assertIn("not a number of bytes", problem)

    def test_negative_band_refused(self):
        _types, problem = self._types(
            "file_types:\n  python:\n    extensions: [.py]\n    band: -5\n"
        )
        self.assertIn("negative", problem)

    def test_band_at_or_over_the_limit_refused(self):
        _types, problem = self._types(
            "file_types:\n"
            "  python:\n"
            "    extensions: [.py]\n"
            "    limit: 100\n"
            "    band: 100\n"
        )
        self.assertIn("at or over its limit", problem)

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

    def test_default_dupe_scope_follows_the_extensions(self):
        # Issue #165: the scope is a fact about name resolution —
        # .py package, .gd roots, anything else roots, and a mixed
        # type carrying .gd takes roots (the name-global language
        # governs the default).
        cases = {
            "python": ([".py"], "package"),
            "gdscript": ([".gd"], "roots"),
            "rust": ([".rs"], "roots"),
            "mixed": ([".py", ".gd"], "roots"),
        }
        for name, (exts, scope) in cases.items():
            with self.subTest(type=name):
                types, problem = self._types(
                    "file_types:\n"
                    f"  {name}:\n"
                    f"    extensions: [{', '.join(exts)}]\n"
                )
                self.assertEqual(problem, "")
                self.assertEqual(types[0].dupes, scope)

    def test_declared_dupe_scopes_parse(self):
        for word in ("roots", "package", "off"):
            with self.subTest(dupes=word):
                types, problem = self._types(
                    "file_types:\n"
                    "  python:\n"
                    "    extensions: [.py]\n"
                    f"    dupes: {word}\n"
                )
                self.assertEqual(problem, "")
                self.assertEqual(types[0].dupes, word)

    def test_dupes_false_spells_off_and_true_spells_the_default(self):
        types, problem = self._types(
            "file_types:\n"
            "  python:\n"
            "    extensions: [.py]\n"
            "    dupes: false\n"
        )
        self.assertEqual(problem, "")
        self.assertEqual(types[0].dupes, "off")
        types, problem = self._types(
            "file_types:\n"
            "  gdscript:\n"
            "    extensions: [.gd]\n"
            "    dupes: true\n"
        )
        self.assertEqual(problem, "")
        self.assertEqual(types[0].dupes, "roots")

    def test_unknown_dupe_scope_refused(self):
        _types, problem = self._types(
            "file_types:\n"
            "  python:\n"
            "    extensions: [.py]\n"
            "    dupes: everywhere\n"
        )
        self.assertIn("not a scope", problem)
        self.assertIn("everywhere", problem)

    def test_dupe_scope_that_is_not_a_word_refused(self):
        _types, problem = self._types(
            "file_types:\n"
            "  python:\n"
            "    extensions: [.py]\n"
            "    dupes: [roots]\n"
        )
        self.assertIn("must be one word", problem)

    def test_dupe_allow_parses_lowercased_and_deduped(self):
        types, problem = self._types(
            "file_types:\n"
            "  python:\n"
            "    extensions: [.py]\n"
            "    dupe_allow: [Converters.py, util.py, converters.py]\n"
        )
        self.assertEqual(problem, "")
        self.assertEqual(types[0].dupe_allow, ("converters.py", "util.py"))

    def test_dupe_allow_that_is_not_a_list_refused(self):
        _types, problem = self._types(
            "file_types:\n"
            "  python:\n"
            "    extensions: [.py]\n"
            "    dupe_allow: converters.py\n"
        )
        self.assertIn("dupe_allow as a list", problem)

    def test_dupe_allow_entry_with_a_path_refused(self):
        _types, problem = self._types(
            "file_types:\n"
            "  python:\n"
            "    extensions: [.py]\n"
            "    dupe_allow: [src/converters.py]\n"
        )
        self.assertIn("not a plain file name", problem)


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

    def test_band_file_is_pressure_not_a_failure(self):
        # Issue #278: PY_ROUTES caps python at 100, so the
        # derived band floor is 50; a 60-byte file is in the
        # band — a BAND row and a band count, and the verdict
        # stands exactly as it did without the band.
        write(self.root, "design/routes.yaml", PY_ROUTES)
        sized(self.root, "src/mid.py", 60)
        found = file_cap(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["band"], 1)
        self.assertEqual(found.fields["over"], 0)
        self.assertTrue(
            any(line.startswith("BAND\t") and "src/mid.py" in line
                for line in found.lines),
            found.lines,
        )

    def test_over_file_is_not_also_a_band_row(self):
        write(self.root, "design/routes.yaml", PY_ROUTES)
        sized(self.root, "src/big.py", 5_000)
        found = file_cap(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["over"], 1)
        self.assertEqual(found.fields["band"], 0)
        self.assertFalse(
            any(line.startswith("BAND\t") for line in found.lines),
            found.lines,
        )

    def test_declared_band_moves_the_floor(self):
        write(
            self.root,
            "design/routes.yaml",
            "code_roots: [src]\n"
            "file_types:\n"
            "  python:\n"
            "    extensions: [.py]\n"
            "    limit: 1000\n"
            "    band: 800\n",
        )
        sized(self.root, "src/under.py", 600)  # over half, under the declared band
        sized(self.root, "src/in.py", 900)     # in the declared band
        found = file_cap(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["band"], 1)
        self.assertTrue(
            any(line.startswith("BAND\t") and "src/in.py" in line
                for line in found.lines),
            found.lines,
        )
        self.assertFalse(
            any(line.startswith("BAND\t") and "under.py" in line
                for line in found.lines),
            found.lines,
        )

    def test_limit_override_moves_a_derived_band(self):
        # The band derives from the cap in force: overriding
        # python's 100 to 1000 moves the derived floor to 500,
        # so a 600-byte file is pressure, not over.
        write(self.root, "design/routes.yaml", PY_ROUTES)
        sized(self.root, "src/mid.py", 600)
        found = file_cap(self.root, type_name="python", limit=1_000)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["over"], 0)
        self.assertEqual(found.fields["band"], 1)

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

    def test_duplicate_basenames_fail_under_the_roots_scope(self):
        # The pre-#165 behaviour, now an opt-in: a python type
        # declaring dupes: roots counts a basename across the
        # whole root set, as every type did before the scopes.
        write(
            self.root,
            "design/routes.yaml",
            PY_ROUTES + "    dupes: roots\n",
        )
        sized(self.root, "src/a/util.py", 10)
        sized(self.root, "src/b/util.py", 10)
        found = file_cap(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["dupes"], 1)
        self.assertTrue(any("DUPE" in line and "util.py" in line
                            for line in found.lines))

    def test_python_same_basename_in_different_packages_passes(self):
        # Issue #165: python resolves modules by dotted path, so
        # the package scope is the declared python type's default
        # — a/util.py and b/util.py are different modules.
        write(self.root, "design/routes.yaml", PY_ROUTES)
        sized(self.root, "src/a/util.py", 10)
        sized(self.root, "src/b/util.py", 10)
        found = file_cap(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["dupes"], 0)

    def test_init_py_is_never_a_dupe_for_python(self):
        # The __init__.py pin (issue #165): no special case exists
        # — under the package scope a package marker occurs once
        # per directory by construction, so two packages' markers
        # cannot collide. Every real Python tree has one per
        # package; the rule must not fail it on sight.
        write(self.root, "design/routes.yaml", PY_ROUTES)
        sized(self.root, "src/attr/__init__.py", 10)
        sized(self.root, "src/attrs/__init__.py", 10)
        found = file_cap(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["dupes"], 0)

    def test_attrs_shape_passes_under_the_default_types(self):
        # The issue #165 regression fixture, verbatim in shape:
        # the run that failed on the attrs tree used the default
        # types (2 types) over code root src — a dual-package
        # layout whose attr/ and attrs/ modules share basenames
        # on purpose (the attrs package shims re-export attr).
        write(self.root, "design/routes.yaml", "code_roots: [src]\n")
        for pkg in ("attr", "attrs"):
            for base in (
                "__init__.py", "converters.py", "exceptions.py",
                "filters.py", "setters.py", "validators.py",
            ):
                sized(self.root, f"src/{pkg}/{base}", 10)
        found = file_cap(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["dupes"], 0)
        self.assertEqual(found.fields["checked"], 12)

    def test_attrs_shape_passes_with_its_declared_types(self):
        # The adopted attrs tree's own declaration (its file_types
        # names python alone, with a raised limit) passes the same
        # shape — a declared python type takes the package scope
        # by default too.
        write(
            self.root,
            "design/routes.yaml",
            "code_roots: [src]\n"
            "file_types:\n"
            "  python:\n"
            "    extensions: [.py]\n"
            "    limit: 120000\n",
        )
        for pkg in ("attr", "attrs"):
            for base in ("__init__.py", "converters.py", "validators.py"):
                sized(self.root, f"src/{pkg}/{base}", 10)
        found = file_cap(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["dupes"], 0)

    @unittest.skipUnless(
        filesystem_is_case_sensitive(),
        "the witness plants two names differing only by case; "
        "this host's filesystem folds case, so the pair cannot "
        "stand side by side to be caught",
    )
    def test_python_case_variants_in_one_directory_still_fail(self):
        # The package scope's honest residue: two files in ONE
        # directory whose names differ only by case are a real
        # collision on case-insensitive filesystems.
        write(self.root, "design/routes.yaml", PY_ROUTES)
        sized(self.root, "src/pkg/Util.py", 10)
        sized(self.root, "src/pkg/util.py", 10)
        found = file_cap(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["dupes"], 1)

    def test_gdscript_cross_directory_dupes_still_fail_by_default(self):
        # The Godot hard constraint: gdscript's default scope is
        # roots — class_name registration is project-wide — so a
        # Godot tree's verdicts do not move.
        sized(self.root, "scripts/a/enemy.gd", 10)
        sized(self.root, "scripts/b/enemy.gd", 10)
        found = file_cap(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["dupes"], 1)
        self.assertTrue(any("DUPE" in line and "enemy.gd" in line
                            for line in found.lines))

    def test_dupes_off_skips_the_rule_for_the_type(self):
        write(
            self.root,
            "design/routes.yaml",
            "code_roots: [src]\n"
            "file_types:\n"
            "  gdscript:\n"
            "    extensions: [.gd]\n"
            "    dupes: off\n",
        )
        sized(self.root, "src/a/enemy.gd", 10)
        sized(self.root, "src/b/enemy.gd", 10)
        found = file_cap(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["dupes"], 0)

    def test_dupe_allow_exempts_named_basenames_only(self):
        write(
            self.root,
            "design/routes.yaml",
            PY_ROUTES + "    dupes: roots\n    dupe_allow: [util.py]\n",
        )
        sized(self.root, "src/a/util.py", 10)
        sized(self.root, "src/b/util.py", 10)
        sized(self.root, "src/a/other.py", 10)
        sized(self.root, "src/b/other.py", 10)
        found = file_cap(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["dupes"], 1)
        self.assertTrue(any("DUPE" in line and "other.py" in line
                            for line in found.lines))
        self.assertFalse(any("DUPE" in line and "util.py" in line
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


class FileCapBaselineTests(unittest.TestCase):
    """Issue #283: the size baseline — the warnscan ratchet for
    file-cap. Standing debt recorded in design/file-cap-baseline.json
    stands; new, grown, or stale entries fail; the OVER rows and
    the over count never change, so consumers of the rows (the
    bot-status punch list) see the whole debt either way."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        write(self.root, "design/routes.yaml", PY_ROUTES)

    def _save(self, **kwargs) -> None:
        found = file_cap(
            self.root, save_baseline="design/file-cap-baseline.json", **kwargs
        )
        self.assertEqual(found.status, "PASS", found.lines)

    def test_no_baseline_file_is_the_longstanding_behaviour(self):
        sized(self.root, "src/big.py", 5_000)
        found = file_cap(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertNotIn("baseline", found.fields)

    def test_saved_baseline_acquits_the_standing_debt(self):
        sized(self.root, "src/big.py", 5_000)
        self._save()
        found = file_cap(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        # The debt is still listed and counted — the baseline
        # acquits the verdict, never the report.
        self.assertEqual(found.fields["over"], 1)
        self.assertEqual(found.fields["baselined"], 1)
        self.assertEqual(found.fields["unbaselined"], 0)
        self.assertEqual(found.fields["stale"], 0)
        self.assertTrue(
            any(line.startswith("OVER\t") and "src/big.py" in line
                for line in found.lines),
            found.lines,
        )

    def test_new_over_file_fails_as_new_debt(self):
        sized(self.root, "src/big.py", 5_000)
        self._save()
        sized(self.root, "src/new.py", 5_000)
        found = file_cap(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["baselined"], 1)
        self.assertEqual(found.fields["unbaselined"], 1)
        self.assertTrue(
            any(line.startswith("NEW\t") and "src/new.py" in line
                for line in found.lines),
            found.lines,
        )

    def test_grown_baselined_file_fails(self):
        sized(self.root, "src/big.py", 5_000)
        self._save()
        sized(self.root, "src/big.py", 6_000)
        found = file_cap(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["unbaselined"], 1)
        self.assertTrue(
            any(line.startswith("GREW\t") and "src/big.py" in line
                for line in found.lines),
            found.lines,
        )

    def test_shrunk_entry_is_stale_until_the_baseline_is_resaved(self):
        sized(self.root, "src/big.py", 5_000)
        self._save()
        sized(self.root, "src/big.py", 500)  # still over the 100 cap
        found = file_cap(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["stale"], 1)
        self.assertTrue(
            any(line.startswith("STALE\t") and "src/big.py" in line
                for line in found.lines),
            found.lines,
        )
        # Re-saving banks the shrink; then the smaller debt stands.
        self._save()
        self.assertEqual(file_cap(self.root).status, "PASS")

    def test_vanished_entry_is_stale(self):
        sized(self.root, "src/big.py", 5_000)
        self._save()
        (self.root / "src/big.py").unlink()
        sized(self.root, "src/small.py", 50)
        found = file_cap(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["stale"], 1)

    def test_malformed_baseline_fails_plainly(self):
        sized(self.root, "src/big.py", 5_000)
        write(self.root, "design/file-cap-baseline.json", "not json\n")
        found = file_cap(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "size-baseline-unreadable")

    DUPE_ROUTES = (
        "code_roots: [src]\n"
        "file_types:\n"
        "  python:\n"
        "    extensions: [.py]\n"
        "    limit: 100\n"
        "    dupes: roots\n"
    )

    def _dupe_tree(self) -> None:
        write(self.root, "design/routes.yaml", self.DUPE_ROUTES)
        sized(self.root, "src/a/same.py", 50)
        sized(self.root, "src/b/same.py", 50)

    def test_saved_baseline_acquits_the_standing_dupe(self):
        # Issue #338: the baseline records dupes too — a
        # {"dupe", "paths"} record beside the size records.
        self._dupe_tree()
        saved = file_cap(
            self.root, save_baseline="design/file-cap-baseline.json"
        )
        self.assertEqual(saved.status, "PASS", saved.lines)
        self.assertEqual(saved.fields["dupes_baselined"], 1)
        records = json.loads(
            (self.root / "design/file-cap-baseline.json").read_text(
                encoding="utf-8"
            )
        )
        self.assertIn(
            {"dupe": "same.py", "paths": ["src/a/same.py", "src/b/same.py"]},
            records,
        )
        found = file_cap(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        # The dupe is still listed and counted — the baseline
        # acquits the verdict, never the report.
        self.assertEqual(found.fields["dupes"], 1)
        self.assertEqual(found.fields["dupes_baselined"], 1)
        self.assertEqual(found.fields["dupes_unbaselined"], 0)
        self.assertEqual(found.fields["dupes_stale"], 0)

    def test_saved_baseline_acquits_over_cap_dupes_on_both_halves(self):
        write(self.root, "design/routes.yaml", self.DUPE_ROUTES)
        sized(self.root, "src/a/same.py", 5_000)
        sized(self.root, "src/b/same.py", 5_000)
        saved = file_cap(
            self.root, save_baseline="design/file-cap-baseline.json"
        )
        self.assertEqual(saved.status, "PASS", saved.lines)
        self.assertEqual(saved.fields["baselined"], 2)
        self.assertEqual(saved.fields["dupes_baselined"], 1)
        found = file_cap(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["over"], 2)
        self.assertEqual(found.fields["dupes"], 1)
        self.assertEqual(found.fields["baselined"], 2)
        self.assertEqual(found.fields["dupes_baselined"], 1)

    def test_new_dupe_fails_as_new_debt(self):
        self._dupe_tree()
        self._save()
        sized(self.root, "src/a/other.py", 50)
        sized(self.root, "src/b/other.py", 50)
        found = file_cap(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["dupes_baselined"], 1)
        self.assertEqual(found.fields["dupes_unbaselined"], 1)
        self.assertTrue(
            any(
                line.startswith("DUPE-NEW\t") and "other.py" in line
                for line in found.lines
            ),
            found.lines,
        )

    def test_baselined_dupe_with_more_paths_fails_as_grown(self):
        self._dupe_tree()
        self._save()
        sized(self.root, "src/c/same.py", 50)
        found = file_cap(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["dupes_unbaselined"], 1)
        self.assertTrue(
            any(
                line.startswith("DUPE-GREW\t") and "same.py" in line
                for line in found.lines
            ),
            found.lines,
        )

    def test_shrunk_dupe_is_stale_until_the_baseline_is_resaved(self):
        self._dupe_tree()
        self._save()
        (self.root / "src/b/same.py").unlink()
        found = file_cap(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["dupes_stale"], 1)
        self.assertTrue(
            any(
                line.startswith("DUPE-STALE\t") and "same.py" in line
                for line in found.lines
            ),
            found.lines,
        )
        # Re-saving banks the shrink; then the tree stands clean.
        self._save()
        self.assertEqual(file_cap(self.root).status, "PASS")

    def test_malformed_dupe_record_fails_plainly(self):
        sized(self.root, "src/big.py", 5_000)
        write(
            self.root,
            "design/file-cap-baseline.json",
            '[{"dupe": "x.py", "paths": "notalist"}]\n',
        )
        found = file_cap(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "size-baseline-unreadable")

    # -- a re-save carries the user's own keys forward (issue #463) --

    def _records(self) -> list:
        return json.loads(
            (self.root / "design/file-cap-baseline.json").read_text(
                encoding="utf-8"
            )
        )

    def test_resave_carries_an_entry_note_forward(self):
        # The DepthDriver failure this fixes: a baseline entry
        # annotated {"note": "release-check: allow"} lost the
        # note on every re-save (DD PRs #1625/#1632/#1634 each
        # hand-reverted the loss). The baseline is the user's
        # committed record, not the writer's schema.
        sized(self.root, "src/media.py", 5_000)
        write(
            self.root,
            "design/file-cap-baseline.json",
            json.dumps(
                [
                    {
                        "path": "src/media.py",
                        "bytes": 5_000,
                        "note": "release-check: allow",
                    }
                ],
                indent=2,
            )
            + "\n",
        )
        self._save()
        self.assertEqual(
            self._records(),
            [
                {
                    "path": "src/media.py",
                    "bytes": 5_000,
                    "note": "release-check: allow",
                }
            ],
        )
        # And the annotated baseline still judges as it did.
        self.assertEqual(file_cap(self.root).status, "PASS")

    def test_resave_carries_arbitrary_extra_keys_and_updates_only_bytes(self):
        sized(self.root, "src/big.py", 5_000)
        write(
            self.root,
            "design/file-cap-baseline.json",
            json.dumps(
                [
                    {
                        "path": "src/big.py",
                        "bytes": 4_000,
                        "ticket": "DD-680",
                        "owner": "smoke",
                    }
                ],
                indent=2,
            )
            + "\n",
        )
        # The re-save raises the entry (4000 -> 5000), so under
        # #472 it lands only with the raise allowance; the
        # allowance's record rides the entry it authorises.
        self._save(allow_raise=("the file grew on purpose", "#472"))
        (record,) = self._records()
        self.assertEqual(
            record,
            {
                "path": "src/big.py",
                "bytes": 5_000,
                "ticket": "DD-680",
                "owner": "smoke",
                "raises": [
                    {
                        "from": 4_000,
                        "to": 5_000,
                        "reason": "the file grew on purpose",
                        "issue": "#472",
                    }
                ],
            },
        )
        # The carried keys keep their standing order, so an
        # entry the re-save does not otherwise touch serializes
        # exactly as the user committed it.
        self.assertEqual(
            list(record), ["path", "bytes", "ticket", "owner", "raises"]
        )

    def test_resave_leaves_an_untouched_baseline_byte_identical(self):
        sized(self.root, "src/big.py", 5_000)
        sized(self.root, "src/media.py", 6_000)
        text = (
            json.dumps(
                [
                    {"path": "src/big.py", "bytes": 5_000},
                    {
                        "path": "src/media.py",
                        "bytes": 6_000,
                        "note": "release-check: allow",
                    },
                ],
                indent=2,
            )
            + "\n"
        )
        write(self.root, "design/file-cap-baseline.json", text)
        self._save()
        self.assertEqual(
            (self.root / "design/file-cap-baseline.json").read_text(
                encoding="utf-8"
            ),
            text,
        )

    def test_resave_carries_a_dupe_records_note_forward(self):
        self._dupe_tree()
        write(
            self.root,
            "design/file-cap-baseline.json",
            json.dumps(
                [
                    {
                        "dupe": "same.py",
                        "paths": ["src/a/same.py", "src/b/same.py"],
                        "note": "one module, two homes on purpose",
                    }
                ],
                indent=2,
            )
            + "\n",
        )
        self._save()
        self.assertEqual(
            self._records(),
            [
                {
                    "dupe": "same.py",
                    "paths": ["src/a/same.py", "src/b/same.py"],
                    "note": "one module, two homes on purpose",
                }
            ],
        )

    def test_sliced_run_does_not_consult_the_baseline(self):
        sized(self.root, "src/big.py", 5_000)
        self._save()
        found = file_cap(self.root, type_name="python")
        self.assertEqual(found.status, "FAIL")
        self.assertNotIn("baselined", found.fields)
        self.assertTrue(
            any("was not consulted" in line for line in found.lines),
            found.lines,
        )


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

    def test_umbrella_judges_file_cap_against_the_baseline(self):
        # Issue #283: the umbrella calls file_cap with no baseline
        # argument, so the conventional baseline file engages on
        # its own — committed standing debt passes the umbrella.
        self._commit_base(PY_ROUTES)
        sized(self.root, "src/big.py", 5_000)
        file_cap(self.root, save_baseline="design/file-cap-baseline.json")
        git(self.root, "add", "-A")
        git(self.root, "commit", "-qm", "standing debt, baselined")
        sized(self.root, "src/other.py", 20)
        found = prove_diff(self.root, timeout=60)
        self.assertTrue(
            any("check file-cap: PASS" in line for line in found.lines),
            found.lines,
        )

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

    def test_save_baseline_dispatches_and_the_ratchet_holds(self):
        sized(self.tree, "src/big.py", 5_000)
        code, lines = self.run_cli(
            [
                "prove", "file-cap", "--root", str(self.tree),
                "--save-baseline", "design/file-cap-baseline.json",
            ]
        )
        self.assertEqual(code, 0, lines)
        self.assertTrue(
            (self.tree / "design/file-cap-baseline.json").is_file()
        )
        code, lines = self.run_cli(
            ["prove", "file-cap", "--root", str(self.tree)]
        )
        self.assertEqual(code, 0, lines)
        self.assertTrue(lines[-1].startswith("RESULT PASS"), lines)
        self.assertIn("baselined=1", lines[-1])

    def test_save_baseline_with_a_slice_is_refused(self):
        code, lines = self.run_cli(
            [
                "prove", "file-cap", "--root", str(self.tree),
                "--type", "python",
                "--save-baseline", "design/file-cap-baseline.json",
            ]
        )
        self.assertEqual(code, 1, lines)
        self.assertTrue(lines[-1].startswith("RESULT FAIL"), lines)
        self.assertFalse(
            (self.tree / "design/file-cap-baseline.json").exists()
        )


class FileCapRaiseRatchetTests(unittest.TestCase):
    """Issue #472: the re-save enforces the ratchet's never-up
    half. A raise (or a new entry) is refused in plain words
    unless the save carries the allowance, which records itself
    on the entry it authorises; the base check judges the
    standing baseline against a git ref."""

    BASELINE = "design/file-cap-baseline.json"

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        write(self.root, "design/routes.yaml", PY_ROUTES)

    def _save(self, **kwargs):
        return file_cap(self.root, save_baseline=self.BASELINE, **kwargs)

    def _records(self) -> list:
        return json.loads(
            (self.root / self.BASELINE).read_text(encoding="utf-8")
        )

    def _baseline_text(self) -> str:
        return (self.root / self.BASELINE).read_text(encoding="utf-8")

    def test_first_save_with_no_prior_baseline_is_allowed_bare(self):
        sized(self.root, "src/big.py", 5_000)
        found = self._save()
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(
            self._records(), [{"path": "src/big.py", "bytes": 5_000}]
        )

    def test_raise_is_refused_in_plain_words_and_nothing_is_written(self):
        sized(self.root, "src/big.py", 12_006)
        self.assertEqual(self._save().status, "PASS")
        before = self._baseline_text()
        sized(self.root, "src/big.py", 15_006)
        found = self._save()
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertTrue(
            any(
                "src/big.py" in line and "12006 -> 15006" in line
                for line in found.lines
            ),
            found.lines,
        )
        # Issue #701: the refusal line names the check's
        # expected remedy — trim or split — with the raise
        # standing beside it as the named exception.
        self.assertTrue(
            any(
                "trim or split" in line and "the exception" in line
                for line in found.lines
            ),
            found.lines,
        )
        self.assertEqual(self._baseline_text(), before)

    def test_new_entry_is_refused(self):
        sized(self.root, "src/big.py", 12_006)
        self.assertEqual(self._save().status, "PASS")
        before = self._baseline_text()
        sized(self.root, "src/big2.py", 13_206)
        found = self._save()
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertTrue(
            any(
                "src/big2.py" in line and "new baseline entry" in line
                for line in found.lines
            ),
            found.lines,
        )
        self.assertEqual(self._baseline_text(), before)

    def test_refusal_result_fields_name_the_remedy(self):
        # Issue #561: the RESULT fields — the surface an agent
        # reads at the point of failure, and what the CI summary
        # renders — name the remedy (the two flags), not only
        # the bare error token.
        sized(self.root, "src/big.py", 12_006)
        self.assertEqual(self._save().status, "PASS")
        sized(self.root, "src/big.py", 15_006)
        found = self._save()
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertEqual(
            found.fields["error"], "baseline-raise-refused"
        )
        remedy = found.fields["remedy"]
        self.assertIn("--allow-raise", remedy)
        self.assertIn("--raise-issue", remedy)
        # Issue #701: the RESULT remedy carries the same
        # naming as the refusal lines — trim or split is
        # the remedy, the raise the exception.
        self.assertIn("trim or split", remedy)
        self.assertIn("the exception", remedy)
        result = format_result(found.status, **found.fields)
        self.assertIn("--allow-raise", result)
        self.assertIn("--raise-issue", result)

    def test_new_entry_refusal_result_fields_name_the_remedy(self):
        sized(self.root, "src/big.py", 12_006)
        self.assertEqual(self._save().status, "PASS")
        sized(self.root, "src/big2.py", 13_206)
        found = self._save()
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertEqual(
            found.fields["error"], "baseline-raise-refused"
        )
        self.assertIn("--allow-raise", found.fields["remedy"])
        self.assertIn("--raise-issue", found.fields["remedy"])

    def test_malformed_allowance_refusal_fields_name_the_record_shape(self):
        # The refusal was the allowance's own shape: the RESULT
        # fields name the record shape the allowance must take.
        sized(self.root, "src/big.py", 12_006)
        self.assertEqual(self._save().status, "PASS")
        sized(self.root, "src/big.py", 15_006)
        found = self._save(allow_raise=("grew on purpose", "472"))
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertEqual(
            found.fields["error"], "baseline-raise-refused"
        )
        self.assertIn("--raise-issue #1234", found.fields["remedy"])

    def test_successful_save_fields_carry_no_remedy(self):
        # The success paths' RESULT shape does not change: no
        # error and no remedy rides a save that lands.
        sized(self.root, "src/big.py", 5_000)
        found = self._save()
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertNotIn("error", found.fields)
        self.assertNotIn("remedy", found.fields)

    def test_lowering_and_removal_pass_bare(self):
        sized(self.root, "src/big.py", 12_006)
        sized(self.root, "src/media.py", 13_006)
        self.assertEqual(self._save().status, "PASS")
        sized(self.root, "src/big.py", 11_006)
        (self.root / "src/media.py").unlink()
        found = self._save()
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(
            self._records(), [{"path": "src/big.py", "bytes": 11_006}]
        )

    def test_override_writes_the_record_and_succeeds(self):
        sized(self.root, "src/big.py", 12_006)
        self.assertEqual(self._save().status, "PASS")
        sized(self.root, "src/big.py", 15_006)
        found = self._save(
            allow_raise=("the fixture grew on purpose", "#472")
        )
        self.assertEqual(found.status, "PASS", found.lines)
        (record,) = self._records()
        self.assertEqual(record["bytes"], 15_006)
        self.assertEqual(
            record["raises"],
            [
                {
                    "from": 12_006,
                    "to": 15_006,
                    "reason": "the fixture grew on purpose",
                    "issue": "#472",
                }
            ],
        )

    def test_override_for_a_new_entry_records_from_null(self):
        sized(self.root, "src/big.py", 12_006)
        self.assertEqual(self._save().status, "PASS")
        sized(self.root, "src/big2.py", 13_206)
        found = self._save(allow_raise=("new debt, recorded", "#472"))
        self.assertEqual(found.status, "PASS", found.lines)
        records = {r["path"]: r for r in self._records()}
        self.assertEqual(
            records["src/big2.py"]["raises"],
            [
                {
                    "from": None,
                    "to": 13_206,
                    "reason": "new debt, recorded",
                    "issue": "#472",
                }
            ],
        )
        self.assertNotIn("raises", records["src/big.py"])

    def test_an_allowance_without_a_reason_or_issue_is_refused(self):
        sized(self.root, "src/big.py", 12_006)
        self.assertEqual(self._save().status, "PASS")
        before = self._baseline_text()
        sized(self.root, "src/big.py", 15_006)
        for allowance in (("", "#472"), ("a reason", "472"), ("a reason", "")):
            found = self._save(allow_raise=allowance)
            self.assertEqual(found.status, "FAIL", found.lines)
        self.assertEqual(self._baseline_text(), before)

    def test_the_record_survives_a_later_resave_and_a_shrink(self):
        sized(self.root, "src/big.py", 12_006)
        self.assertEqual(self._save().status, "PASS")
        sized(self.root, "src/big.py", 15_006)
        self.assertEqual(
            self._save(allow_raise=("recorded growth", "#472")).status,
            "PASS",
        )
        sized(self.root, "src/big.py", 13_006)
        found = self._save()
        self.assertEqual(found.status, "PASS", found.lines)
        (record,) = self._records()
        self.assertEqual(record["bytes"], 13_006)
        self.assertEqual(len(record["raises"]), 1)
        self.assertEqual(record["raises"][0]["to"], 15_006)

    def test_an_old_record_does_not_license_a_second_raise(self):
        sized(self.root, "src/big.py", 12_006)
        self.assertEqual(self._save().status, "PASS")
        sized(self.root, "src/big.py", 15_006)
        self.assertEqual(
            self._save(allow_raise=("recorded growth", "#472")).status,
            "PASS",
        )
        sized(self.root, "src/big.py", 18_006)
        found = self._save()
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertEqual(self._records()[0]["bytes"], 15_006)

    def test_a_new_dupe_is_refused_and_a_grown_dupe_too(self):
        write(
            self.root,
            "design/routes.yaml",
            "code_roots: [src]\n"
            "file_types:\n"
            "  python:\n"
            "    extensions: [.py]\n"
            "    limit: 100\n"
            "    dupes: roots\n",
        )
        sized(self.root, "src/dup.py", 50)
        sized(self.root, "src/sub/dup.py", 50)
        self.assertEqual(self._save().status, "PASS")
        before = self._baseline_text()
        sized(self.root, "src/other/dup.py", 50)
        found = self._save()
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertTrue(
            any("dup.py" in line for line in found.lines), found.lines
        )
        self.assertEqual(self._baseline_text(), before)
        found = self._save(allow_raise=("a third home, recorded", "#472"))
        self.assertEqual(found.status, "PASS", found.lines)
        (dupe,) = [r for r in self._records() if "dupe" in r]
        self.assertEqual(
            dupe["raises"],
            [
                {
                    "from": ["src/dup.py", "src/sub/dup.py"],
                    "to": [
                        "src/dup.py",
                        "src/other/dup.py",
                        "src/sub/dup.py",
                    ],
                    "reason": "a third home, recorded",
                    "issue": "#472",
                }
            ],
        )

    # -- the base check: the standing baseline against a git ref --

    def _git_tree(self) -> None:
        git(self.root, "init", "-q")
        git(self.root, "config", "user.email", "test@example.com")
        git(self.root, "config", "user.name", "Test")

    def _commit_all(self, message: str) -> None:
        git(self.root, "add", "-A")
        git(self.root, "commit", "-qm", message)

    def _write_baseline(self, records: list) -> None:
        write(
            self.root,
            self.BASELINE,
            json.dumps(records, indent=2) + "\n",
        )

    def test_base_check_catches_a_hand_raised_entry(self):
        self._git_tree()
        sized(self.root, "src/big.py", 15_006)
        self._write_baseline([{"path": "src/big.py", "bytes": 12_006}])
        self._commit_all("standing debt, baselined")
        self._write_baseline([{"path": "src/big.py", "bytes": 15_006}])
        found = file_cap(self.root, baseline_base="HEAD")
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertTrue(
            any(
                "src/big.py" in line and "12006" in line and "15006" in line
                for line in found.lines
            ),
            found.lines,
        )

    def test_base_check_accepts_a_recorded_raise(self):
        self._git_tree()
        sized(self.root, "src/big.py", 15_006)
        self._write_baseline([{"path": "src/big.py", "bytes": 12_006}])
        self._commit_all("standing debt, baselined")
        self._write_baseline(
            [
                {
                    "path": "src/big.py",
                    "bytes": 15_006,
                    "raises": [
                        {
                            "from": 12_006,
                            "to": 15_006,
                            "reason": "recorded growth",
                            "issue": "#472",
                        }
                    ],
                }
            ]
        )
        found = file_cap(self.root, baseline_base="HEAD")
        self.assertEqual(found.status, "PASS", found.lines)

    def test_base_check_refuses_an_edited_record(self):
        self._git_tree()
        sized(self.root, "src/big.py", 15_006)
        record = {
            "from": 12_006,
            "to": 15_006,
            "reason": "recorded growth",
            "issue": "#472",
        }
        self._write_baseline(
            [{"path": "src/big.py", "bytes": 15_006, "raises": [record]}]
        )
        self._commit_all("a recorded raise")
        edited = dict(record, reason="rewritten after the fact")
        self._write_baseline(
            [{"path": "src/big.py", "bytes": 15_006, "raises": [edited]}]
        )
        found = file_cap(self.root, baseline_base="HEAD")
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertTrue(
            any("append-only" in line for line in found.lines), found.lines
        )

    def test_base_check_refuses_a_record_with_no_move_under_it(self):
        self._git_tree()
        sized(self.root, "src/big.py", 12_006)
        self._write_baseline([{"path": "src/big.py", "bytes": 12_006}])
        self._commit_all("standing debt, baselined")
        self._write_baseline(
            [
                {
                    "path": "src/big.py",
                    "bytes": 12_006,
                    "raises": [
                        {
                            "from": 12_006,
                            "to": 15_006,
                            "reason": "banked ahead of the growth",
                            "issue": "#472",
                        }
                    ],
                }
            ]
        )
        found = file_cap(self.root, baseline_base="HEAD")
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertTrue(
            any("never ahead of it" in line for line in found.lines),
            found.lines,
        )

    def test_base_check_with_an_unreadable_ref_fails_plainly(self):
        sized(self.root, "src/big.py", 12_006)
        self.assertEqual(self._save().status, "PASS")
        found = file_cap(self.root, baseline_base="no-such-ref")
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertTrue(
            any("could not be read" in line for line in found.lines),
            found.lines,
        )

    def test_base_check_ignores_a_baseline_that_did_not_stand_at_the_ref(
        self,
    ):
        self._git_tree()
        sized(self.root, "src/big.py", 12_006)
        self._commit_all("the tree before any baseline")
        self.assertEqual(self._save().status, "PASS")
        found = file_cap(self.root, baseline_base="HEAD")
        self.assertEqual(found.status, "PASS", found.lines)


class FileCapChangeBaseTests(unittest.TestCase):
    """Issue #873: the change judgement. The change is judged
    against the baseline as it stands at the base ref — the
    base's baselines — with the working baseline file read
    only as claims: an upward claim applies where its raise
    records chain from the base value to the claimed value.
    New and grown debt against that anchor fails; stale is
    reported and never taxed, because it banks at landing."""

    BASELINE = "design/file-cap-baseline.json"

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        write(self.root, "design/routes.yaml", PY_ROUTES)
        git(self.root, "init", "-q")
        git(self.root, "config", "user.email", "test@example.com")
        git(self.root, "config", "user.name", "Test")

    def _commit_all(self, message: str) -> None:
        git(self.root, "add", "-A")
        git(self.root, "commit", "-qm", message)

    def _write_baseline(self, records: list) -> None:
        write(self.root, self.BASELINE, json.dumps(records, indent=2) + "\n")

    def _base_with_debt(self) -> None:
        sized(self.root, "src/big.py", 150)
        self._write_baseline([{"path": "src/big.py", "bytes": 150}])
        self._commit_all("standing debt, baselined")

    def test_growth_without_a_claim_fails_against_the_base(self):
        self._base_with_debt()
        sized(self.root, "src/big.py", 180)
        # The working copy claims the growth with no raise
        # records under it: a working-copy judgement would
        # pass this; the change judgement must not.
        self._write_baseline([{"path": "src/big.py", "bytes": 180}])
        found = file_cap(self.root, change_base="HEAD")
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertTrue(
            any(
                line.startswith("GREW") and "src/big.py" in line
                for line in found.lines
            ),
            found.lines,
        )

    def test_growth_covered_by_a_chained_claim_stands(self):
        self._base_with_debt()
        sized(self.root, "src/big.py", 180)
        self._write_baseline(
            [
                {
                    "path": "src/big.py",
                    "bytes": 180,
                    "raises": [
                        {
                            "from": 150,
                            "to": 180,
                            "reason": "recorded growth",
                            "issue": "#873",
                        }
                    ],
                }
            ]
        )
        found = file_cap(self.root, change_base="HEAD")
        self.assertEqual(found.status, "PASS", found.lines)

    def test_growth_with_an_unchained_claim_fails(self):
        self._base_with_debt()
        sized(self.root, "src/big.py", 180)
        self._write_baseline(
            [
                {
                    "path": "src/big.py",
                    "bytes": 180,
                    "raises": [
                        {
                            "from": 120,
                            "to": 180,
                            "reason": "a chain from nowhere",
                            "issue": "#873",
                        }
                    ],
                }
            ]
        )
        found = file_cap(self.root, change_base="HEAD")
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertEqual(found.fields.get("change_claim_problems"), 1)

    def test_failure_texts_name_the_defect_not_the_cure(self):
        # Issue #1243: a growth check's red reads as the change's
        # defect — growth standing undeclared — with the same-act
        # declaration named as the build's step. The re-save is
        # never prescribed as the red's remedy, in either form.
        self._base_with_debt()
        sized(self.root, "src/big.py", 180)
        for found in (
            file_cap(self.root),
            file_cap(self.root, change_base="HEAD"),
        ):
            self.assertEqual(found.status, "FAIL", found.lines)
            text = "\n".join(found.lines)
            self.assertIn("stands undeclared in this change", text)
            self.assertNotIn("pay the new debt down", text)
            self.assertNotIn(
                "gameright prove file-cap --save-baseline", text
            )

    def test_a_shrinks_closing_names_the_banking_step(self):
        # Issue #1243, the stale leg of the same cure: a shrink's
        # closing names where the banking belongs — the change
        # that made it, or the landing — not a cure after a red.
        self._base_with_debt()
        sized(self.root, "src/big.py", 50)
        found = file_cap(self.root)
        self.assertEqual(found.status, "FAIL", found.lines)
        text = "\n".join(found.lines)
        self.assertIn("A shrink stands unbanked", text)
        self.assertNotIn("pay the new debt down", text)

    def test_shrink_is_reported_and_never_taxed(self):
        self._base_with_debt()
        sized(self.root, "src/big.py", 50)
        found = file_cap(self.root, change_base="HEAD")
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertTrue(
            any("banks at landing" in line for line in found.lines),
            found.lines,
        )

    def test_new_debt_against_the_base_fails(self):
        self._base_with_debt()
        sized(self.root, "src/other.py", 150)
        found = file_cap(self.root, change_base="HEAD")
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertTrue(
            any(
                line.startswith("NEW") and "src/other.py" in line
                for line in found.lines
            ),
            found.lines,
        )

    def test_a_deleted_baseline_fails(self):
        self._base_with_debt()
        (self.root / self.BASELINE).unlink()
        found = file_cap(self.root, change_base="HEAD")
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertTrue(
            any("disarms" in line for line in found.lines), found.lines
        )

    def test_an_introduced_baseline_is_judged_as_its_own_record(self):
        sized(self.root, "src/big.py", 150)
        self._commit_all("the tree before any baseline")
        self._write_baseline([{"path": "src/big.py", "bytes": 150}])
        found = file_cap(self.root, change_base="HEAD")
        self.assertEqual(found.status, "PASS", found.lines)
        sized(self.root, "src/big.py", 180)
        found = file_cap(self.root, change_base="HEAD")
        self.assertEqual(found.status, "FAIL", found.lines)

    def test_change_base_refusals(self):
        self._base_with_debt()
        found = file_cap(
            self.root, change_base="HEAD", save_baseline=self.BASELINE
        )
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertEqual(found.fields.get("error"), "change-base-with-save")
        found = file_cap(self.root, change_base="HEAD", baseline_base="HEAD")
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertEqual(
            found.fields.get("error"), "change-base-with-baseline-base"
        )
        found = file_cap(self.root, change_base="no-such-ref")
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertEqual(
            found.fields.get("error"), "change-baseline-unreadable"
        )

    def test_dupe_growth_needs_its_own_claim(self):
        write(
            self.root,
            "design/routes.yaml",
            "code_roots: [src]\n"
            "file_types:\n"
            "  python:\n"
            "    extensions: [.py]\n"
            "    limit: 100\n"
            "    dupes: roots\n",
        )
        sized(self.root, "src/dup.py", 50)
        sized(self.root, "src/sub/dup.py", 50)
        self._write_baseline(
            [{"dupe": "dup.py", "paths": ["src/dup.py", "src/sub/dup.py"]}]
        )
        self._commit_all("a recorded dupe")
        sized(self.root, "src/other/dup.py", 50)
        found = file_cap(self.root, change_base="HEAD")
        self.assertEqual(found.status, "FAIL", found.lines)
        self._write_baseline(
            [
                {
                    "dupe": "dup.py",
                    "paths": [
                        "src/dup.py",
                        "src/other/dup.py",
                        "src/sub/dup.py",
                    ],
                    "raises": [
                        {
                            "from": ["src/dup.py", "src/sub/dup.py"],
                            "to": [
                                "src/dup.py",
                                "src/other/dup.py",
                                "src/sub/dup.py",
                            ],
                            "reason": "a third home, recorded",
                            "issue": "#873",
                        }
                    ],
                }
            ]
        )
        found = file_cap(self.root, change_base="HEAD")
        self.assertEqual(found.status, "PASS", found.lines)

    def test_umbrella_passes_the_change_base_through(self):
        self._base_with_debt()
        sized(self.root, "src/big.py", 180)
        found = prove_diff(self.root, timeout=60, change_base="HEAD")
        self.assertTrue(
            any("check file-cap: FAIL" in line for line in found.lines),
            found.lines,
        )
        sized(self.root, "src/big.py", 50)
        found = prove_diff(self.root, timeout=60, change_base="HEAD")
        self.assertTrue(
            any("check file-cap: PASS" in line for line in found.lines),
            found.lines,
        )


class FileCapBaselineFormTests(unittest.TestCase):
    """Issue #562: a re-save preserves the existing formatting
    of the entries it does not change. The baseline is the
    user's committed record (issue #463 carried its content
    forward); its form is part of the record too — an entry a
    consumer's release check requires to stand as a single
    line must still stand as one after a re-save that never
    touched it, and a baseline diff is exactly the save's own
    deltas, never formatting hunks for debt the change did
    not make."""

    BASELINE = "design/file-cap-baseline.json"
    NOTED = (
        '{"path": "src/media.py", "bytes": 17885, '
        '"note": "release-check: allow"}'
    )

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        write(self.root, "design/routes.yaml", PY_ROUTES)

    def _save(self, **kwargs):
        return file_cap(self.root, save_baseline=self.BASELINE, **kwargs)

    def _text(self) -> str:
        return (self.root / self.BASELINE).read_text(encoding="utf-8")

    def _write_text(self, text: str) -> None:
        write(self.root, self.BASELINE, text)

    def test_resave_leaves_an_unchanged_single_line_entry_byte_for_byte(
        self,
    ):
        sized(self.root, "src/big.py", 5_000)
        sized(self.root, "src/media.py", 17_885)
        self._write_text(
            "[\n"
            f"  {self.NOTED},\n"
            "  {\n"
            '    "path": "src/big.py",\n'
            '    "bytes": 5000\n'
            "  }\n"
            "]\n"
        )
        sized(self.root, "src/big.py", 4_000)
        found = self._save()
        self.assertEqual(found.status, "PASS", found.lines)
        text = self._text()
        # The entry the save did not change stands in its own
        # text, on its own single line, exactly as written —
        # the form the consumer's release check reads.
        self.assertIn(f"  {self.NOTED}", text.splitlines())
        self.assertEqual(
            json.loads(text),
            [
                {"path": "src/big.py", "bytes": 4_000},
                {
                    "path": "src/media.py",
                    "bytes": 17_885,
                    "note": "release-check: allow",
                },
            ],
        )
        # And the rewritten file judges exactly as the old one
        # did: the ratchet acquits the standing debt.
        found = file_cap(self.root)
        self.assertEqual(found.status, "PASS", found.lines)

    def test_unchanged_resave_rewrites_the_file_as_itself(self):
        sized(self.root, "src/big.py", 5_000)
        sized(self.root, "src/media.py", 17_885)
        before = (
            "[\n"
            "  {\n"
            '    "path": "src/big.py",\n'
            '    "bytes": 5000\n'
            "  },\n"
            f"  {self.NOTED}\n"
            "]\n"
        )
        self._write_text(before)
        found = self._save()
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(self._text(), before)

    def test_changed_single_line_entry_stays_on_one_line(self):
        sized(self.root, "src/big.py", 5_000)
        sized(self.root, "src/media.py", 17_000)
        self._write_text(
            "[\n"
            "  {\n"
            '    "path": "src/big.py",\n'
            '    "bytes": 5000\n'
            "  },\n"
            f"  {self.NOTED}\n"
            "]\n"
        )
        found = self._save()
        self.assertEqual(found.status, "PASS", found.lines)
        text = self._text()
        (line,) = [
            line for line in text.splitlines() if "src/media.py" in line
        ]
        self.assertIn('"bytes": 17000', line)
        self.assertIn('"note": "release-check: allow"', line)
        # The entry the save did not change kept its expanded
        # form verbatim, commas and all.
        self.assertIn(
            '  {\n    "path": "src/big.py",\n    "bytes": 5000\n  },\n',
            text,
        )

    def test_unchanged_dupe_entry_keeps_its_text(self):
        write(
            self.root,
            "design/routes.yaml",
            "code_roots: [src]\n"
            "file_types:\n"
            "  python:\n"
            "    extensions: [.py]\n"
            "    limit: 100\n"
            "    dupes: roots\n",
        )
        sized(self.root, "src/dup.py", 50)
        sized(self.root, "src/sub/dup.py", 50)
        sized(self.root, "src/big.py", 5_000)
        dupe_span = (
            "  {\n"
            '    "dupe": "dup.py",\n'
            '    "paths": [\n'
            '      "src/dup.py",\n'
            '      "src/sub/dup.py"\n'
            "    ]\n"
            "  }\n"
        )
        self._write_text(
            "[\n"
            "  {\n"
            '    "path": "src/big.py",\n'
            '    "bytes": 5000\n'
            "  },\n"
            + dupe_span
            + "]\n"
        )
        sized(self.root, "src/big.py", 4_000)
        found = self._save()
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertIn(dupe_span, self._text())


class FileCapBandBaselineTests(unittest.TestCase):
    """Issue #924: a baselined file inside its band — recorded
    under the cap and standing under it. The 0.3.3
    certification's composite shape: the fixture plants
    src/signals.py at 420 in the baseline under a 560 cap and
    the job grows it inside the band. The entry is judged
    against the file's measured size wherever it stands:
    standing reads as recorded, growth in the band is GREW
    (growth on baselined debt, banked only under the raise
    pair), and a true shrink and a true vanish still read
    STALE, the shrink naming the size the file stands at."""

    BAND_ROUTES = (
        "code_roots: [src]\n"
        "file_types:\n"
        "  python:\n"
        "    extensions: [.py]\n"
        "    limit: 560\n"
    )
    BASELINE = "design/file-cap-baseline.json"

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        write(self.root, "design/routes.yaml", self.BAND_ROUTES)
        sized(self.root, "src/signals.py", 420)
        # The plant writes the entry directly at the file's
        # standing size, as the certification fixture does.
        write(
            self.root,
            self.BASELINE,
            json.dumps([{"path": "src/signals.py", "bytes": 420}]),
        )

    def _records(self):
        return json.loads(
            (self.root / self.BASELINE).read_text(encoding="utf-8")
        )

    def test_band_entry_standing_reads_as_recorded(self):
        found = file_cap(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["baselined"], 1)
        self.assertEqual(found.fields["stale"], 0)

    def test_band_growth_is_grew_not_stale(self):
        sized(self.root, "src/signals.py", 549)
        found = file_cap(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["unbaselined"], 1)
        self.assertEqual(found.fields["stale"], 0)
        self.assertTrue(
            any(
                line.startswith("GREW\t") and "420" in line
                for line in found.lines
            ),
            found.lines,
        )

    def test_band_growth_plain_save_refuses_and_the_entry_stands(self):
        sized(self.root, "src/signals.py", 549)
        found = file_cap(self.root, save_baseline=self.BASELINE)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "baseline-raise-refused")
        self.assertEqual(
            self._records(), [{"path": "src/signals.py", "bytes": 420}]
        )

    def test_band_growth_banks_with_the_pair_at_the_final_size(self):
        sized(self.root, "src/signals.py", 549)
        found = file_cap(
            self.root,
            save_baseline=self.BASELINE,
            allow_raise=("the gale growth earned its size", "#663"),
        )
        self.assertEqual(found.status, "PASS", found.lines)
        entry = self._records()[0]
        self.assertEqual(entry["bytes"], 549)
        self.assertEqual(
            entry["raises"],
            [
                {
                    "from": 420,
                    "to": 549,
                    "reason": "the gale growth earned its size",
                    "issue": "#663",
                }
            ],
        )
        # After the save the bare read stands PASS, and no
        # other entry appears.
        self.assertEqual(file_cap(self.root).status, "PASS")
        self.assertEqual(len(self._records()), 1)

    def test_band_shrink_is_stale_and_names_the_standing_size(self):
        sized(self.root, "src/signals.py", 300)
        found = file_cap(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["stale"], 1)
        self.assertTrue(
            any(
                line.startswith("STALE\t")
                and "now stands at 300 bytes" in line
                for line in found.lines
            ),
            found.lines,
        )

    def test_band_vanish_is_stale_and_names_the_vanish(self):
        (self.root / "src/signals.py").unlink()
        sized(self.root, "src/small.py", 10)
        found = file_cap(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["stale"], 1)
        self.assertTrue(
            any(
                line.startswith("STALE\t") and "the file is gone" in line
                for line in found.lines
            ),
            found.lines,
        )


class FileCapMovedBaseTests(unittest.TestCase):
    """Issue #1243: the change judgement scoped to the change's
    own moves. The base ref moves while a change stands open:
    a sibling landing banks its own declared raise on the same
    entry, and the strict claim rule then read the change's
    honest claim as uncovered — the chain no longer started at
    the base's moved value, and the append-only leg taxed the
    claim for records the base gained after the claim was
    written. The scoped rule judges the claim against the
    merge base: a chain from any waypoint of the entry's own
    recorded history covers, records gained by the base after
    the merge base are not the claim's debt, and a record that
    stood at the merge base and is missing from the claim is
    still the pardon problem."""

    BASELINE = "design/file-cap-baseline.json"
    R0 = {
        "from": 100,
        "to": 150,
        "reason": "the standing record",
        "issue": "#873",
    }

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        write(self.root, "design/routes.yaml", PY_ROUTES)
        git(self.root, "init", "-q")
        git(self.root, "config", "user.email", "test@example.com")
        git(self.root, "config", "user.name", "Test")

    def _commit_all(self, message: str) -> None:
        git(self.root, "add", "-A")
        git(self.root, "commit", "-qm", message)

    def _head(self) -> str:
        return subprocess.run(
            ["git", "-C", str(self.root), "rev-parse", "HEAD"],
            check=True,
            capture_output=True,
            text=True,
        ).stdout.strip()

    def _write_baseline(self, records: list) -> None:
        write(self.root, self.BASELINE, json.dumps(records, indent=2) + "\n")

    def _diverged_base(self) -> None:
        """The merge base stands at 150 under R0; the base ref
        then moves to 200 under a sibling's own declared raise
        (R1), and HEAD returns to the divergence point, where
        the change is built."""
        sized(self.root, "src/big.py", 150)
        self._write_baseline(
            [{"path": "src/big.py", "bytes": 150, "raises": [self.R0]}]
        )
        self._commit_all("the divergence point")
        divergence = self._head()
        sized(self.root, "src/big.py", 200)
        self._write_baseline(
            [
                {
                    "path": "src/big.py",
                    "bytes": 200,
                    "raises": [
                        self.R0,
                        {
                            "from": 150,
                            "to": 200,
                            "reason": "a sibling landing's growth",
                            "issue": "#999",
                        },
                    ],
                }
            ]
        )
        self._commit_all("the base moves under a sibling landing")
        git(self.root, "branch", "moved-base")
        git(self.root, "checkout", "-q", divergence)

    def _claim(self, size: int, raises: list) -> None:
        sized(self.root, "src/big.py", size)
        self._write_baseline(
            [{"path": "src/big.py", "bytes": size, "raises": raises}]
        )
        self._commit_all("the change")

    def test_a_claim_written_against_an_older_base_still_covers(self):
        self._diverged_base()
        self._claim(
            250,
            [
                self.R0,
                {
                    "from": 150,
                    "to": 250,
                    "reason": "this change's growth, declared",
                    "issue": "#1243",
                },
            ],
        )
        found = file_cap(self.root, change_base="moved-base")
        self.assertEqual(found.status, "PASS", found.lines)

    def test_a_record_removed_since_the_merge_base_still_fails(self):
        self._diverged_base()
        self._claim(
            250,
            [
                {
                    "from": 150,
                    "to": 250,
                    "reason": "this change's growth, declared",
                    "issue": "#1243",
                }
            ],
        )
        found = file_cap(self.root, change_base="moved-base")
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertTrue(
            any("merge base" in line for line in found.lines),
            found.lines,
        )

    def test_a_chain_from_no_waypoint_still_fails(self):
        self._diverged_base()
        self._claim(
            250,
            [
                self.R0,
                {
                    "from": 120,
                    "to": 250,
                    "reason": "a chain from nowhere",
                    "issue": "#1243",
                },
            ],
        )
        found = file_cap(self.root, change_base="moved-base")
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertEqual(found.fields.get("change_claim_problems"), 1)

    def test_a_malformed_record_still_fails(self):
        self._diverged_base()
        self._claim(
            250,
            [
                self.R0,
                {
                    "from": 150,
                    "to": 250,
                    "reason": "",
                    "issue": "#1243",
                },
            ],
        )
        found = file_cap(self.root, change_base="moved-base")
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertTrue(
            any("cannot stand" in line for line in found.lines),
            found.lines,
        )

    def test_undeclared_growth_still_fails_against_a_moved_base(self):
        self._diverged_base()
        sized(self.root, "src/big.py", 250)
        self._commit_all("the change, claiming nothing")
        found = file_cap(self.root, change_base="moved-base")
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertTrue(
            any(
                line.startswith("GREW") and "src/big.py" in line
                for line in found.lines
            ),
            found.lines,
        )

    def test_a_dupe_claim_written_against_an_older_base_still_covers(self):
        # The dupe half under the same scoping: the base gains a
        # third path under its own record after the merge base;
        # the change's claim, chained from the merge base's
        # paths to its own third path, still covers.
        write(self.root, "design/routes.yaml", PY_ROUTES)
        sized(self.root, "src/x/dup.py", 10)
        sized(self.root, "src/y/dup.py", 10)
        self._write_baseline(
            [
                {
                    "dupe": "dup.py",
                    "paths": ["src/x/dup.py", "src/y/dup.py"],
                }
            ]
        )
        self._commit_all("the divergence point")
        divergence = self._head()
        sized(self.root, "src/z/dup.py", 10)
        self._write_baseline(
            [
                {
                    "dupe": "dup.py",
                    "paths": [
                        "src/x/dup.py",
                        "src/y/dup.py",
                        "src/z/dup.py",
                    ],
                    "raises": [
                        {
                            "from": ["src/x/dup.py", "src/y/dup.py"],
                            "to": [
                                "src/x/dup.py",
                                "src/y/dup.py",
                                "src/z/dup.py",
                            ],
                            "reason": "a sibling landing's duplicate",
                            "issue": "#999",
                        }
                    ],
                }
            ]
        )
        self._commit_all("the base moves under a sibling landing")
        git(self.root, "branch", "moved-base")
        git(self.root, "checkout", "-q", divergence)
        sized(self.root, "src/w/dup.py", 10)
        self._write_baseline(
            [
                {
                    "dupe": "dup.py",
                    "paths": [
                        "src/x/dup.py",
                        "src/y/dup.py",
                        "src/w/dup.py",
                    ],
                    "raises": [
                        {
                            "from": ["src/x/dup.py", "src/y/dup.py"],
                            "to": [
                                "src/x/dup.py",
                                "src/y/dup.py",
                                "src/w/dup.py",
                            ],
                            "reason": "this change's duplicate, declared",
                            "issue": "#1243",
                        }
                    ],
                }
            ]
        )
        self._commit_all("the change")
        found = file_cap(self.root, change_base="moved-base")
        self.assertEqual(found.status, "PASS", found.lines)


if __name__ == "__main__":
    unittest.main()
