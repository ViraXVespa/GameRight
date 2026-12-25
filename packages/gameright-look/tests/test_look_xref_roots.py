from lookkit import *  # noqa: F401,F403
import io
import tempfile
import unittest
from pathlib import Path
from gameright.core import cli
from gameright.look.look import (
    changed_list,
    decl_span,
    func_lookup,
    route_card,
    stat_paths,
    xref_search,
)
from lookkit import make_package_tree


class XrefCodeRootsTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = make_package_tree(Path(self._tmp.name) / "tree")

    def _declare(self, text: str):
        (self.root / "design" / "routes.yaml").write_text(text, encoding="utf-8")

    def test_declared_roots_are_searched_by_default(self):
        found = xref_search(self.root, "resolve_types")
        self.assertEqual(found.status, "PASS")
        self.assertIn("src/pkg/core.py:1", "\n".join(found.lines))

    def test_declaring_tree_keeps_the_design_record_searchable(self):
        # design/ is not a code home and the declaration does not
        # govern it: the prose mention there stays findable.
        found = xref_search(self.root, "resolve_types")
        self.assertIn("design/overview.md:3", "\n".join(found.lines))

    def test_declared_roots_replace_the_presumed_code_folders(self):
        found = xref_search(self.root, "leftover_marker")
        self.assertEqual(found.status, "INFO")
        self.assertEqual(found.fields["hits"], 0)
        searched = [line for line in found.lines if line.startswith("Searched:")][0]
        self.assertIn("src", searched)
        self.assertNotIn("scripts", searched)

    def test_explicit_path_beats_the_declaration(self):
        found = xref_search(self.root, "leftover_marker", search_path="scripts")
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["hits"], 1)

    def test_missing_declared_roots_degrade_to_the_rest(self):
        self._declare("code_roots: [gone, src]\n")
        found = xref_search(self.root, "resolve_types")
        self.assertEqual(found.status, "PASS")
        self.assertIn("src/pkg/core.py:1", "\n".join(found.lines))

    def test_all_declared_roots_missing_searches_what_remains(self):
        self._declare("code_roots: [gone]\n")
        found = xref_search(self.root, "resolve_types")
        joined = "\n".join(found.lines)
        self.assertEqual(found.status, "PASS")
        self.assertIn("design/overview.md:3", joined)
        self.assertNotIn("src/pkg/core.py", joined)

    def test_broken_declaration_reports_instead_of_searching(self):
        self._declare("code_roots: src\n")
        found = xref_search(self.root, "resolve_types")
        self.assertEqual(found.status, "INFO")
        self.assertEqual(found.fields["hits"], 0)
        self.assertIn("could not be read", "\n".join(found.lines))
        # An explicit --path never consults the declaration at all.
        explicit = xref_search(self.root, "resolve_types", search_path="src")
        self.assertEqual(explicit.status, "PASS")

    def test_declaring_tree_dispatches_through_the_cli(self):
        stream = io.StringIO()
        code = cli.main(
            ["look", "xref", "resolve_types", "--root", str(self.root)],
            stream=stream,
            log_root=Path(self._tmp.name) / "_logs",
        )
        out = stream.getvalue()
        self.assertEqual(code, 0)
        self.assertTrue(out.splitlines()[-1].startswith("RESULT PASS"))
        self.assertIn("src/pkg/core.py:1", out)
