from scenarioprofilekit import *  # noqa: F401,F403
import tempfile
import unittest
from pathlib import Path
from gameright.core import definitions, scenarioprofile, setupproof
from gameright.core.starter import build_starter
from scenarioprofilekit import requires_full_surface


@requires_full_surface
class StarterProfileTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)

    def notes(self) -> str:
        return (self.root / "SETUP_NOTES.md").read_text(encoding="utf-8")

    def test_shared_lays_the_coordination_modules_and_records_itself(self):
        found = build_starter(self.root, scenario="shared")
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["scenario"], "shared")
        for module in ("sessions", "worker", "automation"):
            self.assertIn(module, found.fields["modules"])
        # The modules' files stand in the tree.
        self.assertTrue((self.root / "documentation/protocol/work-cycle.md").is_file())
        self.assertTrue(any(
            line.startswith("scenario: the shared profile is recorded")
            for line in found.lines
        ) is False)  # a fresh frame carries the block; no rewrite line
        text = self.notes()
        self.assertEqual(scenarioprofile.parse_scenario(text), "shared")
        self.assertIn("- Scenario: the `shared` profile", text)
        self.assertIn("## Scenario", text)

    def test_solo_lays_the_lean_core_and_prefills_the_skips(self):
        found = build_starter(self.root, scenario="solo")
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["scenario"], "solo")
        self.assertEqual(found.fields["modules"], "none")
        text = self.notes()
        self.assertEqual(scenarioprofile.parse_scenario(text), "solo")
        self.assertIn("The coordination layer, by the solo profile's shape", text)
        self.assertIn("deliberate", text)
        self.assertNotIn("<A surface the project has no use for yet", text)

    def test_no_scenario_is_the_plain_shape(self):
        found = build_starter(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["scenario"], "none")
        text = self.notes()
        self.assertNotIn("gameright-scenario", text)
        self.assertNotIn("## Scenario", text)
        self.assertIn("<A surface the project has no use for yet", text)

    def test_unknown_profile_refuses_in_plain_words_and_writes_nothing(self):
        found = build_starter(self.root, scenario="team")
        self.assertEqual(found.status, "FAIL")
        problem = "\n".join(found.lines)
        self.assertIn("not a scenario profile", problem)
        self.assertIn("shared", problem)
        self.assertIn("solo", problem)
        self.assertEqual(list(self.root.iterdir()), [])

    def test_recorded_profile_supplies_the_next_runs_defaults(self):
        first = build_starter(self.root, scenario="shared")
        self.assertEqual(first.status, "PASS", first.lines)
        again = build_starter(self.root)
        self.assertEqual(again.status, "PASS", again.lines)
        self.assertEqual(again.fields["scenario"], "shared")
        for module in ("sessions", "worker", "automation"):
            self.assertIn(module, again.fields["modules"])

    def test_changing_the_profile_rewrites_only_the_block(self):
        first = build_starter(self.root, scenario="shared")
        self.assertEqual(first.status, "PASS", first.lines)
        before = self.notes()
        # A profile change changes the module set, so the run
        # takes the deliberate-change path every set change
        # takes: refused over the differing files without
        # --force, and nothing — the block included — is
        # written by the refused run.
        refused = build_starter(self.root, scenario="solo")
        self.assertEqual(refused.status, "FAIL")
        self.assertTrue(any(
            "changes the recorded scenario from shared to solo"
            in line for line in refused.lines
        ), refused.lines)
        self.assertEqual(self.notes(), before)
        changed = build_starter(self.root, scenario="solo", force=True)
        self.assertEqual(changed.status, "PASS", changed.lines)
        self.assertTrue(any(
            line.startswith("scenario: changed from shared to solo")
            for line in changed.lines
        ), changed.lines)
        # The old profile's module docs are not removed: they
        # stand, named as left standing in the run's output
        # and in the protocol index — so the changed tree
        # still passes its own routing check (the run's PASS
        # above is the finishing checks' verdict on it).
        self.assertEqual(changed.fields["left_standing"], 3)
        named = "\n".join(changed.lines)
        for rel in ("documentation/protocol/automation.md", "documentation/protocol/session-default.md",
                    "documentation/protocol/worker.md"):
            self.assertIn(f"left standing: {rel}", named)
            self.assertTrue((self.root / rel).is_file(), rel)
        index = (self.root / "documentation/protocol/README.md").read_text(encoding="utf-8")
        self.assertIn("documentation/protocol/worker.md", index)
        self.assertIn("left standing", index)
        after = self.notes()
        self.assertEqual(scenarioprofile.parse_scenario(after), "solo")
        # Everything outside the markers is byte-identical:
        # the create-once discipline holds around the block.
        head_b, rest_b = before.split(scenarioprofile.MARK_START)
        _b, tail_b = rest_b.split(scenarioprofile.MARK_END)
        head_a, rest_a = after.split(scenarioprofile.MARK_START)
        _a, tail_a = rest_a.split(scenarioprofile.MARK_END)
        self.assertEqual(head_b, head_a)
        self.assertEqual(tail_b, tail_a)

    def test_scenario_and_routes_compose(self):
        found = build_starter(
            self.root, scenario="solo", routes=("local",),
        )
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["scenario"], "solo")
        self.assertEqual(found.fields["routes"], "local")
        self.assertTrue((self.root / "documentation/protocol/route-local.md").is_file())
        self.assertEqual(
            scenarioprofile.parse_scenario(self.notes()), "solo",
        )

    def test_a_route_alone_records_no_scenario(self):
        found = build_starter(self.root, routes=("local",))
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["scenario"], "none")
        self.assertNotIn("gameright-scenario", self.notes())
