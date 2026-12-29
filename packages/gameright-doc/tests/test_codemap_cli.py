import io
import unittest
from pathlib import Path
from gameright.core import cli
from gameright.doc.codemap import (
    CLUSTER_SHAPES,
    add_path,
    build_check,
    build_patch,
    build_row,
    build_sweep,
    duplicate_rows,
    file_is_mapped,
    find_system,
    listed_file_paths,
    live_code,
    matches,
    parse_cm_rows,
    parse_rows,
    remove_path,
    rename_path,
    row_paths,
)
from gameright.core.registry import load_registry
from codemapkit import EMPTY_MAP, MAP, TreeCase, make_sweep_py_tree


class UnreadableMapTests(TreeCase):
    """A non-UTF-8 code map is a hand-authoring accident: every action
    refuses plainly (FAIL + the unreadable-code-map error field), never
    a UnicodeDecodeError traceback."""

    def setUp(self):
        super().setUp()
        (self.root / "design" / "code-map.md").write_bytes(b"\xff\xfe")

    def assert_unreadable(self, found):
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "unreadable-code-map")
        self.assertIn("not readable UTF-8 text", "\n".join(found.lines))

    def test_check_refuses(self):
        self.assert_unreadable(build_check(self.root))

    def test_row_refuses(self):
        self.assert_unreadable(build_row(self.root, "scripts/alpha.gd"))

    def test_sweep_refuses(self):
        self.assert_unreadable(build_sweep(self.root))

    def test_patch_refuses_and_writes_nothing(self):
        found = build_patch(self.root, "Alpha", ["scripts/new.gd"], [], [])
        self.assert_unreadable(found)
        self.assertEqual(
            (self.root / "design" / "code-map.md").read_bytes(), b"\xff\xfe"
        )

    def test_valid_map_still_passes(self):
        (self.root / "design" / "code-map.md").write_text(MAP, encoding="utf-8")
        self.assertEqual(build_check(self.root).status, "PASS")


class CliTests(TreeCase):
    def run_cli(self, argv):
        stream = io.StringIO()
        code = cli.main(argv, stream=stream, log_root=Path(self._tmp.name) / "wdb-logs")
        return code, stream.getvalue().splitlines()

    def test_check_dispatch_passes(self):
        code, lines = self.run_cli(["doc", "code-map", "check", "--root", str(self.root)])
        self.assertEqual(code, 0)
        self.assertTrue(lines[-1].startswith("RESULT PASS"))
        self.assertIn("action=check", lines[-1])

    def test_check_dispatch_passes_on_unmapped_with_the_note(self):
        # The kit map's scripts/ is claimed by Alpha and Beta
        # both — a stray there is issue #2021's ambiguous case
        # and fails. Narrow Beta to its subfolder so scripts/
        # has exactly one claimant and the stray is the
        # regeneration note this test exists for. Since issue
        # #2720 the default serve is the drift form: the stray
        # stands in the drift counts with the note naming the
        # counted set, and its line stands behind --all.
        (self.root / "design" / "code-map.md").write_text(
            MAP.replace(
                "`scripts/beta.gd`, `scripts/beta/` (`scripts/beta/beta_run.gd`)",
                "`scripts/beta/beta_run.gd`",
            ),
            encoding="utf-8",
        )
        (self.root / "scripts" / "stray.gd").write_text("extends Node\n", encoding="utf-8")
        code, lines = self.run_cli(["doc", "code-map", "check", "--root", str(self.root)])
        self.assertEqual(code, 0)
        self.assertTrue(lines[-1].startswith("RESULT PASS"))
        self.assertIn(
            "drift: unmapped 2 (derivable 2, unplaceable 0) "
            "ambiguous 0 missing 0 duplicate 0",
            lines,
        )
        self.assertTrue(
            any(
                line.startswith("note:") and "regeneration notes" in line
                for line in lines
            )
        )
        self.assertNotIn("UNMAPPED scripts/stray.gd", lines)
        code, lines = self.run_cli(
            ["doc", "code-map", "check", "--all", "--root", str(self.root)]
        )
        self.assertEqual(code, 0)
        self.assertIn("UNMAPPED scripts/stray.gd", lines)

    def test_patch_dispatch_with_comma_separated_adds(self):
        code, lines = self.run_cli(
            [
                "doc", "code-map", "patch", "--root", str(self.root),
                "--system", "Gamma",
                "--add", "scripts/gamma.gd,scripts/gamma_util.gd",
            ]
        )
        self.assertEqual(code, 0)
        self.assertIn("added=2", lines[-1])
        self.assertIn("`scripts/gamma.gd`", self.map_text())

    def test_row_dispatch(self):
        code, lines = self.run_cli(
            ["doc", "code-map", "row", "--root", str(self.root), "--path", "Dungeon"]
        )
        self.assertEqual(code, 1)  # no Dungeon row in the fixture: FAIL, exit 1
        code, lines = self.run_cli(
            ["doc", "code-map", "row", "--root", str(self.root), "--path", "beta_run"]
        )
        self.assertEqual(code, 0)
        self.assertTrue(any(line == "system: Beta" for line in lines))

    def test_registry_shape(self):
        registry = load_registry()
        command = registry.get("doc", "code-map")
        self.assertEqual(command.tool_name, "gameright_doc_code_map")
        actions = {arg.name: arg for arg in command.args}
        self.assertEqual(actions["action"].choices, ("check", "row", "patch", "sync", "sweep"))


if __name__ == "__main__":
    unittest.main()
