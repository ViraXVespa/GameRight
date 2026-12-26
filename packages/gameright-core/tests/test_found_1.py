from foundkit import *  # noqa: F401,F403
import os
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock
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
        # The installed shape, as in the generate tests' F6 pins: the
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
