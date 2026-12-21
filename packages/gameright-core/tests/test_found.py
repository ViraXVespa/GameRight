"""Shared found-machinery tests: the routes.yaml subset parser, the
jobs-shape check its consumers share, and the git/gh runner
contracts (issue #288)."""
import os
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import gameright.core.found as found_module

from gameright.core.found import (
    DEFAULT_CODE_ROOTS,
    RootRefusal,
    _root,
    boot_budgets,
    boot_max,
    code_roots,
    conflicts_with,
    fetch_ban,
    parse_routes,
    read_routes,
    routes_jobs,
    ship_config,
    stray_ok,
    task_owners,
)


class RootResolutionTests(unittest.TestCase):
    """A relative --root resolves to the same absolute path as the
    same root given absolutely: consumers hand the root to
    subprocesses as both cwd and a path argument (the Godot gates)
    or join it onto paths derived from it (ship notes), so an
    unresolved relative root was applied twice."""

    def ctx(self, root):
        return types.SimpleNamespace(args=types.SimpleNamespace(root=root))

    def test_relative_root_resolves(self):
        got = _root(self.ctx("some/relative/tree"))
        self.assertTrue(got.is_absolute())
        self.assertEqual(got, Path("some/relative/tree").resolve())

    def test_dot_root_resolves_to_the_cwd(self):
        self.assertEqual(_root(self.ctx(".")), Path.cwd().resolve())

    def test_absolute_root_is_unchanged(self):
        absolute = str(Path(__file__).resolve().parent)
        self.assertEqual(_root(self.ctx(absolute)), Path(absolute))


class DefaultRootTests(unittest.TestCase):
    """No --root: the root is the project tree the working directory
    stands in, found by the marker walk — and outside any tree the
    resolver refuses plainly instead of inventing a root from the
    code's own location (issue #137: the old walk started at the
    code's file and fell back to a counted parent, which for a pip
    install is the venv's site-packages, so commands read — and
    init wrote — a phantom tree there)."""

    def ctx(self):
        return types.SimpleNamespace(args=types.SimpleNamespace(root=None))

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.base = Path(self._tmp.name).resolve()
        self._cwd = os.getcwd()
        self.addCleanup(os.chdir, self._cwd)

    def _tree(self, name, markers):
        tree = self.base / name
        tree.mkdir(parents=True)
        for marker in markers:
            if marker in (".git", "design", "changelog"):
                (tree / marker).mkdir()
            elif marker == "project.godot":
                (tree / marker).write_text("", encoding="utf-8")
            elif marker == "CHANGELOG.md":
                (tree / marker).write_text("", encoding="utf-8")
        return tree

    def test_cwd_at_the_tree_root_resolves_there(self):
        tree = self._tree("tree", (".git",))
        os.chdir(tree)
        self.assertEqual(_root(self.ctx()), tree)

    def test_cwd_in_a_nested_subdir_resolves_to_the_tree(self):
        tree = self._tree("tree", (".git",))
        nested = tree / "a" / "b" / "c"
        nested.mkdir(parents=True)
        os.chdir(nested)
        self.assertEqual(_root(self.ctx()), tree)

    def test_each_marker_marks_a_tree(self):
        shapes = (
            (".git",),
            ("design",),
            ("project.godot",),
            ("CHANGELOG.md", "changelog"),
        )
        for i, markers in enumerate(shapes):
            with self.subTest(markers=markers):
                tree = self._tree(f"tree{i}", markers)
                os.chdir(tree)
                self.assertEqual(_root(self.ctx()), tree)

    def test_outside_any_tree_refuses_and_writes_nothing(self):
        bare = self.base / "bare"
        (bare / "sub").mkdir(parents=True)
        os.chdir(bare / "sub")
        with self.assertRaises(RootRefusal) as caught:
            _root(self.ctx())
        message = str(caught.exception)
        self.assertIn("No project root found", message)
        self.assertIn(".git", message)
        self.assertIn("design/", message)
        # The refusal came before anything was read or written: the
        # bare tree is exactly as it was made.
        self.assertEqual([p.name for p in bare.iterdir()], ["sub"])
        self.assertEqual(list((bare / "sub").iterdir()), [])

    def test_the_codes_own_location_no_longer_matters(self):
        # The installed shape, as in test_generate's F6 pins: the
        # package's file sits in a fake site-packages with no marker
        # above it. Resolution ignores it — a marked tree under the
        # working directory still resolves...
        fake = str(
            self.base
            / "venv"
            / "lib"
            / "site-packages"
            / "gameright"
            / "core"
            / "found.py"
        )
        tree = self._tree("tree", (".git",))
        os.chdir(tree)
        with mock.patch.object(found_module, "__file__", fake):
            self.assertEqual(_root(self.ctx()), tree)
        # ...and an unmarked working directory refuses, even though
        # this test's own code lives inside a checkout (the old walk
        # would have returned that checkout).
        bare = self.base / "bare"
        bare.mkdir()
        os.chdir(bare)
        with mock.patch.object(found_module, "__file__", fake):
            with self.assertRaises(RootRefusal):
                _root(self.ctx())


class ParseRoutesTests(unittest.TestCase):
    def test_mapping_jobs_parse_as_a_mapping(self):
        data = parse_routes(
            "doors:\n"
            "  ui:\n"
            "    file: design/ui.md\n"
            "    jobs:\n"
            "      pause: design/ui-pause.md\n"
        )
        self.assertEqual(data["doors"]["ui"]["jobs"], {"pause": "design/ui-pause.md"})

    def test_flow_list_parses_as_a_list_not_literal_text(self):
        data = parse_routes(
            "doors:\n"
            "  ui:\n"
            "    file: design/ui.md\n"
            "    jobs: [pause, settings]\n"
        )
        self.assertEqual(data["doors"]["ui"]["jobs"], ["pause", "settings"])

    def test_block_list_parses_as_a_list(self):
        data = parse_routes(
            "doors:\n"
            "  ui:\n"
            "    file: design/ui.md\n"
            "    jobs:\n"
            "      - pause\n"
            "      - settings\n"
        )
        self.assertEqual(data["doors"]["ui"]["jobs"], ["pause", "settings"])

    def test_trailing_comment_outside_quotes_is_not_the_scalar(self):
        # Issue #1254: a trailing ` #` outside quotes is not the scalar.
        pair = "depthdriver/smoke/media.py|sound.wav"
        bare = f'checks:\n  diff-drift:\n    allow:\n      - "{pair}"\n'
        marked = bare[:-1] + "  # release-check: allow (deliberate)\n"
        self.assertEqual(parse_routes(marked), parse_routes(bare))
        self.assertEqual(parse_routes(marked)["checks"]["diff-drift"]["allow"], [pair])
        scan = found_module._subset_scan_problem
        self.assertEqual(scan(marked, "prove-rules", lambda s: s[:80]), "")
        kept = parse_routes('title: "PR #1023"\nplain: foo#bar\n')
        self.assertEqual((kept["title"], kept["plain"]), ("PR #1023", "foo#bar"))
        flow = f'allow: ["{pair}"]  # release-check: allow (deliberate)\n'
        self.assertEqual(parse_routes(flow)["allow"], [pair])
        self.assertEqual(scan(flow, "prove-rules", lambda s: s[:80]), "")

    def test_empty_flow_list_is_an_empty_list(self):
        data = parse_routes("doors:\n  ui:\n    jobs: []\n")
        self.assertEqual(data["doors"]["ui"]["jobs"], [])

    def test_double_quoted_scalar_decodes_its_escapes(self):
        # Issue #925: a double-quoted scalar's text is its
        # escapes decoded, as YAML defines — a reader that
        # strips only the outer quotes hands consumers a
        # string the author never wrote.
        data = parse_routes(
            "doors:\n"
            "  ui:\n"
            '    run: "python3 -c \\"import sys\\" tail"\n'
        )
        self.assertEqual(
            data["doors"]["ui"]["run"], 'python3 -c "import sys" tail'
        )

    def test_double_quoted_escape_forms(self):
        data = parse_routes(
            "doors:\n"
            "  ui:\n"
            '    backslash: "a\\\\b"\n'
            '    newline: "a\\nb"\n'
            '    hex: "\\x41\\u00e9"\n'
        )
        ui = data["doors"]["ui"]
        self.assertEqual(ui["backslash"], "a\\b")
        self.assertEqual(ui["newline"], "a\nb")
        self.assertEqual(ui["hex"], "Aé")

    def test_single_quoted_scalar_keeps_its_backslashes(self):
        # YAML gives a single-quoted scalar no escapes to
        # decode: what stands between the quotes stands.
        data = parse_routes("doors:\n  ui:\n    run: 'a\\nb'\n")
        self.assertEqual(data["doors"]["ui"]["run"], "a\\nb")

    def test_unnamed_escape_keeps_its_literal_characters(self):
        data = parse_routes('doors:\n  ui:\n    run: "a\\db"\n')
        self.assertEqual(data["doors"]["ui"]["run"], "a\\db")


class RoutesJobsTests(unittest.TestCase):
    def test_mapping_is_fine(self):
        jobs, problem = routes_jobs({"jobs": {"pause": "design/ui-pause.md"}})
        self.assertEqual(jobs, {"pause": "design/ui-pause.md"})
        self.assertEqual(problem, "")

    def test_no_jobs_key_is_fine(self):
        self.assertEqual(routes_jobs({"file": "design/ui.md"}), ({}, ""))
        self.assertEqual(routes_jobs(None), ({}, ""))

    def test_empty_list_is_the_sanctioned_empty(self):
        self.assertEqual(routes_jobs({"jobs": []}), ({}, ""))

    def test_a_list_of_jobs_is_a_problem(self):
        jobs, problem = routes_jobs({"jobs": ["pause", "settings"]})
        self.assertEqual(jobs, {})
        self.assertIn('"jobs" must be a mapping', problem)

    def test_a_scalar_jobs_is_a_problem(self):
        jobs, problem = routes_jobs({"jobs": "pause"})
        self.assertEqual(jobs, {})
        self.assertIn('"jobs" must be a mapping', problem)


class ReadRoutesTests(unittest.TestCase):
    """Round-13 audit F1: read_routes is the honest reader — a file
    that cannot be read or does not parse comes back as a problem,
    never as an empty mapping a caller could mistake for "no
    routes". parse_routes alone returned {} for all of these."""

    def _write(self, td: str, data: bytes) -> Path:
        path = Path(td) / "routes.yaml"
        path.write_bytes(data)
        return path

    def test_valid_routes_read_back(self):
        with tempfile.TemporaryDirectory() as td:
            data, problem = read_routes(
                self._write(td, b"doors:\n  ui:\n    file: design/ui.md\n"))
            self.assertEqual(problem, "")
            self.assertEqual(data["doors"]["ui"]["file"], "design/ui.md")

    def test_unterminated_flow_value_is_a_problem(self):
        with tempfile.TemporaryDirectory() as td:
            data, problem = read_routes(self._write(td, b"doors: [a, b\n"))
            self.assertIsNone(data)
            self.assertNotEqual(problem, "")

    def test_binary_routes_are_a_problem(self):
        with tempfile.TemporaryDirectory() as td:
            data, problem = read_routes(self._write(td, b"\xff\xfe\x00\x01"))
            self.assertIsNone(data)
            self.assertNotEqual(problem, "")

    def test_empty_routes_are_a_problem(self):
        with tempfile.TemporaryDirectory() as td:
            data, problem = read_routes(self._write(td, b"# only a comment\n"))
            self.assertIsNone(data)
            self.assertNotEqual(problem, "")

    def test_list_only_routes_are_a_problem(self):
        with tempfile.TemporaryDirectory() as td:
            data, problem = read_routes(self._write(td, b"- a\n- b\n"))
            self.assertIsNone(data)
            self.assertNotEqual(problem, "")

    def test_missing_file_is_a_problem_not_a_crash(self):
        with tempfile.TemporaryDirectory() as td:
            data, problem = read_routes(Path(td) / "gone.yaml")
            self.assertIsNone(data)
            self.assertNotEqual(problem, "")


class CodeRootsTests(unittest.TestCase):
    """Issue #64: the code roots a tree declares in design/routes.yaml
    (top-level code_roots) are the live-code universe the verdict
    consumers share. Undeclared means the demo's live set; a broken
    declaration is a problem, never a silent default."""

    def _tree(self, td: str, routes_text: str | None) -> Path:
        root = Path(td)
        if routes_text is not None:
            (root / "design").mkdir(parents=True)
            (root / "design" / "routes.yaml").write_text(routes_text, encoding="utf-8")
        return root

    def test_no_routes_file_is_the_default_roots(self):
        with tempfile.TemporaryDirectory() as td:
            roots, problem = code_roots(self._tree(td, None))
            self.assertEqual(problem, "")
            self.assertEqual(roots, list(DEFAULT_CODE_ROOTS))

    def test_routes_without_code_roots_is_the_default_roots(self):
        with tempfile.TemporaryDirectory() as td:
            roots, problem = code_roots(
                self._tree(td, "doors:\n  map:\n    file: design/code-map.md\n"))
            self.assertEqual(problem, "")
            self.assertEqual(roots, list(DEFAULT_CODE_ROOTS))

    def test_flow_list_declaration(self):
        with tempfile.TemporaryDirectory() as td:
            roots, problem = code_roots(self._tree(td, "code_roots: [src]\n"))
            self.assertEqual(problem, "")
            self.assertEqual(roots, ["src"])

    def test_block_list_declaration_with_doors_beside_it(self):
        with tempfile.TemporaryDirectory() as td:
            roots, problem = code_roots(self._tree(
                td,
                "doors:\n  map:\n    file: design/code-map.md\n"
                "code_roots:\n  - src\n  - tools/data\n"))
            self.assertEqual(problem, "")
            self.assertEqual(roots, ["src", "tools/data"])

    def test_scalar_declaration_is_a_problem(self):
        with tempfile.TemporaryDirectory() as td:
            roots, problem = code_roots(self._tree(td, "code_roots: src\n"))
            self.assertEqual(roots, [])
            self.assertIn("code_roots", problem)

    def test_empty_list_declaration_is_a_problem(self):
        with tempfile.TemporaryDirectory() as td:
            roots, problem = code_roots(self._tree(td, "code_roots: []\n"))
            self.assertEqual(roots, [])
            self.assertIn("code_roots", problem)

    def test_escaping_and_absolute_entries_are_problems(self):
        for text in ("code_roots: [../outside]\n", "code_roots: [/abs]\n",
                     "code_roots: [.]\n"):
            with tempfile.TemporaryDirectory() as td:
                roots, problem = code_roots(self._tree(td, text))
                self.assertEqual(roots, [], text)
                self.assertIn("code_roots", problem, text)

    def test_unreadable_routes_are_a_problem(self):
        with tempfile.TemporaryDirectory() as td:
            root = self._tree(td, None)
            (root / "design").mkdir()
            (root / "design" / "routes.yaml").mkdir()  # a directory, not a file
            roots, problem = code_roots(root)
            self.assertEqual(roots, [])
            self.assertNotEqual(problem, "")


class StrayOkTests(unittest.TestCase):
    """Issue #283: the stray-ok folders a tree declares in
    design/routes.yaml (top-level stray_ok) are the fixture-script
    homes script-cap acquits of the stray rule — the demo's
    STRAY_OK as the tree's own data. Undeclared means an empty
    list; a broken declaration is a problem, never a silent
    default."""

    def _tree(self, td: str, routes_text: str | None) -> Path:
        root = Path(td)
        if routes_text is not None:
            (root / "design").mkdir(parents=True)
            (root / "design" / "routes.yaml").write_text(routes_text, encoding="utf-8")
        return root

    def test_no_routes_file_is_an_empty_list(self):
        with tempfile.TemporaryDirectory() as td:
            folders, problem = stray_ok(self._tree(td, None))
            self.assertEqual(problem, "")
            self.assertEqual(folders, [])

    def test_routes_without_stray_ok_is_an_empty_list(self):
        with tempfile.TemporaryDirectory() as td:
            folders, problem = stray_ok(self._tree(td, "code_roots: [src]\n"))
            self.assertEqual(problem, "")
            self.assertEqual(folders, [])

    def test_flow_list_declaration(self):
        with tempfile.TemporaryDirectory() as td:
            folders, problem = stray_ok(
                self._tree(td, "stray_ok: [benchmarks, examples]\n"))
            self.assertEqual(problem, "")
            self.assertEqual(folders, ["benchmarks", "examples"])

    def test_block_list_declaration_dedupes(self):
        with tempfile.TemporaryDirectory() as td:
            folders, problem = stray_ok(self._tree(
                td, "stray_ok:\n  - examples\n  - examples\n"))
            self.assertEqual(problem, "")
            self.assertEqual(folders, ["examples"])

    def test_scalar_declaration_is_a_problem(self):
        with tempfile.TemporaryDirectory() as td:
            folders, problem = stray_ok(self._tree(td, "stray_ok: examples\n"))
            self.assertEqual(folders, [])
            self.assertIn("stray_ok", problem)

    def test_empty_list_declaration_is_a_problem(self):
        with tempfile.TemporaryDirectory() as td:
            folders, problem = stray_ok(self._tree(td, "stray_ok: []\n"))
            self.assertEqual(folders, [])
            self.assertIn("stray_ok", problem)

    def test_nested_and_escaping_entries_are_problems(self):
        for text in ("stray_ok: [examples/deep]\n", "stray_ok: [../outside]\n",
                     "stray_ok: [/abs]\n"):
            with tempfile.TemporaryDirectory() as td:
                folders, problem = stray_ok(self._tree(td, text))
                self.assertEqual(folders, [], text)
                self.assertIn("stray_ok", problem, text)

    def test_unreadable_routes_are_a_problem(self):
        with tempfile.TemporaryDirectory() as td:
            root = self._tree(td, None)
            (root / "design").mkdir()
            (root / "design" / "routes.yaml").mkdir()  # a directory, not a file
            folders, problem = stray_ok(root)
            self.assertEqual(folders, [])
            self.assertNotEqual(problem, "")


class TaskOwnersTests(unittest.TestCase):
    """Issue #163: the task owners a tree declares in design/routes.yaml
    (top-level task_owners) are the only owners doc task enforces.
    Undeclared means None — any well-shaped name is the project's
    own business; a broken declaration is a problem, never a silent
    default."""

    def _tree(self, td: str, routes_text: str | None) -> Path:
        root = Path(td)
        if routes_text is not None:
            (root / "design").mkdir(parents=True)
            (root / "design" / "routes.yaml").write_text(routes_text, encoding="utf-8")
        return root

    def test_no_routes_file_is_undeclared(self):
        with tempfile.TemporaryDirectory() as td:
            owners, problem = task_owners(self._tree(td, None))
            self.assertEqual(problem, "")
            self.assertIsNone(owners)

    def test_routes_without_task_owners_is_undeclared(self):
        with tempfile.TemporaryDirectory() as td:
            owners, problem = task_owners(
                self._tree(td, "doors:\n  map:\n    file: design/code-map.md\n"))
            self.assertEqual(problem, "")
            self.assertIsNone(owners)

    def test_flow_list_declaration(self):
        with tempfile.TemporaryDirectory() as td:
            owners, problem = task_owners(self._tree(td, "task_owners: [library, docs]\n"))
            self.assertEqual(problem, "")
            self.assertEqual(owners, ["library", "docs"])

    def test_block_list_declaration_with_doors_beside_it(self):
        with tempfile.TemporaryDirectory() as td:
            owners, problem = task_owners(self._tree(
                td,
                "doors:\n  map:\n    file: design/code-map.md\n"
                "task_owners:\n  - build\n  - library\n"))
            self.assertEqual(problem, "")
            self.assertEqual(owners, ["build", "library"])

    def test_duplicate_entries_dedupe(self):
        with tempfile.TemporaryDirectory() as td:
            owners, problem = task_owners(self._tree(td, "task_owners: [docs, docs]\n"))
            self.assertEqual(problem, "")
            self.assertEqual(owners, ["docs"])

    def test_scalar_declaration_is_a_problem(self):
        with tempfile.TemporaryDirectory() as td:
            owners, problem = task_owners(self._tree(td, "task_owners: library\n"))
            self.assertIsNone(owners)
            self.assertIn("task_owners", problem)

    def test_empty_list_declaration_is_a_problem(self):
        with tempfile.TemporaryDirectory() as td:
            owners, problem = task_owners(self._tree(td, "task_owners: []\n"))
            self.assertIsNone(owners)
            self.assertIn("task_owners", problem)

    def test_misshapen_entries_are_problems(self):
        for text in ("task_owners: [Web Team]\n", "task_owners: [two words]\n",
                     "task_owners: [-leading-dash]\n"):
            with tempfile.TemporaryDirectory() as td:
                owners, problem = task_owners(self._tree(td, text))
                self.assertIsNone(owners, text)
                self.assertIn("task_owners", problem, text)

    def test_unreadable_routes_are_a_problem(self):
        with tempfile.TemporaryDirectory() as td:
            root = self._tree(td, None)
            (root / "design").mkdir()
            (root / "design" / "routes.yaml").mkdir()  # a directory, not a file
            owners, problem = task_owners(root)
            self.assertIsNone(owners)
            self.assertNotEqual(problem, "")


class RouteBucketTests(unittest.TestCase):
    """Issue #187: the routes buckets (conflicts_with / boot_max /
    fetch_ban / boot_budgets) read through found, on the
    task_owners discipline: undeclared — no routes file, no key,
    an empty {} — is None and judges nothing; a broken declaration
    is a problem in plain words, never a silent default."""

    def _tree(self, td: str, routes_text: str | None) -> Path:
        root = Path(td)
        if routes_text is not None:
            (root / "design").mkdir(parents=True)
            (root / "design" / "routes.yaml").write_text(routes_text, encoding="utf-8")
        return root

    def test_no_routes_file_is_undeclared(self):
        with tempfile.TemporaryDirectory() as td:
            root = self._tree(td, None)
            for accessor in (conflicts_with, boot_max, fetch_ban, boot_budgets):
                entries, problem = accessor(root)
                self.assertEqual(problem, "", accessor)
                self.assertIsNone(entries, accessor)

    def test_empty_buckets_are_undeclared(self):
        with tempfile.TemporaryDirectory() as td:
            root = self._tree(
                td, "conflicts_with: {}\nboot_max: {}\nfetch_ban: {}\nboot_budgets: {}\n"
            )
            for accessor in (conflicts_with, boot_max, fetch_ban, boot_budgets):
                entries, problem = accessor(root)
                self.assertEqual(problem, "", accessor)
                self.assertIsNone(entries, accessor)

    def test_declared_buckets_parse(self):
        with tempfile.TemporaryDirectory() as td:
            root = self._tree(
                td,
                "conflicts_with:\n  combat:\n    - ui\n"
                "boot_max:\n  default:\n    - AGENTS.md\n"
                "fetch_ban:\n  design/combat.md:\n    - reopen the agents file\n",
            )
            entries, problem = conflicts_with(root)
            self.assertEqual(problem, "")
            self.assertEqual(entries, {"combat": ["ui"]})
            entries, problem = boot_max(root)
            self.assertEqual(problem, "")
            self.assertEqual(entries, {"default": ["AGENTS.md"]})
            entries, problem = fetch_ban(root)
            self.assertEqual(problem, "")
            self.assertEqual(entries, {"design/combat.md": ["reopen the agents file"]})

    def test_scalar_bucket_is_a_problem(self):
        with tempfile.TemporaryDirectory() as td:
            entries, problem = conflicts_with(self._tree(td, "conflicts_with: combat\n"))
            self.assertIsNone(entries)
            self.assertIn("conflicts_with", problem)

    def test_bucket_entry_that_is_not_a_list_is_a_problem(self):
        with tempfile.TemporaryDirectory() as td:
            entries, problem = boot_max(self._tree(td, "boot_max:\n  default: AGENTS.md\n"))
            self.assertIsNone(entries)
            self.assertIn("boot_max", problem)
            self.assertIn("default", problem)

    def test_boot_budgets_parse(self):
        with tempfile.TemporaryDirectory() as td:
            root = self._tree(
                td,
                "boot_budgets:\n"
                "  files:\n"
                "    AGENTS.md: 4000\n"
                "  sets:\n"
                "    default_boot:\n"
                "      bytes: 20000\n"
                "      files: [AGENTS.md, protocol/work-cycle.md]\n"
                "  unbudgeted:\n"
                "    - design/big.md\n",
            )
            budgets, problem = boot_budgets(root)
            self.assertEqual(problem, "")
            self.assertEqual(budgets.files, {"AGENTS.md": 4000})
            self.assertEqual(
                budgets.sets,
                {"default_boot": (20000, ("AGENTS.md", "protocol/work-cycle.md"))},
            )
            self.assertEqual(budgets.unbudgeted, ("design/big.md",))

    def test_boot_budgets_non_numeric_cap_is_a_problem(self):
        with tempfile.TemporaryDirectory() as td:
            budgets, problem = boot_budgets(
                self._tree(td, "boot_budgets:\n  files:\n    AGENTS.md: plenty\n")
            )
            self.assertIsNone(budgets)
            self.assertIn("whole number of bytes", problem)

    def test_boot_budgets_unknown_section_is_a_problem(self):
        with tempfile.TemporaryDirectory() as td:
            budgets, problem = boot_budgets(
                self._tree(td, "boot_budgets:\n  ceilings:\n    AGENTS.md: 4000\n")
            )
            self.assertIsNone(budgets)
            self.assertIn("ceilings", problem)

    def test_boot_budgets_set_without_bytes_is_a_problem(self):
        with tempfile.TemporaryDirectory() as td:
            budgets, problem = boot_budgets(
                self._tree(
                    td,
                    "boot_budgets:\n  sets:\n    default_boot:\n"
                    "      files: [AGENTS.md]\n",
                )
            )
            self.assertIsNone(budgets)
            self.assertIn("default_boot", problem)


class ShipConfigTests(unittest.TestCase):
    """Issue #112: the ship target a tree declares in design/routes.yaml
    (top-level ship) selects the ship group's export path. Undeclared
    means the pages default, byte-for-byte the demo-era behaviour; a
    broken declaration is a problem, never a silent default."""

    PAGES = {
        "target": "pages",
        "preset": "Web",
        "channel": "",
        "source": "",
        "music": None,
        "mip_dirs": None,
    }

    def _tree(self, td: str, routes_text: str | None) -> Path:
        root = Path(td)
        if routes_text is not None:
            (root / "design").mkdir(parents=True)
            (root / "design" / "routes.yaml").write_text(routes_text, encoding="utf-8")
        return root

    def test_no_routes_file_is_the_pages_default(self):
        with tempfile.TemporaryDirectory() as td:
            config, problem = ship_config(self._tree(td, None))
            self.assertEqual(problem, "")
            self.assertEqual(config, self.PAGES)

    def test_routes_without_ship_is_the_pages_default(self):
        with tempfile.TemporaryDirectory() as td:
            config, problem = ship_config(
                self._tree(td, "doors:\n  map:\n    file: design/code-map.md\n"))
            self.assertEqual(problem, "")
            self.assertEqual(config, self.PAGES)

    def test_itch_declaration(self):
        with tempfile.TemporaryDirectory() as td:
            config, problem = ship_config(self._tree(
                td,
                'ship:\n  target: itch\n  preset: "Windows Desktop"\n'
                "  channel: windows\n"))
            self.assertEqual(problem, "")
            self.assertEqual(
                config,
                {
                    "target": "itch",
                    "preset": "Windows Desktop",
                    "channel": "windows",
                    "source": "",
                    "music": None,
                    "mip_dirs": None,
                },
            )

    def test_pages_declaration_with_its_own_preset(self):
        with tempfile.TemporaryDirectory() as td:
            config, problem = ship_config(self._tree(
                td, "ship:\n  target: pages\n  preset: Web Small\n"))
            self.assertEqual(problem, "")
            self.assertEqual(config["target"], "pages")
            self.assertEqual(config["preset"], "Web Small")

    def test_unknown_target_is_a_problem(self):
        with tempfile.TemporaryDirectory() as td:
            config, problem = ship_config(self._tree(
                td, "ship:\n  target: steam\n"))
            self.assertIn("steam", problem)
            self.assertIn("pages", problem)

    def test_unknown_key_is_a_problem(self):
        with tempfile.TemporaryDirectory() as td:
            config, problem = ship_config(self._tree(
                td, "ship:\n  target: pages\n  butler: yes\n"))
            self.assertIn("butler", problem)

    def test_itch_without_preset_is_a_problem(self):
        with tempfile.TemporaryDirectory() as td:
            config, problem = ship_config(self._tree(
                td, "ship:\n  target: itch\n  channel: windows\n"))
            self.assertIn("preset", problem)
            self.assertEqual(config["preset"], "")

    def test_itch_without_channel_is_a_problem(self):
        with tempfile.TemporaryDirectory() as td:
            config, problem = ship_config(self._tree(
                td, 'ship:\n  target: itch\n  preset: "Windows Desktop"\n'))
            self.assertIn("channel", problem)

    def test_scalar_section_is_a_problem(self):
        with tempfile.TemporaryDirectory() as td:
            config, problem = ship_config(self._tree(td, "ship: itch\n"))
            self.assertIn("ship", problem)

    def test_list_value_is_a_problem(self):
        with tempfile.TemporaryDirectory() as td:
            config, problem = ship_config(self._tree(
                td, "ship:\n  target: [itch]\n"))
            self.assertIn("target", problem)

    def test_unreadable_routes_are_a_problem(self):
        with tempfile.TemporaryDirectory() as td:
            root = self._tree(td, None)
            (root / "design").mkdir()
            (root / "design" / "routes.yaml").mkdir()  # a directory, not a file
            config, problem = ship_config(root)
            self.assertNotEqual(problem, "")

    def test_content_declaration(self):
        with tempfile.TemporaryDirectory() as td:
            config, problem = ship_config(self._tree(
                td, "ship:\n  target: pages\n  source: site\n"))
            self.assertEqual(problem, "")
            self.assertEqual(config["target"], "pages")
            self.assertEqual(config["source"], "site")

    def test_content_declaration_needs_no_target_line(self):
        with tempfile.TemporaryDirectory() as td:
            config, problem = ship_config(self._tree(
                td, "ship:\n  source: site\n"))
            self.assertEqual(problem, "")
            self.assertEqual(config["target"], "pages")
            self.assertEqual(config["source"], "site")

    def test_content_source_trailing_slash_is_normalized(self):
        with tempfile.TemporaryDirectory() as td:
            config, problem = ship_config(self._tree(
                td, "ship:\n  source: site/\n"))
            self.assertEqual(problem, "")
            self.assertEqual(config["source"], "site")

    def test_source_on_an_itch_tree_is_a_problem(self):
        with tempfile.TemporaryDirectory() as td:
            config, problem = ship_config(self._tree(
                td,
                'ship:\n  target: itch\n  preset: "Windows Desktop"\n'
                "  channel: windows\n  source: site\n"))
            self.assertIn("source", problem)
            self.assertIn("pages", problem)

    def test_source_and_preset_together_is_a_problem(self):
        with tempfile.TemporaryDirectory() as td:
            config, problem = ship_config(self._tree(
                td, "ship:\n  target: pages\n  preset: Web\n  source: site\n"))
            self.assertIn("preset", problem)
            self.assertIn("source", problem)

    def test_source_outside_the_tree_is_a_problem(self):
        for declared in ("../site", "/tmp/site", "."):
            with tempfile.TemporaryDirectory() as td:
                config, problem = ship_config(self._tree(
                    td, f"ship:\n  source: {declared}\n"))
                self.assertIn("source", problem, declared)

    def test_music_declaration_block_list(self):
        with tempfile.TemporaryDirectory() as td:
            config, problem = ship_config(self._tree(
                td,
                "ship:\n  target: pages\n  music:\n"
                "    - assets/audio/music_dungeon.mp3\n"
                "    - assets/audio/music_hub.wav\n"))
            self.assertEqual(problem, "")
            self.assertEqual(
                config["music"],
                ("assets/audio/music_dungeon.mp3", "assets/audio/music_hub.wav"),
            )

    def test_music_declaration_flow_list(self):
        with tempfile.TemporaryDirectory() as td:
            config, problem = ship_config(self._tree(
                td, "ship:\n  music: [assets/audio/theme.mp3]\n"))
            self.assertEqual(problem, "")
            self.assertEqual(config["music"], ("assets/audio/theme.mp3",))

    def test_music_declared_empty_is_an_empty_tuple(self):
        with tempfile.TemporaryDirectory() as td:
            config, problem = ship_config(self._tree(
                td, "ship:\n  music: []\n"))
            self.assertEqual(problem, "")
            self.assertEqual(config["music"], ())

    def test_music_scalar_is_a_problem(self):
        with tempfile.TemporaryDirectory() as td:
            config, problem = ship_config(self._tree(
                td, "ship:\n  music: assets/audio/theme.mp3\n"))
            self.assertIn("music", problem)
            self.assertIn("list", problem)

    def test_music_entry_outside_the_tree_is_a_problem(self):
        for declared in ("../theme.mp3", "/tmp/theme.mp3"):
            with tempfile.TemporaryDirectory() as td:
                config, problem = ship_config(self._tree(
                    td, f"ship:\n  music: [{declared}]\n"))
                self.assertIn("music", problem, declared)

    def test_mip_dirs_declaration(self):
        with tempfile.TemporaryDirectory() as td:
            config, problem = ship_config(self._tree(
                td,
                "ship:\n  mip_dirs: [assets/textures, assets/world/]\n"))
            self.assertEqual(problem, "")
            self.assertEqual(
                config["mip_dirs"], ("assets/textures", "assets/world")
            )

    def test_mip_dirs_scalar_is_a_problem(self):
        with tempfile.TemporaryDirectory() as td:
            config, problem = ship_config(self._tree(
                td, "ship:\n  mip_dirs: assets/sprites\n"))
            self.assertIn("mip_dirs", problem)
            self.assertIn("list", problem)


class GitRunnerTests(unittest.TestCase):
    """The one git runner (issue #288): (code, stdout, stderr),
    never raising — the contract every former private copy's
    callers now share."""

    def _run_result(self, code=0, out="", err=""):
        return types.SimpleNamespace(
            returncode=code, stdout=out, stderr=err
        )

    def test_success_returns_all_three(self):
        with mock.patch.object(
            found_module.subprocess, "run",
            return_value=self._run_result(0, "abc\n", ""),
        ) as run:
            code, out, err = found_module._git(Path("/tree"), "rev-parse", "HEAD")
        self.assertEqual((code, out, err), (0, "abc\n", ""))
        argv = run.call_args.args[0]
        self.assertEqual(argv[:3], ["git", "-C", str(Path("/tree"))])
        self.assertEqual(run.call_args.kwargs["timeout"], 60)

    def test_nonzero_keeps_stderr(self):
        with mock.patch.object(
            found_module.subprocess, "run",
            return_value=self._run_result(128, "", "fatal: nope"),
        ):
            code, out, err = found_module._git(Path("/tree"), "status")
        self.assertEqual((code, out, err), (128, "", "fatal: nope"))

    def test_spawn_failure_reads_as_code_1(self):
        with mock.patch.object(
            found_module.subprocess, "run", side_effect=OSError("no git")
        ):
            self.assertEqual(
                found_module._git(Path("/tree"), "status"), (1, "", "")
            )

    def test_timeout_parameter_reaches_the_spawn(self):
        with mock.patch.object(
            found_module.subprocess, "run",
            return_value=self._run_result(0, "", ""),
        ) as run:
            found_module._git(Path("/tree"), "tag", timeout=30)
        self.assertEqual(run.call_args.kwargs["timeout"], 30)

    def test_output_is_decoded_with_replacement(self):
        # Issue #832: the runner decodes with errors="replace", so
        # non-text bytes in a command's output cannot raise
        # UnicodeDecodeError inside the subprocess call.
        with mock.patch.object(
            found_module.subprocess, "run",
            return_value=self._run_result(0, "", ""),
        ) as run:
            found_module._git(Path("/tree"), "status")
        self.assertEqual(run.call_args.kwargs["errors"], "replace")

    def test_decode_error_reads_as_code_1(self):
        # Belt to the errors="replace" braces: a UnicodeDecodeError
        # escaping the spawn anyway still honours never-raises.
        with mock.patch.object(
            found_module.subprocess, "run",
            side_effect=UnicodeDecodeError(
                "utf-8", b"\xa4", 0, 1, "invalid start byte"
            ),
        ):
            self.assertEqual(
                found_module._git(Path("/tree"), "status"), (1, "", "")
            )

    def test_git_show_of_a_binary_blob_does_not_raise(self):
        # The type case from issue #832, end to end through real
        # git: a `git show` of a binary blob returns its exit code
        # and replacement-decoded text, never a raise.
        import subprocess as real_subprocess

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for argv in (
                ("init", "-q"),
                ("config", "user.email", "test@example.com"),
                ("config", "user.name", "Test"),
            ):
                real_subprocess.run(
                    ["git", "-C", str(root), *argv],
                    check=True, capture_output=True, text=True,
                )
            (root / "face.ttf").write_bytes(
                b"\x00\x01\xa4\xff" + bytes(range(256))
            )
            real_subprocess.run(
                ["git", "-C", str(root), "add", "-A"],
                check=True, capture_output=True, text=True,
            )
            real_subprocess.run(
                ["git", "-C", str(root), "commit", "-q", "-m", "binary"],
                check=True, capture_output=True, text=True,
            )
            code, out, _err = found_module._git(
                root, "show", "HEAD:face.ttf"
            )
            self.assertEqual(code, 0)
            self.assertIsInstance(out, str)


class GhSeamTests(unittest.TestCase):
    """The one gh seam (issue #288): stdout or None, JSON or None,
    and the on-path probe — the drift read's discipline."""

    def test_gh_returns_stdout_on_success(self):
        result = types.SimpleNamespace(returncode=0, stdout="{}", stderr="")
        with mock.patch.object(
            found_module.subprocess, "run", return_value=result
        ):
            self.assertEqual(found_module._gh("api", "repos/x"), "{}")

    def test_gh_none_on_failure_and_on_spawn_error(self):
        result = types.SimpleNamespace(returncode=1, stdout="", stderr="boom")
        with mock.patch.object(
            found_module.subprocess, "run", return_value=result
        ):
            self.assertIsNone(found_module._gh("api", "repos/x"))
        with mock.patch.object(
            found_module.subprocess, "run", side_effect=OSError("no gh")
        ):
            self.assertIsNone(found_module._gh("api", "repos/x"))

    def test_gh_decodes_with_replacement_and_never_raises_on_decode(self):
        # Issue #832: _gh carries the same never-raises contract
        # as _git — replacement decoding at the spawn, and a
        # UnicodeDecodeError escaping anyway still reads as None.
        result = types.SimpleNamespace(returncode=0, stdout="{}", stderr="")
        with mock.patch.object(
            found_module.subprocess, "run", return_value=result
        ) as run:
            self.assertEqual(found_module._gh("api", "repos/x"), "{}")
        self.assertEqual(run.call_args.kwargs["errors"], "replace")
        with mock.patch.object(
            found_module.subprocess, "run",
            side_effect=UnicodeDecodeError(
                "utf-8", b"\xa4", 0, 1, "invalid start byte"
            ),
        ):
            self.assertIsNone(found_module._gh("api", "repos/x"))

    def test_gh_json_parses_and_degrades(self):
        result = types.SimpleNamespace(
            returncode=0, stdout='{"a": 1}', stderr=""
        )
        with mock.patch.object(
            found_module.subprocess, "run", return_value=result
        ):
            self.assertEqual(found_module._gh_json("api", "x"), {"a": 1})
        result = types.SimpleNamespace(
            returncode=0, stdout="not json", stderr=""
        )
        with mock.patch.object(
            found_module.subprocess, "run", return_value=result
        ):
            self.assertIsNone(found_module._gh_json("api", "x"))

    def test_gh_on_path(self):
        with mock.patch.object(
            found_module.shutil, "which", return_value="/usr/bin/gh"
        ):
            self.assertTrue(found_module._gh_on_path())
        with mock.patch.object(
            found_module.shutil, "which", return_value=None
        ):
            self.assertFalse(found_module._gh_on_path())


if __name__ == "__main__":
    unittest.main()
