from skillsettingskit import *  # noqa: F401,F403
import unittest
from pathlib import Path
from gameright.core import scenarioprofile, skillsettings
from skillsettingskit import tree_with_setting
from test_skillsettings_5 import Record_part2  # noqa: F401


class RecordTests(unittest.TestCase, Record_part2):
    def test_the_record_names_value_and_source(self):
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            root = tree_with_setting(tmp, True)
            record = skillsettings.render_record(
                root, [("understand_web_search", True)])
            self.assertEqual(
                record, "understand_web_search on (recorded)")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            record = skillsettings.render_record(
                root, [("understand_web_search", False)])
            self.assertEqual(
                record, "understand_web_search off (default)")

    def test_setting_values_read_the_tree(self):
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            root = tree_with_setting(tmp, True)
            values, problem = skillsettings.setting_values(root)
            self.assertIsNone(problem)
            self.assertEqual(values["understand_web_search"], True)
            self.assertEqual(values["changelog_mode"], "sequential")
        with tempfile.TemporaryDirectory() as tmp:
            values, problem = skillsettings.setting_values(
                Path(tmp))
            self.assertIsNone(problem)
            self.assertEqual(values["understand_web_search"], False)
            self.assertEqual(values["changelog_mode"], "sequential")

    def _mode_tree(self, tmp, declaration):
        root = Path(tmp)
        if declaration is not None:
            folder = root / "changelog"
            folder.mkdir()
            (folder / "mode").write_text(
                declaration, encoding="utf-8")
        return root

    def test_the_mode_is_read_from_its_own_declaration(self):
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            root = self._mode_tree(tmp, "mode: pooled\n")
            values, problem = skillsettings.setting_values(root)
            self.assertIsNone(problem)
            self.assertEqual(values["changelog_mode"], "pooled")
            record = skillsettings.render_record(
                root, [("changelog_mode", "pooled")])
            self.assertEqual(
                record, "changelog_mode pooled (recorded)")

    def test_an_undeclared_mode_stands_at_the_default(self):
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            root = self._mode_tree(tmp, None)
            record = skillsettings.render_record(
                root, [("changelog_mode", "sequential")])
            self.assertEqual(
                record, "changelog_mode sequential (default)")

    def test_a_mode_that_cannot_be_read_is_a_problem(self):
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            root = self._mode_tree(tmp, "mode: sideways\n")
            _values, problem = skillsettings.setting_values(root)
            self.assertIsNotNone(problem)
            self.assertIn("sideways", problem)

    def _flow_tree(self, tmp, declaration):
        root = Path(tmp)
        if declaration is not None:
            folder = root / "design"
            folder.mkdir()
            (folder / "flow.yaml").write_text(
                declaration, encoding="utf-8")
        return root

    def test_the_flow_toggles_are_read_from_the_declaration(self):
        import tempfile

        declaration = (
            "steps:\n"
            "  gather:\n"
            "    kind: harness\n"
            "    impl: assembly\n"
            "    enabled: false\n"
            "  understand:\n"
            "    kind: agent\n"
            "    language: flow-understand\n")
        with tempfile.TemporaryDirectory() as tmp:
            root = self._flow_tree(tmp, declaration)
            values, problem = skillsettings.setting_values(root)
            self.assertIsNone(problem)
            self.assertEqual(values["flow_gather"], "off")
            self.assertEqual(values["flow_understand"], "on")
            record = skillsettings.render_record(
                root, [("flow_gather", "off")])
            self.assertEqual(record, "flow_gather off (recorded)")

    def test_an_undeclared_flow_stands_at_the_default(self):
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            root = self._flow_tree(tmp, None)
            values, problem = skillsettings.setting_values(root)
            self.assertIsNone(problem)
            self.assertEqual(values["flow_gather"], "on")
            self.assertEqual(values["flow_understand"], "on")
            record = skillsettings.render_record(
                root, [("flow_gather", "on")])
            self.assertEqual(record, "flow_gather on (default)")

    def test_a_defective_flow_declaration_is_a_problem(self):
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            root = self._flow_tree(
                tmp, "steps:\n  gather:\n    kind: bogus\n")
            _values, problem = skillsettings.setting_values(root)
            self.assertIsNotNone(problem)
            self.assertIn("flow declaration", problem)

    def _scenario_tree(self, tmp, name):
        root = Path(tmp)
        if name is not None:
            block = scenarioprofile.render_block(name, "2026-12-19")
            (root / "SETUP_NOTES.md").write_text(
                "# Setup notes\n\n" + block + "\n",
                encoding="utf-8")
        return root

    def test_the_scenario_is_read_from_its_block(self):
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            root = self._scenario_tree(tmp, "shared")
            values, problem = skillsettings.setting_values(root)
            self.assertIsNone(problem)
            self.assertEqual(values["scenario"], "shared")
            record = skillsettings.render_record(
                root, [("scenario", "shared")])
            self.assertEqual(record, "scenario shared (recorded)")

    def test_an_unrecorded_scenario_stands_at_the_solo_default(self):
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            root = self._scenario_tree(tmp, None)
            values, problem = skillsettings.setting_values(root)
            self.assertIsNone(problem)
            self.assertEqual(values["scenario"], "solo")
            record = skillsettings.render_record(
                root, [("scenario", "solo")])
            self.assertEqual(record, "scenario solo (default)")

    def test_a_block_naming_no_profile_is_a_problem(self):
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "SETUP_NOTES.md").write_text(
                "# Setup notes\n\n"
                "<!-- gameright-scenario:start -->\n"
                "- scenario: bogus\n"
                "- recorded: 2026-12-19\n"
                "<!-- gameright-scenario:end -->\n",
                encoding="utf-8")
            _values, problem = skillsettings.setting_values(root)
            self.assertIsNotNone(problem)
            self.assertIn("not a scenario profile", problem)

    def _status_tree(self, tmp, config):
        root = Path(tmp)
        if config is not None:
            (root / "design").mkdir()
            (root / "design" / "status.yaml").write_text(
                config, encoding="utf-8")
        return root
