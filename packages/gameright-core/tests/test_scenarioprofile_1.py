from scenarioprofilekit import *  # noqa: F401,F403
import unittest
from gameright.core import definitions, scenarioprofile, setupproof
from scenarioprofilekit import make_tree, notes_with_scenario


class RecordBlockTests(unittest.TestCase):
    def test_parse_round_trip(self):
        text = notes_with_scenario("shared")
        self.assertEqual(scenarioprofile.parse_scenario(text), "shared")

    def test_no_block_is_no_profile(self):
        self.assertIsNone(scenarioprofile.parse_scenario("# Notes\n"))
        tmp, root = make_tree({})
        self.addCleanup(tmp.cleanup)
        self.assertEqual(scenarioprofile.recorded_scenario(root), (None, None))

    def test_unknown_recorded_value_is_a_plain_problem(self):
        tmp, root = make_tree({
            "SETUP_NOTES.md": notes_with_scenario("bogus"),
        })
        self.addCleanup(tmp.cleanup)
        name, problem = scenarioprofile.recorded_scenario(root)
        self.assertIsNone(name)
        self.assertIn("not a scenario profile", problem)
        self.assertIn("shared", problem)
        self.assertIn("solo", problem)

    def test_write_block_replaces_only_the_block(self):
        tmp, root = make_tree({
            "SETUP_NOTES.md": (
                "# Setup notes\n\nAdopter prose.\n\n## Scenario\n\n"
                + scenarioprofile.render_block("shared", "2026-12-14")
                + "\n\n## Proof record\n\nAdopter tail.\n"
            ),
        })
        self.addCleanup(tmp.cleanup)
        path = root / "SETUP_NOTES.md"
        scenarioprofile.write_block(path, "solo", "2026-12-15")
        text = path.read_text(encoding="utf-8")
        self.assertEqual(scenarioprofile.parse_scenario(text), "solo")
        self.assertIn("Adopter prose.", text)
        self.assertIn("Adopter tail.", text)
        self.assertEqual(text.count("gameright-scenario:start"), 1)

    def test_write_block_appends_to_a_blockless_file(self):
        tmp, root = make_tree({"SETUP_NOTES.md": "# Setup notes\n\nProse.\n"})
        self.addCleanup(tmp.cleanup)
        path = root / "SETUP_NOTES.md"
        scenarioprofile.write_block(path, "shared", "2026-12-14")
        text = path.read_text(encoding="utf-8")
        self.assertTrue(text.startswith("# Setup notes\n\nProse.\n"))
        self.assertEqual(scenarioprofile.parse_scenario(text), "shared")
