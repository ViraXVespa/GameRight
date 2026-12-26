from scenarioprofilekit import *  # noqa: F401,F403
import unittest
from gameright.core import definitions, scenarioprofile, setupproof
from gameright.core.cisetup import build_ci, detect_surfaces
from scenarioprofilekit import call_proof, make_tree, notes_with_scenario, proof_registry


class ProofProfileTests(unittest.TestCase):
    def test_closing_excluded_follows_the_profile(self):
        base = setupproof.EXCLUDED
        self.assertEqual(setupproof.closing_excluded(None), base)
        self.assertEqual(setupproof.closing_excluded("solo"), base)
        shared = setupproof.closing_excluded("shared")
        self.assertEqual(shared[: len(base)], base)
        self.assertEqual(
            [step for step, _reason in shared[len(base):]],
            ["status claims-check", "status decisions-check",
             "status gates-check"],
        )

    def test_shared_tree_renders_the_coordination_steps_excluded(self):
        tmp, root = make_tree({
            "SETUP_NOTES.md": notes_with_scenario("shared"),
            "CHANGELOG.md": "# Changelog\n",
        })
        self.addCleanup(tmp.cleanup)
        status, fields, text = call_proof(root, proof_registry())
        self.assertEqual(fields["scenario"], "shared")
        self.assertIn("Scenario: the shared profile", text)
        for step in ("status claims-check", "status decisions-check",
                     "status gates-check"):
            self.assertIn(f"- {step}: EXCLUDED", text)

    def test_solo_tree_never_carries_the_coordination_steps(self):
        tmp, root = make_tree({
            "SETUP_NOTES.md": notes_with_scenario("solo"),
            "CHANGELOG.md": "# Changelog\n",
        })
        self.addCleanup(tmp.cleanup)
        status, fields, text = call_proof(root, proof_registry())
        self.assertEqual(fields["scenario"], "solo")
        self.assertNotIn("claims-check", text)
        self.assertNotIn("gates-check", text)

    def test_no_scenario_renders_exactly_the_standing_set(self):
        tmp, root = make_tree({"CHANGELOG.md": "# Changelog\n"})
        self.addCleanup(tmp.cleanup)
        status, fields, text = call_proof(root, proof_registry())
        self.assertEqual(fields["scenario"], "none")
        self.assertNotIn("Scenario:", text)
        self.assertIn("prove deps: EXCLUDED", text)
        self.assertNotIn("claims-check", text)

    def test_an_unreadable_scenario_block_refuses_plainly(self):
        tmp, root = make_tree({
            "SETUP_NOTES.md": notes_with_scenario("bogus"),
            "CHANGELOG.md": "# Changelog\n",
        })
        self.addCleanup(tmp.cleanup)
        status, fields, _text = call_proof(root, proof_registry())
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["error"], "scenario-unreadable")


class CiProfileTests(unittest.TestCase):
    def test_shared_with_the_declaration_wires_the_coordination_jobs(self):
        tmp, root = make_tree({
            "SETUP_NOTES.md": notes_with_scenario("shared"),
            "documentation/design/status.yaml": "requesters: {}\n",
        })
        self.addCleanup(tmp.cleanup)
        surfaces, problems = detect_surfaces(root)
        self.assertEqual(problems, [])
        for surface in ("claims", "decisions", "gates"):
            self.assertIn(surface, surfaces)
        found = build_ci(root)
        self.assertEqual(found.status, "PASS", found.lines)
        workflow = (root / ".github/workflows/gameright.yml").read_text(
            encoding="utf-8",
        )
        for command in ("claims-check", "decisions-check", "gates-check"):
            self.assertIn(f"gameright status {command} --root .", workflow)

    def test_shared_without_the_declaration_wires_no_coordination_job(self):
        tmp, root = make_tree({
            "SETUP_NOTES.md": notes_with_scenario("shared"),
        })
        self.addCleanup(tmp.cleanup)
        surfaces, problems = detect_surfaces(root)
        self.assertEqual(problems, [])
        for surface in ("claims", "decisions", "gates"):
            self.assertNotIn(surface, surfaces)

    def test_solo_with_the_declaration_wires_no_coordination_job(self):
        tmp, root = make_tree({
            "SETUP_NOTES.md": notes_with_scenario("solo"),
            "documentation/design/status.yaml": "requesters: {}\n",
        })
        self.addCleanup(tmp.cleanup)
        surfaces, problems = detect_surfaces(root)
        self.assertEqual(problems, [])
        for surface in ("claims", "decisions", "gates"):
            self.assertNotIn(surface, surfaces)

    def test_an_unreadable_scenario_block_is_a_problem(self):
        tmp, root = make_tree({
            "SETUP_NOTES.md": notes_with_scenario("bogus"),
            "documentation/design/status.yaml": "requesters: {}\n",
        })
        self.addCleanup(tmp.cleanup)
        _surfaces, problems = detect_surfaces(root)
        self.assertTrue(any("not a scenario profile" in p for p in problems))
