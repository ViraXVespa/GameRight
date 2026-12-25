import tempfile
import unittest
from pathlib import Path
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
from codemapkit import CM_MAP, MAP, PY_FILES, PY_MAP, SCRIPTS, SRC_SCRIPTS, TreeCase, make_cm_tree, make_python_tree, make_src_tree, make_tree


class CodeRootsCheckTests(unittest.TestCase):
    """Issue #64: check diffs against the tree's declared code roots,
    and a check whose live set is empty reports that plainly instead
    of passing vacuously."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def test_declared_src_roots_pass_with_real_counts(self):
        make_src_tree(self.root)
        found = build_check(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["scripts"], len(SRC_SCRIPTS))
        self.assertEqual(found.fields["mapped"], len(SRC_SCRIPTS))
        self.assertEqual(found.fields["roots"], "src,tools/data")

    def test_unmapped_src_script_is_caught(self):
        make_src_tree(self.root)
        extra = self.root / "src" / "secret.gd"
        extra.write_text("extends Node\n", encoding="utf-8")
        found = build_check(self.root)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["unmapped"], 1)
        self.assertIn("UNMAPPED src/secret.gd", found.lines)

    def test_without_a_declaration_the_default_roots_stand(self):
        # Undeclared means the demo's live set, exactly as before
        # #64: only tools/data/defs.gd is live here. The declaration
        # is what moves the universe; its absence changes nothing.
        make_src_tree(self.root, routes_text=None)
        found = build_check(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["scripts"], 1)
        self.assertEqual(found.fields["roots"], "scripts,tools/data")

    def test_zero_live_scripts_is_info_not_a_vacuous_pass(self):
        make_tree(
            self.root,
            map_text="# Live code map\n\n| System | Live files |\n"
            "|--------|------------|\n| Data | `tools/data/defs.json` |\n",
            scripts=(),
        )
        payload = self.root / "tools" / "data" / "defs.json"
        payload.parent.mkdir(parents=True)
        payload.write_text("{}\n", encoding="utf-8")
        found = build_check(self.root)
        self.assertEqual(found.status, "INFO")
        self.assertEqual(found.fields["scripts"], 0)
        self.assertTrue(
            any("examined nothing" in line for line in found.lines), found.lines)

    def test_broken_declaration_fails_plainly(self):
        make_src_tree(self.root, routes_text="code_roots: src\n")
        found = build_check(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "code-roots-unreadable")
        self.assertTrue(any("code_roots" in line for line in found.lines))

    def test_live_code_takes_explicit_roots(self):
        make_src_tree(self.root)
        self.assertEqual(
            live_code(self.root, ["src"]), ["src/main.gd", "src/player.gd"])
        self.assertEqual(live_code(self.root), ["tools/data/defs.gd"])


class PythonTreeCheckTests(unittest.TestCase):
    """Issue #93: a Python codebase's modules are live code — check
    diffs them for UNMAPPED / DUPLICATE exactly as it diffs .gd."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def test_python_tree_passes_with_real_counts(self):
        make_python_tree(self.root)
        found = build_check(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["scripts"], len(PY_FILES))
        self.assertEqual(found.fields["mapped"], len(PY_FILES))
        self.assertEqual(found.fields["roots"], "src")

    def test_unmapped_python_module_is_named_as_a_note(self):
        make_python_tree(self.root)
        extra = self.root / "src" / "comfy" / "workflows.py"
        extra.write_text("def main():\n    pass\n", encoding="utf-8")
        found = build_check(self.root)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["unmapped"], 1)
        self.assertIn("UNMAPPED src/comfy/workflows.py", found.lines)

    def test_python_module_in_two_rows_is_a_duplicate(self):
        make_python_tree(
            self.root,
            map_text=PY_MAP.replace(
                "| Comfy | `src/comfy/client.py` |",
                "| Comfy | `src/comfy/client.py`, `src/catalog/bricks.py` |",
            ),
        )
        found = build_check(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["duplicate"], 1)
        self.assertTrue(
            any("DUPLICATE src/catalog/bricks.py" in line for line in found.lines),
            found.lines,
        )

    def test_missing_python_listing_is_named_as_a_note(self):
        make_python_tree(
            self.root,
            map_text=PY_MAP.replace(
                "`src/comfy/client.py`",
                "`src/comfy/client.py`, `src/comfy/gone.py`",
            ),
        )
        found = build_check(self.root)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["missing"], 1)
        self.assertIn("MISSING src/comfy/gone.py", found.lines)

    def test_mixed_tree_counts_gd_and_py_together(self):
        make_python_tree(self.root)
        gd = self.root / "src" / "main.gd"
        gd.write_text("extends Node\n", encoding="utf-8")
        found = build_check(self.root)
        # The .gd file is live code too, and no row covers it.
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["scripts"], len(PY_FILES) + 1)
        self.assertIn("UNMAPPED src/main.gd", found.lines)
