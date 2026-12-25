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
from codemapkit import EMPTY_MAP, MAP, TreeCase, make_sweep_py_tree


class SweepTests(TreeCase):
    def test_one_system_lists_paths_and_cluster(self):
        found = build_sweep(self.root, "Beta")
        self.assertEqual(found.fields["systems"], 1)
        body = "\n".join(found.lines)
        self.assertIn("path: scripts/beta/beta_run.gd exists: yes", body)
        self.assertIn("cluster: scripts/beta/beta_run.gd", body)

    def test_folder_tick_for_an_existing_folder_reports_exists(self):
        # Issue #299: a folder tick is tested as a folder. The demo
        # checked every tick with is_file(), so `scripts/beta/`
        # reported exists: NO and failed the sweep; the fix is the
        # deliberate change the port's record always named, and
        # Beta's whole tree exists, so its sweep now passes.
        found = build_sweep(self.root, "Beta")
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["missing"], 0)
        self.assertIn("  path: scripts/beta/ exists: yes", found.lines)

    def test_folder_tick_for_a_missing_folder_still_fails(self):
        # Folder ticks stay failable: one naming a directory that
        # is not there reports NO and counts as missing.
        (self.root / "design" / "code-map.md").write_text(
            MAP + "| Delta | `scripts/delta/` |\n", encoding="utf-8")
        found = build_sweep(self.root, "Delta")
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["missing"], 1)
        self.assertIn("  path: scripts/delta/ exists: NO", found.lines)

    def test_system_without_ticks_passes(self):
        found = build_sweep(self.root, "Gamma")
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["missing"], 0)

    def test_design_doc_line_when_present(self):
        (self.root / "design" / "alpha.md").write_text("# Alpha\n", encoding="utf-8")
        found = build_sweep(self.root, "Alpha")
        self.assertIn("  design: design/alpha.md", found.lines)

    def test_missing_listed_path_fails(self):
        (self.root / "scripts" / "alpha_util.gd").unlink()
        found = build_sweep(self.root, "Alpha")
        self.assertEqual(found.status, "FAIL")
        # 1 = the deleted file alone; Alpha's folder tick names
        # scripts/alpha/, which exists, so since #299 it passes.
        self.assertEqual(found.fields["missing"], 1)
        self.assertIn("  path: scripts/alpha_util.gd exists: NO", found.lines)

    def test_all_systems_and_unknown_system(self):
        found = build_sweep(self.root)
        self.assertEqual(found.fields["systems"], 3)
        bad = build_sweep(self.root, "Zeta")
        self.assertEqual(bad.status, "FAIL")
        self.assertEqual(bad.fields["error"], "unknown-system")

    def test_unknown_system_on_empty_map_names_the_empty_map(self):
        # Issue #585: the sweep refusal shared patch's bare
        # `systems: ` shape on an empty map; same fix as patch's.
        (self.root / "design" / "code-map.md").write_text(
            EMPTY_MAP, encoding="utf-8")
        found = build_sweep(self.root, "Player")
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "unknown-system")
        body = "\n".join(found.lines)
        self.assertIn("the code map has no rows", body)
        self.assertIn("Author the first row by hand", body)
        self.assertFalse(any(
            line.strip() == "systems:" for line in found.lines))

    def test_gdscript_sweep_output_is_byte_identical(self):
        # Issue #106 extracted the GDScript cluster block into a
        # registered shape function; the extraction is a move, not a
        # behaviour change, so Beta's whole sweep output is pinned.
        # One line has since moved: the folder tick reads exists:
        # yes since #299 (the demo reports NO there — deliberate,
        # named in codemap's module docstring).
        found = build_sweep(self.root, "Beta")
        self.assertEqual(
            found.lines,
            [
                "# code-map sweep: Beta",
                f"root: {self.root}",
                "system: Beta",
                "  path: scripts/beta.gd exists: yes",
                "  path: scripts/beta/ exists: yes",
                "  path: scripts/beta/beta_run.gd exists: yes",
                "  cluster: scripts/beta/beta_run.gd",
                "",
            ],
        )


class SweepPythonClusterTests(unittest.TestCase):
    """Issue #106: the Python cluster shape — the package is the
    cluster unit — beside the GDScript shape in one registry."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = make_sweep_py_tree(Path(self._tmp.name))

    def tearDown(self):
        self._tmp.cleanup()

    @staticmethod
    def clusters(found) -> list[str]:
        return [line.strip() for line in found.lines if line.startswith("  cluster:")]

    def test_package_anchor_clusters_modules_and_subpackage_anchors(self):
        found = build_sweep(self.root, "Pkg")
        self.assertEqual(found.status, "PASS")
        self.assertEqual(
            self.clusters(found),
            [
                "cluster: src/pkg/core.py",
                "cluster: src/pkg/util.py",
                "cluster: src/pkg/sub/__init__.py",
            ],
        )

    def test_package_anchor_cluster_stays_direct(self):
        # Only direct members: a subpackage's own modules and a
        # directory without __init__.py are not cluster members.
        found = build_sweep(self.root, "Pkg")
        body = "\n".join(found.lines)
        self.assertNotIn("src/pkg/sub/inner.py", body)
        self.assertNotIn("src/pkg/notpkg/module.py", body)

    def test_anchor_is_not_its_own_cluster_member(self):
        found = build_sweep(self.root, "Pkg")
        self.assertNotIn("cluster: src/pkg/__init__.py", self.clusters(found))

    def test_same_stem_package_module_clusters_the_package(self):
        found = build_sweep(self.root, "Facade")
        self.assertEqual(found.status, "PASS")
        self.assertEqual(
            self.clusters(found),
            [
                "cluster: src/facade/__init__.py",
                "cluster: src/facade/other.py",
                "cluster: src/facade/thing.py",
            ],
        )

    def test_plain_module_has_no_cluster(self):
        found = build_sweep(self.root, "Plain")
        self.assertEqual(found.status, "PASS")
        self.assertEqual(self.clusters(found), [])

    def test_mixed_tree_sweeps_both_cluster_kinds_in_one_run(self):
        found = build_sweep(self.root, "Mixed")
        self.assertEqual(found.status, "PASS")
        self.assertEqual(
            self.clusters(found),
            [
                "cluster: scripts/hub/hub_helper.gd",
                "cluster: src/toolkit/engine.py",
            ],
        )

    def test_registry_keys_shapes_by_suffix(self):
        self.assertIn(".gd", CLUSTER_SHAPES)
        self.assertIn(".py", CLUSTER_SHAPES)
        # A suffix with no registered shape gets no cluster lines;
        # nothing else about the sweep changes.
        self.assertNotIn(".tscn", CLUSTER_SHAPES)
