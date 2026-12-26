from scenarioprofilekit import *  # noqa: F401,F403
import unittest
from gameright.core import definitions, scenarioprofile, setupproof
from gameright.core.starter import build_starter
from scenarioprofilekit import make_tree, notes_with_posture, notes_with_scenario, requires_full_surface


class PostureTests(unittest.TestCase):
    """The posture keys (issue #944): one block carries the
    profile and the posture; defaults are the standing
    shape; a malformed value refuses in plain words."""

    def test_posture_round_trip(self):
        posture = scenarioprofile.Posture("local-git", True)
        text = notes_with_posture(posture)
        parsed, problem = scenarioprofile.parse_posture(text)
        self.assertIsNone(problem)
        self.assertEqual(parsed, posture)

    def test_absent_keys_are_the_defaults(self):
        text = notes_with_scenario("solo")
        parsed, problem = scenarioprofile.parse_posture(text)
        self.assertIsNone(problem)
        self.assertEqual(parsed, scenarioprofile.DEFAULT_POSTURE)

    def test_no_block_is_the_default_posture(self):
        tmp, root = make_tree({})
        self.addCleanup(tmp.cleanup)
        posture, problem = scenarioprofile.recorded_posture(root)
        self.assertIsNone(problem)
        self.assertEqual(posture, scenarioprofile.DEFAULT_POSTURE)

    def test_a_posture_only_block_reads_back(self):
        text = (
            "# Setup notes\n\n"
            + scenarioprofile.render_block(
                None, "2026-12-17",
                scenarioprofile.Posture("none", False))
            + "\n"
        )
        self.assertIsNone(scenarioprofile.parse_scenario(text))
        parsed, problem = scenarioprofile.parse_posture(text)
        self.assertIsNone(problem)
        self.assertEqual(parsed.source_control, "none")

    def test_a_malformed_source_control_refuses_plainly(self):
        text = notes_with_posture(
            scenarioprofile.Posture("shared", False))
        text = text.replace(
            "- source_control: shared", "- source_control: bogus")
        _parsed, problem = scenarioprofile.parse_posture(text)
        self.assertIsNotNone(problem)
        self.assertIn("bogus", problem)
        self.assertIn("github, local-git, none", problem)

    def test_a_malformed_read_only_refuses_plainly(self):
        text = notes_with_posture(
            scenarioprofile.Posture("github", False))
        text = text.replace("- read_only: false", "- read_only: yes")
        _parsed, problem = scenarioprofile.parse_posture(text)
        self.assertIsNotNone(problem)
        self.assertIn("yes", problem)

    @requires_full_surface
    def test_starter_records_and_changes_the_posture(self):
        tmp, root = make_tree({})
        self.addCleanup(tmp.cleanup)
        found = build_starter(root, source_control="none")
        self.assertEqual(found.fields["source_control"], "none")
        posture, problem = scenarioprofile.recorded_posture(root)
        self.assertIsNone(problem)
        self.assertEqual(posture.source_control, "none")
        found = build_starter(root, source_control="github")
        self.assertEqual(found.fields["source_control"], "github")
        posture, problem = scenarioprofile.recorded_posture(root)
        self.assertIsNone(problem)
        self.assertEqual(posture.source_control, "github")
        self.assertTrue(
            any("posture:" in line for line in found.lines))

    def test_starter_refuses_a_malformed_posture_value(self):
        tmp, root = make_tree({})
        self.addCleanup(tmp.cleanup)
        found = build_starter(root, source_control="bogus")
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(
            any("bogus" in line for line in found.lines))

    def test_the_default_render_is_byte_identical(self):
        plain = scenarioprofile.render_block("shared", "2026-12-14")
        self.assertNotIn("source_control", plain)
        self.assertNotIn("read_only", plain)

    def test_the_web_search_setting_round_trips(self):
        posture = scenarioprofile.Posture(
            "github", False, understand_web_search=True)
        text = notes_with_posture(posture)
        self.assertIn("- understand_web_search: true", text)
        parsed, problem = scenarioprofile.parse_posture(text)
        self.assertIsNone(problem)
        self.assertEqual(parsed, posture)

    def test_an_absent_web_search_key_is_the_default(self):
        text = notes_with_posture(
            scenarioprofile.Posture("github", False))
        text = text.replace(
            "- understand_web_search: false\n", "")
        parsed, problem = scenarioprofile.parse_posture(text)
        self.assertIsNone(problem)
        self.assertFalse(parsed.understand_web_search)

    def test_a_malformed_web_search_value_refuses_plainly(self):
        text = notes_with_posture(scenarioprofile.Posture(
            "github", False, understand_web_search=True))
        text = text.replace(
            "- understand_web_search: true",
            "- understand_web_search: sometimes")
        _parsed, problem = scenarioprofile.parse_posture(text)
        self.assertIsNotNone(problem)
        self.assertIn("sometimes", problem)
        self.assertIn("neither true nor false", problem)

    def test_recorded_settings_name_value_and_source(self):
        tmp, root = make_tree({
            "SETUP_NOTES.md": notes_with_posture(
                scenarioprofile.Posture(
                    "github", False,
                    understand_web_search=True)),
        })
        self.addCleanup(tmp.cleanup)
        reads, problem = scenarioprofile.setting_reads(root)
        self.assertIsNone(problem)
        self.assertEqual(
            reads, {"understand_web_search": (True, True)})
        values, problem = scenarioprofile.recorded_settings(root)
        self.assertIsNone(problem)
        self.assertEqual(values, {"understand_web_search": True})
        tmp, root = make_tree({})
        self.addCleanup(tmp.cleanup)
        reads, problem = scenarioprofile.setting_reads(root)
        self.assertIsNone(problem)
        self.assertEqual(
            reads, {"understand_web_search": (False, False)})

    @requires_full_surface
    def test_starter_records_and_changes_the_setting(self):
        tmp, root = make_tree({})
        self.addCleanup(tmp.cleanup)
        found = build_starter(
            root, understand_web_search="true")
        self.assertEqual(found.status, "PASS")
        self.assertIs(found.fields["understand_web_search"], True)
        posture, problem = scenarioprofile.recorded_posture(root)
        self.assertIsNone(problem)
        self.assertTrue(posture.understand_web_search)
        found = build_starter(
            root, understand_web_search="false")
        self.assertIs(found.fields["understand_web_search"], False)
        posture, problem = scenarioprofile.recorded_posture(root)
        self.assertIsNone(problem)
        self.assertFalse(posture.understand_web_search)

    def test_starter_refuses_a_malformed_setting_value(self):
        tmp, root = make_tree({})
        self.addCleanup(tmp.cleanup)
        found = build_starter(
            root, understand_web_search="sometimes")
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(
            any("sometimes" in line for line in found.lines))
