"""``gameright doc new`` tests: the one-command doc scaffold.

The transaction is the point: the doc file, the routes entry and
the index row land together or not at all, so every refusal case
asserts the whole tree is byte-for-byte unchanged afterwards —
a scaffold that writes two legs of three on a refused run is the
drift machine the command exists to replace.
"""
import sys
import tempfile
import unittest

from gameright.core.doclayout import relocate_text, tree_path
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))

from gameright.core.registry import load_registry
from gameright.doc.scaffold import build_new, declared_vocabularies

COMMAND_IDS = {c.id for c in load_registry().commands()}
FULL_TOOLSET = {"doc task", "doc roadmap", "prove load-graph"} <= COMMAND_IDS

DESIGN_INDEX = """# Design index

Status: index

The human index of `design/`: what the project is.

## Status key

Two axes, kept separate — a doc's *kind* (what it is) and its
*lifecycle* (where it stands). Neither is free text: both
vocabularies are closed, declared here and in
`protocol/README.md` and nowhere else.

Kinds (the `Status:` header in a design doc): `current plan`
(a design the project is building to), `index` (a front door
like this one), `record` (a measured or decided record of
what happened).

Lifecycle (the Status column in this index's tables):
`settled` (decided and in force), `in build` (decided, being
built), `open` (questions still the owner's to answer).

## Foundation documents

| Doc | What it is |
|---|---|
| design/overview.md | The project's purpose, scope, principles and open questions |
| design/routes.yaml | The routing graph: the machine-readable map of these docs |

## Topics

| When the work is about… | File |
|---|---|
| project purpose, scope, principles | documentation/design/overview.md |
"""

DESIGN_INDEX_STATUS_TABLE = """# Design index

Status: index

The human index of `design/`: what the project is.

## Status key

Kinds (the `Status:` header in a design doc): `current plan`
(a design the project is building to), `index` (a front door
like this one), `record` (a measured or decided record of
what happened).

Lifecycle (the Status column in this index's tables):
`settled` (decided and in force), `in build` (decided, being
built), `open` (questions still the owner's to answer).

## Areas

| Doc | Covers | Status |
|---|---|---|
| design/overview.md | The project's purpose | settled |
"""

PROTOCOL_INDEX = """# Agent protocol

The index of `protocol/`: how agents work in and around this
repo. The entry point is the root `AGENTS.md`.

## Status key

A protocol doc's Status line carries its *lifecycle*, one of
a closed set: `settled` (decided and in force), `in build`
(decided, being built), `open` (questions still the owner's
to answer). A doc's *kind* — procedure, checklist, standing
rule — is a separate axis, stated in its Covers line here.

| Doc | Covers | Status |
|---|---|---|
| protocol/agent-protocol.md | The core working law | open |
| protocol/work-cycle.md | The work cycle | open |

## What is authored, generated, tool-maintained, CI-derived

| File | Class | Kept by |
|---|---|---|
| protocol/README.md | authored | the project |
"""

ROUTES = """version: 1

boot:
  agents: AGENTS.md
  paths:
    default: protocol/work-cycle.md

indexes:
  topics: design/README.md
  protocol: protocol/README.md

doors:
  overview:
    file: design/overview.md
    read_when: "project purpose, scope, principles, non-goals"
    jobs: {}

gates:
  agent_protocol:
    file: protocol/agent-protocol.md
    when: starting_or_resuming_work

recipes: {}
"""

OVERVIEW = "# Overview\n\nStatus: current plan\nRead when: project purpose\n\nThe project.\n"
AGENT_PROTOCOL = "# Agent protocol\n\nStatus: open — decided by the owner, 2026-01-01\nRead when: starting work\n\nThe law.\n"
WORK_CYCLE = "# Work cycle\n\nStatus: open — decided by the owner, 2026-01-01\nRead when: doing the work\n\nThe cycle.\n"


class TreeCase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def write(self, rel: str, text: str) -> Path:
        path = tree_path(self.root, rel)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(relocate_text(self.root, text).encode("utf-8"))
        return path

    def read(self, rel: str) -> str:
        return tree_path(self.root, rel).read_text(encoding="utf-8")

    def snapshot(self) -> dict[str, bytes]:
        return {
            str(p.relative_to(self.root)): p.read_bytes()
            for p in sorted(self.root.rglob("*"))
            if p.is_file()
        }

    def adopt(self, design_index: str = DESIGN_INDEX) -> None:
        self.write("design/README.md", design_index)
        self.write("protocol/README.md", PROTOCOL_INDEX)
        self.write("design/routes.yaml", ROUTES)
        self.write("design/overview.md", OVERVIEW)
        self.write("protocol/agent-protocol.md", AGENT_PROTOCOL)
        self.write("protocol/work-cycle.md", WORK_CYCLE)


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
