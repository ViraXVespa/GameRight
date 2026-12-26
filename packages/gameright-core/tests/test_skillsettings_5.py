from skillsettingskit import *  # noqa: F401,F403
import unittest
from gameright.core import scenarioprofile, skillsettings


class Record_part2:
    def test_the_status_settings_are_read_from_the_config(self):
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            root = self._status_tree(
                tmp, "mode: archive\n"
                "checkpoint: design/checkpoint.md\n")
            values, problem = skillsettings.setting_values(root)
            self.assertIsNone(problem)
            self.assertEqual(values["status_mode"], "archive")
            self.assertEqual(values["status_route"], "wired")
            record = skillsettings.render_record(
                root, [("status_route", "wired")])
            self.assertEqual(record, "status_route wired (recorded)")

    def test_a_config_declaring_no_checkpoint_takes_the_packet_route(self):
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            root = self._status_tree(tmp, "mode: rolling\n")
            values, problem = skillsettings.setting_values(root)
            self.assertIsNone(problem)
            self.assertEqual(values["status_mode"], "rolling")
            self.assertEqual(values["status_route"], "packet")

    def test_an_undeclared_status_config_stands_at_the_defaults(self):
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            root = self._status_tree(tmp, None)
            values, problem = skillsettings.setting_values(root)
            self.assertIsNone(problem)
            self.assertEqual(values["status_mode"], "rolling")
            self.assertEqual(values["status_route"], "packet")
            record = skillsettings.render_record(
                root, [("status_mode", "rolling")])
            self.assertEqual(
                record, "status_mode rolling (default)")

    def test_a_defective_status_config_is_a_problem(self):
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            root = self._status_tree(tmp, "mode: sideways\n")
            _values, problem = skillsettings.setting_values(root)
            self.assertIsNotNone(problem)
            self.assertIn("status config", problem)

    def test_flow_toggle_values_read_parsed_steps(self):
        from gameright.core.flowcheck import parse_declaration

        steps, problems, _seeds = parse_declaration(
            "steps:\n"
            "  gather:\n"
            "    kind: harness\n"
            "    impl: assembly\n"
            "    enabled: false\n"
            "  understand:\n"
            "    kind: agent\n"
            "    language: flow-understand\n")
        self.assertEqual(problems, [])
        self.assertEqual(
            skillsettings.flow_toggle_values(steps),
            {"flow_gather": "off", "flow_understand": "on"})
        self.assertEqual(
            skillsettings.flow_toggle_values([]),
            {"flow_gather": "off", "flow_understand": "off"})

    def test_the_prove_binding_is_read_from_the_declaration(self):
        import tempfile

        declaration = (
            "steps:\n"
            "  gather:\n"
            "    kind: harness\n"
            "    impl: assembly\n"
            "  prove:\n"
            "    kind: harness\n"
            "    impl: prove-umbrella\n"
            "    language: flow-prove\n")
        with tempfile.TemporaryDirectory() as tmp:
            root = self._flow_tree(tmp, declaration)
            values, problem = skillsettings.setting_values(root)
            self.assertIsNone(problem)
            self.assertEqual(
                values["flow_prove_binding"], "prove_umbrella")
            record = skillsettings.render_record(
                root, [("flow_prove_binding", "prove_umbrella")])
            self.assertEqual(
                record,
                "flow_prove_binding prove_umbrella (recorded)")

    def test_an_undeclared_flow_stands_at_the_cases_binding(self):
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            root = self._flow_tree(tmp, None)
            values, problem = skillsettings.setting_values(root)
            self.assertIsNone(problem)
            self.assertEqual(
                values["flow_prove_binding"], "prove_cases")
            record = skillsettings.render_record(
                root, [("flow_prove_binding", "prove_cases")])
            self.assertEqual(
                record,
                "flow_prove_binding prove_cases (default)")

    def test_flow_binding_values_read_parsed_steps(self):
        from gameright.core.flowcheck import parse_declaration

        steps, problems, _seeds = parse_declaration(
            "steps:\n"
            "  prove:\n"
            "    kind: harness\n"
            "    impl: prove-umbrella\n"
            "    language: flow-prove\n")
        self.assertEqual(problems, [])
        self.assertEqual(
            skillsettings.flow_binding_values(steps),
            {"flow_prove_binding": "prove_umbrella"})
        steps, problems, _seeds = parse_declaration(
            "steps:\n"
            "  prove:\n"
            "    kind: harness\n"
            "    impl: prove-cases\n"
            "    language: flow-prove\n")
        self.assertEqual(problems, [])
        self.assertEqual(
            skillsettings.flow_binding_values(steps),
            {"flow_prove_binding": "prove_cases"})
        self.assertEqual(
            skillsettings.flow_binding_values([]),
            {"flow_prove_binding": "prove_cases"})


if __name__ == "__main__":
    unittest.main()
