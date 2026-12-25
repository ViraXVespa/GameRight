from shipkit import *  # noqa: F401,F403
from pathlib import Path
import fixtures  # noqa: E402
from gameright.godot.ship import (
    _version_label,
    build_mips,
    build_ship_check,
    parse_preset_details,
    parse_presets,
    publish_notes,
    run_export,
    run_export_content,
    run_export_itch,
    stamp_export,
)
from shipkit import TreeCase


CONTENT_ROUTES = "ship:\n  target: pages\n  source: site\n"


CONTENT_FILES = {
    "index.html": "<html><body>the showroom</body></html>\n",
    "style.css": "body { margin: 0; }\n",
    "departments/doc.html": "<html><body>doc</body></html>\n",
}


def make_content_tree(
    root: Path,
    *,
    routes: str | None = CONTENT_ROUTES,
    files: dict | None = None,
) -> Path:
    """A content tree: a routes.yaml declaring the site folder, and
    the folder itself. No project.godot anywhere — that is the
    point of the shape."""
    if routes is not None:
        design = root / "design"
        design.mkdir(parents=True, exist_ok=True)
        (design / "routes.yaml").write_text(routes, encoding="utf-8")
    site = root / "site"
    site.mkdir(parents=True, exist_ok=True)
    for rel, text in (CONTENT_FILES if files is None else files).items():
        path = site / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return site


class ContentExportTests(TreeCase):
    def test_assembles_and_stamps(self):
        make_content_tree(self.root)
        out = self.root / "_out" / "web"
        found = run_export_content(self.root, out, source="site")
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["files"], 3)
        for rel in CONTENT_FILES:
            self.assertEqual(
                (out / rel).read_text(encoding="utf-8"), CONTENT_FILES[rel]
            )
        build_id = (out / "build_id.txt").read_text(encoding="utf-8").strip()
        self.assertEqual(build_id, found.fields["build_id"])
        self.assertEqual(len(build_id), 16)
        self.assertTrue((out / ".nojekyll").is_file())
        # The source is an input, never a stamp target.
        self.assertFalse((self.root / "site" / "build_id.txt").exists())
        self.assertFalse((self.root / "site" / ".nojekyll").exists())

    def test_build_id_follows_the_content(self):
        make_content_tree(self.root)
        first = run_export_content(self.root, self.root / "a", source="site")
        second = run_export_content(self.root, self.root / "b", source="site")
        self.assertEqual(first.fields["build_id"], second.fields["build_id"])
        (self.root / "site" / "style.css").write_text(
            "body { margin: 1em; }\n", encoding="utf-8"
        )
        third = run_export_content(self.root, self.root / "c", source="site")
        self.assertNotEqual(first.fields["build_id"], third.fields["build_id"])

    def test_missing_source_fails_and_writes_nothing(self):
        make_content_tree(self.root)
        out = self.root / "_out" / "web"
        found = run_export_content(self.root, out, source="guide")
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["failed_step"], "content-source")
        self.assertIn("guide", "\n".join(found.lines))
        self.assertFalse(out.exists())

    def test_empty_source_fails(self):
        make_content_tree(self.root, files={})
        found = run_export_content(
            self.root, self.root / "_out" / "web", source="site"
        )
        self.assertEqual(found.status, "FAIL")
        self.assertIn("no files", "\n".join(found.lines))

    def test_no_index_page_fails(self):
        make_content_tree(self.root, files={"style.css": "body {}\n"})
        found = run_export_content(
            self.root, self.root / "_out" / "web", source="site"
        )
        self.assertEqual(found.status, "FAIL")
        self.assertIn("index.html", "\n".join(found.lines))

    def test_publish_folder_overlapping_the_source_fails(self):
        site = make_content_tree(self.root)
        found = run_export_content(self.root, site, source="site")
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["failed_step"], "content-out")
        self.assertFalse((site / "build_id.txt").exists())


class ContentCheckTests(TreeCase):
    def test_declared_site_is_ready_without_any_godot_input(self):
        make_content_tree(self.root)
        found = build_ship_check(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["target"], "pages")
        self.assertEqual(found.fields["source"], "site")
        self.assertIn("content site", "\n".join(found.lines))

    def test_missing_source_fails_and_says_so(self):
        design = self.root / "design"
        design.mkdir(parents=True)
        (design / "routes.yaml").write_text(CONTENT_ROUTES, encoding="utf-8")
        found = build_ship_check(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["problems"], 1)
        self.assertIn("site", "\n".join(found.lines))

    def test_broken_declaration_fails_and_says_so(self):
        make_content_tree(
            self.root,
            routes="ship:\n  target: pages\n  preset: Web\n  source: site\n",
        )
        found = build_ship_check(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertIn("preset", "\n".join(found.lines))

    def test_site_folder_without_a_declaration_is_still_info(self):
        # The no-silent-defaults rule: a site-shaped folder in an
        # undeclared tree changes nothing — the tree is not a Godot
        # project and has no content declaration, so both commands
        # keep their pre-#154 verdicts.
        make_content_tree(self.root, routes=None)
        found = build_ship_check(self.root)
        self.assertEqual(found.status, "INFO")
        self.assertEqual(found.fields["found"], 0)
        exported = run_export(self.root, self.root / "_out" / "web")
        self.assertEqual(exported.status, "INFO")
        self.assertEqual(exported.fields["found"], 0)


class ContentCliTests(TreeCase):
    def test_export_dispatches_to_the_content_assembly(self):
        make_content_tree(self.root)
        code, text = fixtures.run_cli(["ship", "export", "--root", str(self.root)], Path(self._tmp.name) / "wdb-logs")
        self.assertEqual(code, 0, text)
        self.assertIn("content site", text)
        out = self.root / "_out" / "web"
        self.assertTrue((out / "index.html").is_file())
        self.assertTrue((out / "build_id.txt").is_file())

    def test_check_command_passes_a_content_tree(self):
        make_content_tree(self.root)
        code, text = fixtures.run_cli(["ship", "check", "--root", str(self.root)], Path(self._tmp.name) / "wdb-logs")
        self.assertEqual(code, 0, text)
        self.assertIn("content site", text)

    def test_debug_on_a_content_tree_is_info_and_exports_nothing(self):
        make_content_tree(self.root)
        code, text = fixtures.run_cli(
            ["ship", "export", "--root", str(self.root), "--debug",
             "--out", str(self.root / "scratch")],
            Path(self._tmp.name) / "wdb-logs")
        self.assertEqual(code, 0, text)
        self.assertIn("content site", text)
        self.assertFalse((self.root / "scratch").exists())
        self.assertFalse((self.root / "_out").exists())
