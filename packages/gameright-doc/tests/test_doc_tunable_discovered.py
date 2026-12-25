import tempfile
from pathlib import Path
from gameright.doc.tunables import build_tunable
from dockit import DOC, TASKS_README, TUNABLES, TreeCase, TunableCase
from test_doc_tunable import _one_row_doc


class DiscoveredTunableTests(TunableCase):
    """Issue #202: the tunables file set is the tree's own, discovered
    by filename — design/tunables.md is 'main', every
    design/tunables-<system>.md declares <system>. A fifth file is
    read like any other; the demo's four keep their exact behaviour
    and merged-read order."""

    def test_fifth_file_is_discovered_and_read(self):
        self.write("design/tunables-ai.md", _one_row_doc("AI", "ai_aggression", "0.7"))
        listed = self.tunable("list")
        self.assertEqual(listed.fields["total"], 5)
        self.assertIn("ai_aggression", "\n".join(listed.lines))
        found = self.tunable("get", key="ai_aggression")
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["matches"], 1)

    def test_system_names_the_trees_own_file(self):
        self.write("design/tunables-ai.md", _one_row_doc("AI", "ai_aggression", "0.7"))
        scoped = self.tunable("list", system="ai")
        self.assertEqual(scoped.fields["total"], 1)
        self.assertIn("design/tunables-ai.md", scoped.lines[1])
        main = self.tunable("list", system="main")
        self.assertEqual(main.fields["total"], 3)

    def test_set_scoped_to_a_discovered_system_writes_only_its_file(self):
        self.write("design/tunables-ai.md", _one_row_doc("AI", "ai_aggression", "0.7"))
        before = self.read("design/tunables.md")
        found = self.tunable("set", key="ai_aggression", set="0.9", system="ai")
        self.assertEqual(found.fields["changed"], 1)
        self.assertIn("0.9", self.read("design/tunables-ai.md").decode())
        self.assertEqual(self.read("design/tunables.md"), before)

    def test_merged_order_demo_systems_then_alphabetical(self):
        # The demo's systems keep their shipped order (combat, world,
        # economy — NOT alphabetical); further declared systems sort
        # after them, suffix-alphabetical.
        self.write("design/tunables-world.md", _one_row_doc("World", "world_gravity", "9.8"))
        self.write("design/tunables-economy.md", _one_row_doc("Economy", "shop_tax", "0.1"))
        self.write("design/tunables-zoo.md", _one_row_doc("Zoo", "zoo_capacity", "40"))
        self.write("design/tunables-ai.md", _one_row_doc("AI", "ai_aggression", "0.7"))
        listed = self.tunable("list")
        files = [
            line.split(":")[0]
            for line in listed.lines
            if line.startswith("design/")
        ]
        self.assertEqual(
            files,
            ["design/tunables.md"] * 3
            + [
                "design/tunables-combat.md",
                "design/tunables-world.md",
                "design/tunables-economy.md",
                "design/tunables-ai.md",
                "design/tunables-zoo.md",
            ],
        )

    def test_unknown_system_refuses_naming_the_declared_ones(self):
        for action, opts in (
            ("list", {}),
            ("get", {"key": "x"}),
            ("set", {"key": "x", "set": "1"}),
        ):
            found = self.tunable(action, system="nope", **opts)
            self.assertEqual(found.status, "FAIL", action)
            text = "\n".join(found.lines)
            self.assertIn("'nope'", text)
            self.assertIn("main (design/tunables.md)", text)
            self.assertIn("combat (design/tunables-combat.md)", text)

    def test_unknown_system_on_a_treeless_tree_refuses_not_degrades(self):
        # Naming a system is a claim about the tree; a tree with no
        # tunables files at all gets the refusal, not the absent
        # layer's INFO — never a silent empty read (#64).
        bare = Path(tempfile.mkdtemp())
        found = build_tunable(bare, "list", {"system": "combat"})
        self.assertEqual(found.status, "FAIL")
        self.assertIn("declares no tunables systems", found.lines[0])

    def test_a_tree_with_only_a_fifth_file_has_a_layer(self):
        bare = Path(tempfile.mkdtemp())
        (bare / "design").mkdir()
        (bare / "design" / "tunables-ai.md").write_text(
            _one_row_doc("AI", "ai_aggression", "0.7"), encoding="utf-8"
        )
        listed = build_tunable(bare, "list", {})
        self.assertEqual(listed.status, "PASS")
        self.assertEqual(listed.fields["total"], 1)


class NonUtf8TunableTests(TunableCase):
    """Round-19 audit F1: a tunables file that exists but is not
    readable UTF-8 was silently read as an empty table — list
    PASSed rows=0 over a valid table and diff reported "no drift"
    over data it never read. Present-but-unreadable now FAILs
    naming the file (the code-map posture); absent keeps the
    guide's INFO, and an empty file honestly reads as zero rows."""

    def corrupt_main(self) -> bytes:
        data = self.read("design/tunables.md") + b"caf\xe9\n"
        (self.root / "design/tunables.md").write_bytes(data)
        return data

    def test_list_non_utf8_main_fails_naming_the_file(self):
        self.corrupt_main()
        found = self.tunable("list")
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "unreadable-tunables")
        self.assertIn("design/tunables.md", found.lines[0])
        self.assertIn("not readable UTF-8 text", found.lines[0])

    def test_diff_non_utf8_main_fails_instead_of_no_drift(self):
        self.corrupt_main()
        found = self.tunable("diff")
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "unreadable-tunables")

    def test_get_non_utf8_main_fails(self):
        self.corrupt_main()
        found = self.tunable("get", key="CAM_PITCH")
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "unreadable-tunables")

    def test_set_non_utf8_main_refuses_and_writes_nothing(self):
        before = self.corrupt_main()
        found = self.tunable("set", key="CAM_PITCH", set="0")
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["changed"], 0)
        self.assertEqual(self.read("design/tunables.md"), before)

    def test_corrupt_secondary_file_fails_list(self):
        (self.root / "design/tunables-combat.md").write_bytes(b"\xff\xfe")
        scoped = self.tunable("list", system="combat")
        self.assertEqual(scoped.status, "FAIL")
        self.assertIn("design/tunables-combat.md", scoped.lines[0])
        whole = self.tunable("list")
        self.assertEqual(whole.status, "FAIL")
        self.assertEqual(whole.fields["error"], "unreadable-tunables")

    def test_folder_at_tunables_path_fails_not_absent(self):
        (self.root / "design/tunables-combat.md").unlink()
        (self.root / "design/tunables-combat.md").mkdir()
        found = self.tunable("list", system="combat")
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "unreadable-tunables")

    def test_empty_file_is_honestly_zero_rows(self):
        (self.root / "design/tunables.md").write_bytes(b"")
        found = self.tunable("list", system="main")
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["rows"], 0)

    def test_readable_files_still_read(self):
        # Happy-path control: the refusal never fires on real rows.
        found = self.tunable("list")
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["total"], 4)
        self.assertEqual(self.tunable("diff").status, "PASS")
