from scaffoldkit import *  # noqa: F401,F403
import unittest
from gameright.doc.scaffold import build_new, declared_vocabularies
from scaffoldkit import COMMAND_IDS, DESIGN_INDEX, DESIGN_INDEX_STATUS_TABLE, PROTOCOL_INDEX, TreeCase


class VocabularyTests(unittest.TestCase):
    def test_starter_shaped_keys_parse(self):
        kinds, lifecycles = declared_vocabularies(DESIGN_INDEX)
        self.assertEqual(kinds, ["current plan", "index", "record"])
        self.assertEqual(lifecycles, ["settled", "in build", "open"])
        kinds, lifecycles = declared_vocabularies(PROTOCOL_INDEX)
        self.assertEqual(kinds, [])
        self.assertEqual(lifecycles, ["settled", "in build", "open"])

    def test_no_status_key_declares_nothing(self):
        self.assertEqual(declared_vocabularies("# Index\n\nNo key here.\n"), ([], []))


class DesignScaffoldTests(TreeCase):
    def setUp(self):
        super().setUp()
        self.adopt()

    def test_happy_path_all_three_legs(self):
        found = build_new(self.root, {"name": "quests", "read_when": "quest structure, rewards"})
        self.assertEqual(found.status, "PASS", found.lines)
        doc = self.read("design/quests.md")
        self.assertIn("# Quests\n", doc)
        self.assertIn("Status: current plan\n", doc)
        self.assertIn("Read when: quest structure, rewards\n", doc)
        routes = self.read("documentation/design/routes.yaml")
        self.assertIn(
            "  quests:\n    file: documentation/design/quests.md\n"
            '    read_when: "quest structure, rewards"\n    jobs: {}\n',
            routes,
        )
        # The door lands inside the doors block, before gates:.
        self.assertLess(routes.index("  quests:"), routes.index("gates:"))
        index = self.read("design/README.md")
        self.assertIn("| quest structure, rewards | documentation/design/quests.md |\n", index)
        # The pre-existing rows are untouched.
        self.assertIn("| project purpose, scope, principles | documentation/design/overview.md |\n", index)

    def test_load_graph_passes_over_the_result(self):
        if "prove load-graph" not in COMMAND_IDS:
            self.skipTest("prove toolset not installed")
        found = build_new(self.root, {"name": "quests", "read_when": "quest structure"})
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertTrue(
            any(ln.startswith("check prove load-graph: RESULT PASS") for ln in found.lines),
            found.lines,
        )
        from gameright.prove.prove import load_graph

        self.assertEqual(load_graph(self.root).status, "PASS")

    def test_new_dispatches_through_the_cli(self):
        # Issue #310: the command itself, not only build_new — the
        # doc package guard's id list was the only test naming
        # `doc new`. All three legs land through the real dispatch.
        import io

        from gameright.core import cli

        stream = io.StringIO()
        code = cli.main(
            ["doc", "new", "quests", "--root", str(self.root),
             "--read-when", "quest structure, rewards"],
            stream=stream, log_root=self.root / "_logs")
        out = stream.getvalue()
        self.assertEqual(code, 0, out)
        self.assertIn("RESULT PASS", out)
        self.assertIn("# Quests\n", self.read("documentation/design/quests.md"))
        self.assertIn("  quests:\n", self.read("documentation/design/routes.yaml"))
        self.assertIn(
            "| quest structure, rewards | documentation/design/quests.md |\n",
            self.read("documentation/design/README.md"),
        )

    def test_default_read_when_is_a_stated_placeholder(self):
        found = build_new(self.root, {"name": "quests"})
        self.assertEqual(found.status, "PASS", found.lines)
        doc = self.read("design/quests.md")
        self.assertIn("Read when: <the triggers for Quests", doc)
        routes = self.read("documentation/design/routes.yaml")
        self.assertIn('read_when: "<the triggers for Quests', routes)
        index = self.read("documentation/design/README.md")
        self.assertIn("documentation/design/quests.md |", index)

    def test_declared_kind_and_record_kind(self):
        found = build_new(self.root, {"name": "bench-notes", "kind": "record"})
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertIn("Status: record\n", self.read("documentation/design/bench-notes.md"))

    def test_status_table_index_takes_the_status_row(self):
        self.adopt(DESIGN_INDEX_STATUS_TABLE)
        found = build_new(self.root, {"name": "quests", "read_when": "quest structure"})
        self.assertEqual(found.status, "PASS", found.lines)
        index = self.read("design/README.md")
        self.assertIn("| documentation/design/quests.md | quest structure | open |\n", index)

    def test_dry_run_writes_nothing(self):
        before = self.snapshot()
        found = build_new(self.root, {"name": "quests", "dry_run": True})
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["changed"], 0)
        self.assertEqual(self.snapshot(), before)


class ProtocolScaffoldTests(TreeCase):
    def setUp(self):
        super().setUp()
        self.adopt()

    def test_happy_path_all_three_legs(self):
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
        doc = self.read("protocol/review-gates.md")
        self.assertIn("# Review gates\n", doc)
        self.assertIn("Status: open — decided by <the project owner>, <YYYY-MM-DD>\n", doc)
        self.assertIn("Read when: reviewing a change before it lands\n", doc)
        self.assertIn("## Decided\n", doc)
        routes = self.read("documentation/design/routes.yaml")
        self.assertIn(
            "  review_gates:\n    file: documentation/protocol/review-gates.md\n"
            "    when: reviewing_a_change_before_it_lands\n",
            routes,
        )
        self.assertLess(routes.index("  review_gates:"), routes.index("recipes:"))
        index = self.read("protocol/README.md")
        self.assertIn("| documentation/protocol/review-gates.md | <Review gates: the checklist", index)
        self.assertIn("| open |\n", index)
        # The classification table did not take the row.
        self.assertNotIn("review-gates", index.split("CI-derived")[1])

    def test_declared_lifecycle_is_used(self):
        found = build_new(
            self.root,
            {"name": "freeze", "folder": "protocol", "lifecycle": "settled", "covers": "The freeze law"},
        )
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertIn("Status: settled —", self.read("documentation/protocol/freeze.md"))
        self.assertIn("| documentation/protocol/freeze.md | The freeze law | settled |\n", self.read("documentation/protocol/README.md"))

    def test_gate_when_defaults_to_the_doc_name(self):
        found = build_new(self.root, {"name": "freeze", "folder": "protocol"})
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertIn("    when: freeze\n", self.read("documentation/design/routes.yaml"))
