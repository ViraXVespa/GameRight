from scaffoldkit import *  # noqa: F401,F403
import unittest
from gameright.core.doclayout import relocate_text, tree_path
from gameright.doc.scaffold import build_new, declared_vocabularies
from scaffoldkit import FULL_TOOLSET, TreeCase


class RefusalTests(TreeCase):
    def setUp(self):
        super().setUp()
        self.adopt()

    def assert_refused_cleanly(self, opts, *needles):
        before = self.snapshot()
        found = build_new(self.root, opts)
        self.assertEqual(found.status, "FAIL", found.lines)
        for needle in needles:
            self.assertTrue(
                any(needle in ln for ln in found.lines),
                f"{needle!r} not in {found.lines}",
            )
        self.assertEqual(self.snapshot(), before)
        return found

    def test_name_taken_as_file(self):
        self.write("design/quests.md", "# Quests\n")
        self.assert_refused_cleanly({"name": "quests"}, "already exists")

    def test_name_taken_as_route(self):
        self.assert_refused_cleanly({"name": "overview"}, "already")

    def test_name_taken_as_index_row(self):
        self.write("design/quests.md", "# Quests\n")
        tree_path(self.root, "design/quests.md").unlink()
        index = self.read("design/README.md").replace(
            "| project purpose, scope, principles | documentation/design/overview.md |",
            "| project purpose, scope, principles | documentation/design/overview.md |\n"
            "| quest things | documentation/design/quests.md |",
        )
        self.write("design/README.md", index)
        self.assert_refused_cleanly({"name": "quests"}, "already carries a row")

    def test_unknown_kind(self):
        self.assert_refused_cleanly(
            {"name": "quests", "kind": "blueprint"}, "blueprint", "current plan"
        )

    def test_unknown_lifecycle_protocol(self):
        self.assert_refused_cleanly(
            {"name": "freeze", "folder": "protocol", "lifecycle": "done"},
            "done",
            "settled",
        )

    def test_unknown_lifecycle_design(self):
        self.assert_refused_cleanly(
            {"name": "quests", "lifecycle": "done"}, "done", "settled"
        )

    def test_bad_name_shapes(self):
        self.assert_refused_cleanly({"name": "Quests!"}, "kebab")
        self.assert_refused_cleanly({"name": "readme"}, "index itself")
        self.assert_refused_cleanly({"name": ""}, "kebab")

    def test_unsafe_read_when(self):
        self.assert_refused_cleanly(
            {"name": "quests", "read_when": 'say "hi" | now'}, "cannot carry"
        )

    def test_repeated_refusal_is_idempotent(self):
        first = build_new(self.root, {"name": "quests", "kind": "blueprint"})
        second = build_new(self.root, {"name": "quests", "kind": "blueprint"})
        self.assertEqual(first.status, "FAIL")
        self.assertEqual(second.status, "FAIL")
        self.assertEqual(first.lines, second.lines)


class UnadoptedTests(TreeCase):
    def test_empty_tree_refuses_naming_the_starter(self):
        found = build_new(self.root, {"name": "quests"})
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("setup starter" in ln for ln in found.lines), found.lines)
        self.assertEqual(self.snapshot(), {})

    def test_missing_protocol_index_refuses(self):
        self.adopt()
        tree_path(self.root, "protocol/README.md").unlink()
        before = self.snapshot()
        found = build_new(self.root, {"name": "freeze", "folder": "protocol"})
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("protocol/README.md" in ln for ln in found.lines), found.lines)
        self.assertEqual(self.snapshot(), before)

    def test_missing_routes_refuses(self):
        self.adopt()
        tree_path(self.root, "design/routes.yaml").unlink()
        before = self.snapshot()
        found = build_new(self.root, {"name": "quests"})
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(self.snapshot(), before)

    def test_unreadable_routes_refuses(self):
        self.adopt()
        self.write("design/routes.yaml", "doors\n  broken line\n")
        before = self.snapshot()
        found = build_new(self.root, {"name": "quests"})
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("routes" in ln for ln in found.lines), found.lines)
        self.assertEqual(self.snapshot(), before)

    def test_no_doors_section_refuses(self):
        self.adopt()
        self.write(
            "design/routes.yaml",
            "version: 1\n\nindexes:\n  topics: design/README.md\n  protocol: protocol/README.md\n",
        )
        before = self.snapshot()
        found = build_new(self.root, {"name": "quests"})
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("no doors: section" in ln for ln in found.lines), found.lines)
        self.assertEqual(self.snapshot(), before)

    def test_no_vocabulary_declared_refuses(self):
        self.adopt("# Design index\n\n## Topics\n\n| When | File |\n|---|---|\n| x | design/overview.md |\n")
        before = self.snapshot()
        found = build_new(self.root, {"name": "quests"})
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("no kind vocabulary" in ln for ln in found.lines), found.lines)
        self.assertEqual(self.snapshot(), before)


@unittest.skipUnless(FULL_TOOLSET, "the full toolset is not installed")
class StarterTreeTests(TreeCase):
    """The graded path: scaffold into a tree `setup starter` laid
    down, and the tree's own checks — plus the index-agreement
    invariant issue #179 states — hold over the result."""

    def setUp(self):
        super().setUp()
        from gameright.core.starter import build_starter

        found = build_starter(self.root)
        self.assertEqual(found.status, "PASS", found.lines)

    def assert_index_agreement(self):
        # Every doc carries an index row — except the indexes
        # themselves, which are the row-keepers (routes names
        # them in its indexes: section instead).
        design_index = self.read("design/README.md")
        for path in sorted(tree_path(self.root, "design").rglob("*.md")):
            rel = path.relative_to(self.root).as_posix()
            if rel == "documentation/design/README.md" or rel.startswith(
                ("documentation/design/tasks/", "documentation/design/refs/", "documentation/design/changelog/")
            ):
                continue
            self.assertIn(rel, design_index, f"{rel} carries no design index row")
        protocol_index = self.read("documentation/protocol/README.md")
        for path in sorted(tree_path(self.root, "protocol").rglob("*.md")):
            rel = path.relative_to(self.root).as_posix()
            if rel == "documentation/protocol/README.md":
                continue
            self.assertIn(rel, protocol_index, f"{rel} carries no protocol index row")

    def test_scaffold_into_a_starter_tree(self):
        self.assert_index_agreement()
        found = build_new(
            self.root, {"name": "quests", "read_when": "quest structure, rewards"}
        )
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertIn("Status: current plan\n", self.read("documentation/design/quests.md"))
        found = build_new(
            self.root,
            {
                "name": "review-gates",
                "folder": "protocol",
                "kind": "checklist",
                "read_when": "reviewing a change before it lands",
            },
        )
        self.assertEqual(found.status, "PASS", found.lines)
        self.assert_index_agreement()
        from gameright.prove.prove import load_graph

        verdict = load_graph(self.root)
        self.assertEqual(verdict.status, "PASS", verdict.lines)


if __name__ == "__main__":
    unittest.main()
