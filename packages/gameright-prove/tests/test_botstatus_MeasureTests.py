import tempfile
import unittest
from pathlib import Path
from gameright.core.found import Found
from gameright.prove import botstatus
from test_botstatus_JobTableTests import CONSTITUTION, block_module, stub_module, write


class MeasureTests(unittest.TestCase):
    def test_extract_unmeasured_without_the_godot_toolset(self):
        block_module(self, "gameright.godot.prove")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root, "protocol/maintenance.md", CONSTITUTION)
            tree = botstatus._Tree(root)
            measure = botstatus._measure_extract(tree)
            self.assertEqual(measure.state, "unmeasured")
            self.assertIn("gameright-godot", measure.headline)

    def test_extract_names_unconfessed_groups(self):
        def dupes_check(root, **kwargs):
            return Found(
                lines=[
                    "dupes header",
                    "NEW clone  score=12   lines=6   copies=2  key=abc  a.py:1-6 | b.py:1-6",
                    "STALE key=def clone a.py:1-6",
                ],
                status="FAIL",
                fields={"findings": 3, "new": 1, "stale": 1, "nowhy": 0, "kept": 1},
            )

        stub_module(self, "gameright.godot.prove", dupes_check=dupes_check)
        with tempfile.TemporaryDirectory() as tmp:
            tree = botstatus._Tree(Path(tmp))
            measure = botstatus._measure_extract(tree)
            self.assertEqual(measure.state, "items")
            self.assertEqual(len(measure.items), 2)
            self.assertIn("no allowlist entry confesses", measure.headline)

    def test_relocate_unmeasured_without_a_code_map(self):
        def build_check(root):
            return Found(
                lines=["No code map at design/code-map.md"],
                status="FAIL",
                fields={"error": "missing-code-map"},
            )

        stub_module(self, "gameright.doc.codemap", build_check=build_check)
        with tempfile.TemporaryDirectory() as tmp:
            tree = botstatus._Tree(Path(tmp))
            measure = botstatus._measure_relocate(tree)
            self.assertEqual(measure.state, "unmeasured")
            self.assertIn("design/code-map.md", measure.headline)

    def test_docs_sweep_uses_the_trees_declared_limit(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root, "design/prove_rules.yaml",
                  "checks:\n  docs-size:\n    limit: 100\n")
            write(root, "docs/big.md", "word " * 100)  # 500 bytes
            tree = botstatus._Tree(root)
            measure = botstatus._measure_docs_sweep(tree)
            self.assertEqual(measure.state, "items")
            self.assertEqual(measure.counts["limit"], 100)
            self.assertTrue(any("docs/big.md" in item for item in measure.items))

    def test_docs_sweep_uses_the_trees_declared_tiers(self):
        # Issue #279: where the ruleset declares tiers, the
        # docs-sweep measure judges under them — the item names
        # the tier its doc was judged under, and a doc within
        # its tier's budget is quiet even over the flat limit.
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root, "design/prove_rules.yaml",
                  "checks:\n"
                  "  docs-size:\n"
                  "    limit: 100\n"
                  "    tiers:\n"
                  "      guide:\n"
                  "        limit: 300\n"
                  '        when: ["docs/*.md"]\n')
            write(root, "docs/big.md", "word " * 100)  # 500 bytes
            write(root, "docs/manual.md", "word " * 40)  # 200 bytes
            tree = botstatus._Tree(root)
            measure = botstatus._measure_docs_sweep(tree)
            self.assertEqual(measure.state, "items")
            self.assertEqual(measure.counts["tiers"], 1)
            self.assertIn("tier budgets", measure.headline)
            self.assertTrue(
                any("docs/big.md" in item and "tier guide" in item
                    for item in measure.items),
                measure.items,
            )
            # manual.md (200 bytes) is over the flat limit of
            # 100 but within its guide budget of 300: no item.
            self.assertFalse(
                any("docs/manual.md" in item for item in measure.items),
                measure.items,
            )

    def test_warnscan_godot_tree_without_baseline_has_an_item(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root, "project.godot", "; a Godot project\n")
            tree = botstatus._Tree(root)
            measure = botstatus._measure_warnscan(tree)
            self.assertEqual(measure.state, "items")
            self.assertIn("--save-baseline design/warnscan-baseline.json",
                          measure.items[0])

    def test_warnscan_non_godot_tree_is_unmeasured(self):
        with tempfile.TemporaryDirectory() as tmp:
            tree = botstatus._Tree(Path(tmp))
            measure = botstatus._measure_warnscan(tree)
            self.assertEqual(measure.state, "unmeasured")
            self.assertIn("project.godot", measure.headline)
