"""Tests for the door/job keying of affected selection (issue #1563).

The keying is pinned over a throwaway tree whose routes map
joins two packages to two doors: a suite's key derives from
that join, a declaration's stated addresses are judged
against the map (a door or job the map does not carry is
refused in plain words), a changed file no test imports
selects its door's suite instead of the corpus, a file
standing in the doorless root suite selects that suite
itself, a file no key of any kind reaches keeps the
whole-suite safe default, the run
plan's precision figure reads selected suites against
touched suites with the always-run suite named apart, and
the main-side miss read names a failing suite the merged
range's selection never ran. The generated CI surface is
pinned in its run-plan form: the partial on the PR, the
full corpus on a push, under the completion loop's
concurrency group.
"""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from gameright.prove.affected import load_declaration
from gameright.prove.affectedci import render_ci_workflow
from gameright.prove.affecteddoors import suite_keying
from gameright.prove.affectedrun import affected


def write(root: Path, rel: str, text: str) -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


ROUTES = """\
version: 1
doors:
  alpha-door:
    file: docs/alpha.md
    systems: [gameright-alpha]
    jobs:
      work: docs/alpha.md
  beta-door:
    file: docs/beta.md
    systems: [gameright-beta]
    jobs:
      work: docs/beta.md
"""

DECLARATION = """\
test_roots: [tests, packages/gameright-alpha/tests, packages/gameright-beta/tests]
full_triggers: [pyproject.toml, design/affected.yaml]
always_suites: [tests]
no_tests: [docs/, *.md]
paths:
  "design/*.json": [beta-door]
"""

ALPHA = "packages/gameright-alpha/tests"
BETA = "packages/gameright-beta/tests"


def make_tree(root: Path, declaration: str = DECLARATION) -> Path:
    write(root, "design/routes.yaml", ROUTES)
    write(root, "design/affected.yaml", declaration)
    for pkg, mod in (("gameright-alpha", "gameright_alpha"), ("gameright-beta", "gameright_beta")):
        write(root, f"packages/{pkg}/pyproject.toml", f'[project]\nname = "{pkg}"\n')
        write(root, f"packages/{pkg}/src/{mod}/__init__.py", "")
        write(root, f"packages/{pkg}/src/{mod}/core.py", "VALUE = 1\n")
        write(root, f"packages/{pkg}/tests/test_{mod}.py", f"from {mod}.core import VALUE\n")
    write(root, "tests/test_root.py", "# the tree-wide guard layer\n")
    return root


class DoorKeyingTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = make_tree(Path(self._tmp.name))

    def select(self, files, **kw):
        return affected(self.root, files_arg=",".join(files), **kw)

    def test_suite_keying_derives_from_the_routes_join(self):
        decl, problem = load_declaration(self.root)
        self.assertEqual(problem, "")
        keying, unkeyed = suite_keying(self.root, decl.test_roots, decl.suites)
        self.assertEqual(keying[ALPHA], ("alpha-door",))
        self.assertEqual(keying[BETA], ("beta-door",))
        # The root suite keys to no door — the map's doorless
        # row — and stands named as unkeyed.
        self.assertEqual(keying["tests"], ())
        self.assertEqual(unkeyed, ["tests"])

    def test_keyed_data_file_selects_its_doors_suite_not_the_corpus(self):
        found = self.select(["design/banks.json"])
        self.assertFalse(found.fields["full_suite"])
        # The RESULT field carries the count (issue #1554);
        # the module and its derivation stand in the body
        # listing.
        self.assertEqual(found.fields["selected"], 1)
        listing = next(
            line for line in found.lines
            if line.strip().startswith("packages.gameright-beta.tests.test_gameright_beta")
        )
        self.assertIn("door keying", listing)

    def test_job_grained_address_keys_its_door(self):
        decl = DECLARATION.replace("[beta-door]", "[beta-door.work]")
        root = make_tree(Path(self._tmp.name) / "jobgrain", decl)
        found = affected(root, files_arg="design/banks.json")
        self.assertFalse(found.fields["full_suite"])
        self.assertEqual(found.fields["selected"], 1)
        self.assertTrue(any(
            line.strip().startswith("packages.gameright-beta.tests.test_gameright_beta")
            for line in found.lines
        ))

    def test_unimported_module_keys_to_its_packages_suite(self):
        write(self.root, "packages/gameright-alpha/src/gameright_alpha/newmod.py", "NEW = 3\n")
        found = self.select(["packages/gameright-alpha/src/gameright_alpha/newmod.py"])
        self.assertFalse(found.fields["full_suite"])
        self.assertEqual(found.fields["selected"], 1)
        self.assertTrue(any(
            line.strip().startswith("packages.gameright-alpha.tests.test_gameright_alpha")
            for line in found.lines
        ))

    def test_unkeyed_file_keeps_the_safe_default(self):
        found = self.select(["mystery.bin"])
        self.assertTrue(found.fields["full_suite"])
        self.assertTrue(any("unmapped" in line for line in found.lines))

    def test_file_standing_in_the_doorless_suite_selects_that_suite(self):
        # Issue #2007: a path standing in the root suite — a
        # test file the change removes, a fixture the suite
        # reads — keys to no door, the map declaring the
        # suite doorless; it selects its own suite, not the
        # corpus the safe default charged for it.
        for path in ("tests/test_removed.py", "tests/fixture.json"):
            found = self.select([path])
            self.assertFalse(found.fields["full_suite"], path)
            self.assertEqual(found.fields["selected"], 1, path)
            listing = next(
                line for line in found.lines
                if line.strip().startswith("tests.test_root")
            )
            self.assertIn("doorless", listing)

    def test_address_the_map_does_not_carry_is_refused(self):
        for bad in ("[nope-door]", "[beta-door.nope]"):
            decl = DECLARATION.replace("[beta-door]", bad)
            root = make_tree(Path(self._tmp.name) / f"bad{len(bad)}", decl)
            _decl, problem = load_declaration(root)
            self.assertNotEqual(problem, "", f"{bad} was accepted")
            self.assertIn("nope", problem)
            found = affected(root, files_arg="design/banks.json")
            self.assertEqual(found.status, "FAIL")

    def test_precision_figures_read_selected_against_touched(self):
        out = Path(self._tmp.name) / "suites.txt"
        found = self.select(
            ["packages/gameright-alpha/src/gameright_alpha/core.py", "design/banks.json"],
            pr=True,
            suites_out=str(out),
        )
        self.assertEqual(found.fields["suites"], [ALPHA, BETA, "tests"])
        self.assertEqual(found.fields["suites_affected"], [ALPHA, BETA])
        self.assertEqual(found.fields["suites_always"], ["tests"])
        self.assertEqual(found.fields["suites_touched"], [ALPHA])
        # The banks file's door keying selected beta, which the
        # import reach does not touch: precision 1 of 2, and
        # every touched suite ran: coverage 1 of 1.
        self.assertEqual(found.fields["precision"], [1, 2])
        self.assertEqual(found.fields["coverage"], [1, 1])
        self.assertEqual(
            out.read_text(encoding="utf-8").splitlines(), [ALPHA, BETA, "tests"]
        )
        self.assertTrue(
            any("precision — 1 of 2" in line for line in found.lines)
        )

    def test_miss_read_names_a_failing_suite_outside_the_selection(self):
        change = "packages/gameright-alpha/src/gameright_alpha/core.py"
        found = self.select([change], misses=True, failed_suites=BETA)
        self.assertEqual(found.fields["misses"], [BETA])
        self.assertTrue(any("selection miss" in line for line in found.lines))
        inside = self.select([change], misses=True, failed_suites=ALPHA)
        self.assertEqual(inside.fields["misses"], [])
        # The always-run suite ran by construction; its
        # failure on main is a failure, never a miss.
        always = self.select([change], misses=True, failed_suites="tests")
        self.assertEqual(always.fields["misses"], [])


READERS_DECLARATION = """\
test_roots: [tests, packages/gameright-alpha/tests, packages/gameright-beta/tests]
full_triggers: [pyproject.toml, design/affected.yaml]
always_suites: [tests]
no_tests: [docs/, *.md]
readers:
  "data/feeds.toml": [packages.gameright-alpha.tests.test_gameright_alpha, tests.test_root]
  "packages/gameright-beta/tests/fixture.toml": [packages.gameright-alpha.tests.test_gameright_alpha]
"""


class ReaderKeyingTests(unittest.TestCase):
    """The reader keying (issue #2092): a data file's named
    readers stand as its verdict — the verdict the import
    graph cannot derive (the file encloses in no package,
    or in a package whose tests are not its readers) and
    no door can name (a doorless suite's data keys to the
    suite itself)."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = make_tree(Path(self._tmp.name), READERS_DECLARATION)

    def select(self, files, **kw):
        return affected(self.root, files_arg=",".join(files), **kw)

    def test_named_readers_select_exactly_themselves(self):
        found = self.select(["data/feeds.toml"])
        self.assertFalse(found.fields["full_suite"])
        self.assertEqual(found.fields["selected"], 2)
        self.assertTrue(any(
            line.strip().startswith("packages.gameright-alpha.tests.test_gameright_alpha")
            and "reader keying" in line
            for line in found.lines
        ))
        self.assertTrue(any(
            line.strip().startswith("tests.test_root") for line in found.lines
        ))

    def test_reader_keying_answers_its_file_whole(self):
        # The fixture stands inside beta's suite, whose door
        # keying would select beta whole; the readers entry
        # names alpha's test alone, and the entry answers
        # the file whole — no widening through the home
        # suite beside it.
        found = self.select(["packages/gameright-beta/tests/fixture.toml"])
        self.assertFalse(found.fields["full_suite"])
        self.assertEqual(found.fields["selected"], 1)
        self.assertTrue(any(
            line.strip().startswith("packages.gameright-alpha.tests.test_gameright_alpha")
            for line in found.lines
        ))

    def test_a_reader_naming_no_standing_test_is_refused(self):
        decl = READERS_DECLARATION.replace("tests.test_root", "tests.test_absent")
        root = make_tree(Path(self._tmp.name) / "badreader", decl)
        _decl, problem = load_declaration(root)
        self.assertNotEqual(problem, "")
        self.assertIn("test_absent", problem)
        found = affected(root, files_arg="data/feeds.toml")
        self.assertEqual(found.status, "FAIL")


UNION_DECLARATION = """\
test_roots: [tests, packages/gameright-alpha/tests, packages/gameright-beta/tests]
full_triggers: [pyproject.toml, design/affected.yaml]
always_suites: [tests]
no_tests: [docs/, *.md]
paths:
  "packages/gameright-alpha/src/gameright_alpha/*.py": [beta-door]
"""


class DeclaredKeyingBesideGraphTests(unittest.TestCase):
    """The declared `paths:` keying stands beside the graph
    (issue #2189): a changed module its own package's tests
    reach still selects the suites its declared entries
    key — the composed registry's defining surfaces are the
    standing case, judged whole by suites no import edge
    reaches."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = make_tree(Path(self._tmp.name), UNION_DECLARATION)

    def test_a_reached_module_selects_its_declared_doors_suites_beside_its_own(self):
        found = affected(
            self.root,
            files_arg="packages/gameright-alpha/src/gameright_alpha/core.py",
            pr=True,
            suites_out=str(Path(self._tmp.name) / "suites.txt"),
        )
        self.assertFalse(found.fields["full_suite"])
        # Alpha's own test by the graph's reach; beta's
        # suite whole by the declared entry; the root suite
        # by the always-run union of the PR form.
        self.assertEqual(found.fields["suites"], [ALPHA, BETA, "tests"])
        self.assertTrue(any(
            "declared keying" in line and "beside the import graph" in line
            for line in found.lines
        ))


class EmittedRunPlanTests(unittest.TestCase):
    def test_the_generated_surface_carries_the_run_plan(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_tree(Path(tmp))
            decl, problem = load_declaration(root)
            self.assertEqual(problem, "")
            text = render_ci_workflow(decl)
        # The partial on the PR, the full corpus on a push.
        self.assertIn("--pr --run", text)
        self.assertIn("--all --run", text)
        self.assertIn("github.event_name == 'pull_request'", text)
        # The completion loop, in the platform's idiom: one
        # run in flight per ref, never cancelled in progress,
        # and the push checkout naming the branch itself, so
        # an owed run tests the latest head.
        self.assertIn("concurrency:", text)
        self.assertIn("cancel-in-progress: false", text)
        self.assertIn("ref: main", text)


if __name__ == "__main__":
    unittest.main()
