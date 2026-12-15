from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from godot_qa import depgraph
from godot_qa.model import DataFileError

import fixtures


def policy_line(text: str, needle: str) -> int:
    """The 1-based line of the policy text carrying `needle`."""
    for number, line in enumerate(text.splitlines(), 1):
        if needle in line:
            return number
    raise AssertionError(f"{needle!r} not in policy text")


CONFORMING = """groups:
  combat: ["scripts/combat/**"]
  debug: ["scripts/debug/**"]
  numbers: ["scripts/data/**"]
  player: ["scripts/world/**"]
forbidden:
  player:
    - debug
"""

ALLOWED = fixtures.DEPS_POLICY + """allow:
  scripts/combat/hit.gd:
    scripts/debug/dbg.gd: Combat reads the debug note through this one declared seam.
"""

REASONLESS = fixtures.DEPS_POLICY + """allow:
  scripts/combat/hit.gd:
    scripts/debug/dbg.gd:
"""


class DepgraphPolicy(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def write_policy(self, text: str) -> None:
        p = self.root / "design/deps.yaml"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")

    def test_conforming_tree_passes(self):
        fixtures.deps_tree(self.root, CONFORMING)
        rep = depgraph.run(self.root)
        self.assertEqual(rep.checker, "depgraph")
        self.assertEqual(rep.status, "PASS")
        self.assertEqual(rep.counts["violations"], 0)
        self.assertEqual(rep.counts["groups"], 4)
        self.assertTrue(rep.result_line().startswith("RESULT PASS"))

    def test_forbidden_edge_fails_naming_the_policy_line(self):
        fixtures.deps_tree(self.root)
        rep = depgraph.run(self.root)
        self.assertEqual(rep.status, "FAIL")
        self.assertEqual(rep.counts["violations"], 1)
        row = rep.data["violations"][0]
        self.assertEqual(row["from"], "scripts/combat/hit.gd")
        self.assertEqual(row["to"], "scripts/debug/dbg.gd")
        self.assertEqual(row["rule"], "combat -> debug")
        line = policy_line(fixtures.DEPS_POLICY, "- debug")
        self.assertEqual(row["policy"], f"design/deps.yaml:{line}")
        self.assertTrue(
            any(f"policy design/deps.yaml:{line} forbids combat -> debug" in text
                for text in rep.lines),
            rep.lines,
        )

    def test_allowlisted_edge_passes_with_its_reason_on_the_record(self):
        fixtures.deps_tree(self.root, ALLOWED)
        rep = depgraph.run(self.root)
        self.assertEqual(rep.status, "PASS")
        self.assertEqual(rep.counts["violations"], 0)
        self.assertEqual(rep.counts["allowed"], 1)
        row = rep.data["allowed"][0]
        self.assertEqual(
            row["why"],
            "Combat reads the debug note through this one declared seam.",
        )
        self.assertTrue(any(row["why"] in text for text in rep.lines), rep.lines)

    def test_reasonless_allow_entry_is_refused(self):
        fixtures.deps_tree(self.root, REASONLESS)
        rep = depgraph.run(self.root)
        self.assertEqual(rep.status, "FAIL")
        self.assertTrue(
            any("without a reason is refused" in text for text in rep.lines),
            rep.lines,
        )

    def test_reasonless_allow_entry_raises_at_the_load(self):
        fixtures.deps_tree(self.root, REASONLESS)
        with self.assertRaises(DataFileError):
            depgraph.load_policy(self.root)

    def test_no_policy_declared_is_info(self):
        fixtures.deps_tree(self.root, None)
        rep = depgraph.run(self.root)
        self.assertEqual(rep.status, "INFO")
        self.assertEqual(rep.fields["policy"], "absent")
        self.assertTrue(any("design/deps.yaml" in text for text in rep.lines))

    def test_forbidden_pair_naming_an_undeclared_group_is_refused(self):
        fixtures.deps_tree(self.root, CONFORMING.replace("- debug", "- nowhere"))
        rep = depgraph.run(self.root)
        self.assertEqual(rep.status, "FAIL")
        self.assertTrue(any("not a declared group" in text for text in rep.lines), rep.lines)

    def test_stale_allow_entry_fails(self):
        # The allow names a real edge (player -> combat) that no
        # forbidden rule makes a violation: the entry stands for a
        # finding that does not exist.
        text = CONFORMING + """allow:
  scripts/world/player.gd:
    scripts/combat/hit.gd: Left over from an older policy shape.
"""
        fixtures.deps_tree(self.root, text)
        rep = depgraph.run(self.root)
        self.assertEqual(rep.status, "FAIL")
        self.assertEqual(rep.counts["stale_allow"], 1)
        self.assertEqual(rep.data["stale"][0]["from"], "scripts/world/player.gd")

    def test_ungrouped_script_is_counted_never_a_failure(self):
        fixtures.deps_tree(self.root, CONFORMING)
        rep = depgraph.run(self.root)
        self.assertEqual(rep.status, "PASS")
        self.assertEqual(rep.counts["ungrouped"], 1)  # scripts/misc.gd
        self.assertEqual(rep.counts["grouped"], 5)

    def test_standalone_cli_runs_depgraph_and_all(self):
        from godot_qa import cli

        fixtures.deps_tree(self.root)
        self.assertEqual(cli.main(["depgraph", "--root", str(self.root)]), 1)
        # `all` composes every checker's options on one parser:
        # depgraph shares unused's --limit there rather than
        # declaring it twice.
        self.assertEqual(cli.main(["all", "--root", str(self.root)]), 1)
        ok = fixtures.deps_tree(
            self.root / "ok",
            fixtures.DEPS_POLICY.replace("  combat:\n    - debug\n", "  player:\n    - debug\n"),
        )
        self.assertEqual(cli.main(["depgraph", "--root", str(ok)]), 0)

    def test_group_matching_carves_out_with_bang_patterns(self):
        text = """groups:
  combat: ["scripts/combat/**", "!scripts/combat/util.gd"]
  debug: ["scripts/debug/**"]
  numbers: ["scripts/data/**"]
  player: ["scripts/world/**"]
  utility: ["scripts/combat/util.gd"]
forbidden:
  combat:
    - debug
allow:
  scripts/combat/hit.gd:
    scripts/debug/dbg.gd: The one declared seam.
"""
        fixtures.deps_tree(self.root, text)
        policy = depgraph.load_policy(self.root)
        self.assertEqual(policy.group_of("scripts/combat/util.gd"), "utility")
        self.assertEqual(policy.group_of("scripts/combat/hit.gd"), "combat")
        self.assertIsNone(policy.group_of("scripts/misc.gd"))


if __name__ == "__main__":
    unittest.main()
