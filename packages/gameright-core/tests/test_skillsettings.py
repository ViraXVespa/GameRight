"""Issue #1439: settings-governed skill text — the marker laws
and the in-place render. The mechanism's claim is that an agent
reads exactly one unconditional text: the render, not the
reader, decides whether the governed passage stands, and no
served text carries a marker, a conditional branch, or a
pointer to another form.
"""

import unittest
from pathlib import Path

from gameright.core import scenarioprofile, skillsettings

NUMBERED = (
    "First line.\n"
    "\n"
    "1. Alpha step.\n"
    "2. Beta step.\n"
    "<!-- gameright-setting:understand_web_search:start -->\n"
    "3. Governed step.\n"
    "<!-- gameright-setting:understand_web_search:end -->\n"
    "4. Delta step.\n"
    "\n"
    "Closing line.\n"
)

PARAGRAPHS = (
    "Opening paragraph.\n"
    "\n"
    "<!-- gameright-setting:understand_web_search:start -->\n"
    "Governed paragraph.\n"
    "<!-- gameright-setting:understand_web_search:end -->\n"
    "\n"
    "Closing paragraph.\n"
)

ON = {"understand_web_search": True}
OFF = {"understand_web_search": False}


def problem_of(text):
    try:
        skillsettings.setting_blocks(text, "specimen")
    except skillsettings.SettingError as exc:
        return str(exc)
    return None


def render(text, values):
    rendered, _applied = skillsettings.render_text(text, values)
    return rendered


class MarkerLawTests(unittest.TestCase):
    def test_a_well_formed_block_reads_back(self):
        blocks = skillsettings.setting_blocks(NUMBERED, "specimen")
        self.assertEqual(len(blocks), 1)
        self.assertEqual(blocks[0].name, "understand_web_search")

    def test_an_unpaired_start_refuses(self):
        text = NUMBERED.replace(
            "<!-- gameright-setting:understand_web_search:end -->\n",
            "")
        problem = problem_of(text)
        self.assertIn("never closes", problem)

    def test_an_end_without_a_start_refuses(self):
        text = NUMBERED.replace(
            "<!-- gameright-setting:understand_web_search:start -->\n",
            "")
        problem = problem_of(text)
        self.assertIn("closes with no block open", problem)

    def test_a_nested_block_refuses(self):
        text = (
            "<!-- gameright-setting:understand_web_search:start -->\n"
            "<!-- gameright-setting:understand_web_search:start -->\n"
            "Passage.\n"
            "<!-- gameright-setting:understand_web_search:end -->\n"
            "<!-- gameright-setting:understand_web_search:end -->\n"
        )
        problem = problem_of(text)
        self.assertIn("do not nest", problem)

    def test_an_undeclared_setting_refuses(self):
        text = NUMBERED.replace(
            "understand_web_search", "some_other_setting")
        problem = problem_of(text)
        self.assertIn("not a declared setting", problem)

    def test_a_second_block_for_one_setting_refuses(self):
        text = NUMBERED + "\n" + NUMBERED.split("\n", 2)[2]
        problem = problem_of(text)
        self.assertIn("governs two passages", problem)

    def test_an_empty_passage_refuses(self):
        text = (
            "<!-- gameright-setting:understand_web_search:start -->\n"
            "<!-- gameright-setting:understand_web_search:end -->\n"
        )
        problem = problem_of(text)
        self.assertIn("empty", problem)


class RenderTests(unittest.TestCase):
    def test_on_keeps_the_passage_and_strips_the_markers(self):
        rendered = render(NUMBERED, ON)
        self.assertIn("3. Governed step.", rendered)
        self.assertNotIn("gameright-setting", rendered)
        self.assertIn("4. Delta step.", rendered)

    def test_off_removes_the_passage_and_renumbers(self):
        rendered = render(NUMBERED, OFF)
        self.assertNotIn("Governed step.", rendered)
        self.assertNotIn("gameright-setting", rendered)
        self.assertIn("1. Alpha step.", rendered)
        self.assertIn("2. Beta step.", rendered)
        self.assertIn("3. Delta step.", rendered)

    def test_off_removes_a_paragraph_without_doubling_blanks(self):
        rendered = render(PARAGRAPHS, OFF)
        self.assertEqual(
            rendered,
            "Opening paragraph.\n\nClosing paragraph.\n")

    def test_on_keeps_a_paragraph_verbatim(self):
        rendered = render(PARAGRAPHS, ON)
        self.assertIn("Governed paragraph.", rendered)
        self.assertNotIn("gameright-setting", rendered)

    def test_ungoverned_text_renders_byte_identical(self):
        plain = "No markers here.\n\n1. One step.\n2. Another.\n"
        self.assertEqual(render(plain, ON), plain)
        self.assertEqual(render(plain, OFF), plain)

    def test_an_unknown_value_in_the_map_uses_the_default(self):
        rendered = render(NUMBERED, {})
        self.assertNotIn("Governed step.", rendered)

    def test_the_bundled_understand_texts_render_cleanly(self):
        store = Path(__file__).resolve().parent.parent / "src" / (
            "gameright") / "core" / "data" / "skills"
        for name in ("flow-understand.md",
                     "flow-understand-terse.md"):
            text = (store / name).read_text(encoding="utf-8")
            for values in (ON, OFF):
                rendered = render(text, values)
                self.assertNotIn("gameright-setting", rendered)
            on = render(text, ON)
            off = render(text, OFF)
            self.assertIn("prior art", on)
            self.assertNotIn("prior art", off)


VALUED = (
    "First line.\n"
    "\n"
    "1. Alpha step.\n"
    "<!-- gameright-setting:changelog_mode:pooled:start -->\n"
    "2. Pooled step.\n"
    "<!-- gameright-setting:changelog_mode:pooled:end -->\n"
    "<!-- gameright-setting:changelog_mode:sequential:start -->\n"
    "2. Sequential step.\n"
    "<!-- gameright-setting:changelog_mode:sequential:end -->\n"
    "<!-- gameright-setting:changelog_mode:labelled:start -->\n"
    "2. Labelled step.\n"
    "<!-- gameright-setting:changelog_mode:labelled:end -->\n"
    "3. Omega step.\n"
)

VALUED_TWO_GROUPS = VALUED + (
    "<!-- gameright-setting:changelog_mode:pooled:start -->\n"
    "Pooled tail.\n"
    "<!-- gameright-setting:changelog_mode:pooled:end -->\n"
)


class ValuedMarkerLawTests(unittest.TestCase):
    def test_a_valued_group_reads_back(self):
        blocks = skillsettings.setting_blocks(VALUED, "specimen")
        self.assertEqual(
            [(b.name, b.value) for b in blocks],
            [("changelog_mode", "pooled"),
             ("changelog_mode", "sequential"),
             ("changelog_mode", "labelled")])

    def test_a_valued_marker_without_a_value_refuses(self):
        text = VALUED.replace(
            "changelog_mode:pooled:start", "changelog_mode:start")
        self.assertIn("names no value", problem_of(text))

    def test_an_undeclared_value_refuses(self):
        text = VALUED.replace("pooled", "sideways")
        self.assertIn("not one of its declared values",
                      problem_of(text))

    def test_a_boolean_marker_carrying_a_value_refuses(self):
        text = NUMBERED.replace(
            "understand_web_search:start",
            "understand_web_search:pooled:start").replace(
            "understand_web_search:end",
            "understand_web_search:pooled:end")
        self.assertIn("carries a value", problem_of(text))

    def test_markers_pair_by_value(self):
        text = VALUED.replace(
            "changelog_mode:pooled:end",
            "changelog_mode:sequential:end")
        self.assertIn("pair by name, and by value",
                      problem_of(text))

    def test_two_passages_for_one_value_in_a_group_refuse(self):
        text = (
            "<!-- gameright-setting:changelog_mode:pooled:start -->\n"
            "One.\n"
            "<!-- gameright-setting:changelog_mode:pooled:end -->\n"
            "<!-- gameright-setting:changelog_mode:pooled:start -->\n"
            "Two.\n"
            "<!-- gameright-setting:changelog_mode:pooled:end -->\n"
        )
        self.assertIn("in one group", problem_of(text))

    def test_a_second_group_for_one_setting_stands(self):
        blocks = skillsettings.setting_blocks(
            VALUED_TWO_GROUPS, "specimen")
        self.assertEqual(len(blocks), 4)


class ValuedRenderTests(unittest.TestCase):
    def test_each_value_serves_its_own_passage(self):
        for value, kept in (
                ("pooled", "2. Pooled step."),
                ("sequential", "2. Sequential step."),
                ("labelled", "2. Labelled step.")):
            rendered = render(VALUED, {"changelog_mode": value})
            self.assertIn(kept, rendered)
            self.assertIn("3. Omega step.", rendered)
            self.assertNotIn("gameright-setting", rendered)
            for other in ("Pooled", "Sequential", "Labelled"):
                if other not in kept:
                    self.assertNotIn(f"{other} step.", rendered)

    def test_an_unrecorded_value_uses_the_default(self):
        rendered = render(VALUED, {})
        self.assertIn("2. Sequential step.", rendered)

    def test_a_group_of_one_stands_only_under_its_value(self):
        pooled = render(VALUED_TWO_GROUPS, {"changelog_mode": "pooled"})
        self.assertIn("Pooled tail.", pooled)
        labelled = render(
            VALUED_TWO_GROUPS, {"changelog_mode": "labelled"})
        self.assertNotIn("Pooled tail.", labelled)
        self.assertNotIn("gameright-setting", labelled)

    def test_the_bundled_changelog_text_renders_per_mode(self):
        store = Path(__file__).resolve().parent.parent / "src" / (
            "gameright") / "core" / "data" / "skills"
        text = (store / "write-changelog-entry.md").read_text(
            encoding="utf-8")
        renders = {
            mode: render(text, {"changelog_mode": mode})
            for mode in ("pooled", "sequential", "labelled")
        }
        for rendered in renders.values():
            self.assertNotIn("gameright-setting", rendered)
        self.assertIn("Name the file for the pool",
                      renders["pooled"])
        self.assertIn("One stray minor", renders["pooled"])
        self.assertNotIn("versionless working name",
                         renders["pooled"])
        self.assertNotIn("the landing step runs",
                         renders["pooled"])
        self.assertIn("versionless working name",
                      renders["sequential"])
        self.assertIn("the landing step runs on its branch",
                      renders["sequential"])
        self.assertNotIn("chain walk", renders["sequential"])
        self.assertIn("provisional", renders["labelled"])
        self.assertIn("chain walk", renders["labelled"])
        self.assertNotIn("Name the file for the pool",
                         renders["labelled"])

    def test_the_bundled_adoption_text_renders_per_scenario(self):
        # Issue #1444: past the scenario decision, the
        # adoption text in force is the decided
        # scenario's form — the shared form names its
        # coordination checks outright, the solo form
        # carries none, and neither carries the other
        # scenario's branch as a conditional.
        store = Path(__file__).resolve().parent.parent / "src" / (
            "gameright") / "core" / "data" / "skills"
        text = (store / "install-and-adopt.md").read_text(
            encoding="utf-8")
        shared = render(text, {"scenario": "shared"})
        solo = render(text, {"scenario": "solo"})
        for rendered in (shared, solo):
            self.assertNotIn("gameright-setting", rendered)
            self.assertNotIn("on a shared tree", rendered)
        self.assertIn("wires the three coordination checks",
                      shared)
        self.assertIn("status claims-check", shared)
        self.assertIn("6. The boundaries", shared)
        self.assertNotIn("claims-check", solo)
        self.assertIn("5. Prove the adoption took", solo)
        self.assertIn("6. The boundaries", solo)

    def test_the_bundled_report_text_renders_per_status_settings(self):
        # Issue #1445: the report text served for a
        # tree carries only its configuration's route —
        # the declared mode's packet-file form, and the
        # wired route's text where a checkpoint stands
        # declared, the packet route's where none does.
        store = Path(__file__).resolve().parent.parent / "src" / (
            "gameright") / "core" / "data" / "skills"
        text = (store / "render-status-report.md").read_text(
            encoding="utf-8")

        def bundled(mode, route):
            return render(
                text, {"status_mode": mode, "status_route": route})

        packet = bundled("rolling", "packet")
        self.assertIn("`status-packet.json` in the watching tree",
                      packet)
        self.assertIn("gameright status packet --requester",
                      packet)
        self.assertNotIn("gameright status report", packet)
        self.assertIn("5. The tool section rides the report",
                      packet)
        archived = bundled("archive", "packet")
        self.assertIn("the stamped file under `status-packets/`",
                      archived)
        self.assertNotIn("status-packet.json", archived)
        wired = bundled("rolling", "wired")
        self.assertIn("gameright status report --requester",
                      wired)
        self.assertIn("2. Run the wired route", wired)
        self.assertNotIn("gameright status packet", wired)
        self.assertNotIn("Run it once", wired)
        self.assertNotIn("The tool section rides the report",
                         wired)
        for rendered in (packet, archived, wired):
            self.assertNotIn("gameright-setting", rendered)

    def test_the_bundled_flow_texts_render_per_toggle(self):
        store = Path(__file__).resolve().parent.parent / "src" / (
            "gameright") / "core" / "data" / "skills"

        def bundled(name, values):
            text = (store / name).read_text(encoding="utf-8")
            return render(text, values)

        understand_on = bundled(
            "flow-understand.md", {"flow_gather": "on"})
        understand_off = bundled(
            "flow-understand.md", {"flow_gather": "off"})
        self.assertNotIn("gameright-setting", understand_on)
        self.assertNotIn("close the seed", understand_on)
        # The web-search setting stands at its default
        # (off) in these values, so the seed-closing step
        # renumbers to 4; with the search step standing
        # it reads 5, as the stored numbering carries it.
        self.assertIn("4. There is no packet: close the seed",
                      understand_off)
        understand_off_searching = bundled(
            "flow-understand.md",
            {"flow_gather": "off", "understand_web_search": True})
        self.assertIn("5. There is no packet: close the seed",
                      understand_off_searching)
        self.assertNotIn("With gather off", understand_off)
        terse_on = bundled(
            "flow-understand-terse.md", {"flow_gather": "on"})
        terse_off = bundled(
            "flow-understand-terse.md", {"flow_gather": "off"})
        self.assertNotIn("No packet", terse_on)
        self.assertIn("No packet: close the seed", terse_off)
        self.assertNotIn("(gather off)", terse_off)
        for rendered in (terse_on, terse_off):
            self.assertIn("Ask only what is missing", rendered)
            self.assertNotIn("\n\n\n", rendered)
        implement_on = bundled(
            "flow-implement.md", {"flow_understand": "on"})
        implement_off = bundled(
            "flow-implement.md", {"flow_understand": "off"})
        self.assertIn(
            "1. Implement the named outcome the approach states.",
            implement_on)
        self.assertIn("the approach's declared scope", implement_on)
        self.assertNotIn("the whole brief", implement_on)
        self.assertIn("There is no approach: the task and the "
                      "packet are the whole brief", implement_off)
        self.assertIn("the brief's declared scope", implement_off)
        self.assertNotIn("the approach's declared scope",
                         implement_off)
        self.assertNotIn("gameright-setting", implement_off)


class BudgetJudgmentTests(unittest.TestCase):
    """Issue #1441: a governed text is judged on its
    renders — the stored form may stand over the budgets
    when every form the render can serve stands inside
    them, and a render outside them refuses the load."""

    def _skill(self, text):
        from types import SimpleNamespace

        return SimpleNamespace(name="specimen", text=text)

    def test_a_stored_form_over_budget_with_fitting_renders_stands(self):
        passage = "x" * 1500
        text = "Spine.\n" + "".join(
            f"<!-- gameright-setting:changelog_mode:{mode}:start -->\n"
            f"{passage}\n"
            f"<!-- gameright-setting:changelog_mode:{mode}:end -->\n"
            for mode in ("pooled", "sequential", "labelled"))
        self.assertGreater(len(text.encode("utf-8")), 4000)
        skillsettings.check_store_texts(
            [self._skill(text)], {}, 4000, 30)

    def test_a_render_over_budget_refuses(self):
        text = (
            "<!-- gameright-setting:changelog_mode:pooled:start -->\n"
            + "x" * 4500 + "\n"
            "<!-- gameright-setting:changelog_mode:pooled:end -->\n")
        with self.assertRaises(skillsettings.SettingError) as caught:
            skillsettings.check_store_texts(
                [self._skill(text)], {}, 4000, 30)
        self.assertIn("rendered under", str(caught.exception))
        self.assertIn("over the 4000-byte", str(caught.exception))


def tree_with_setting(tmp, value):
    root = Path(tmp)
    block = scenarioprofile.render_block(
        "shared", "2026-12-19",
        scenarioprofile.Posture(
            "github", False, understand_web_search=value))
    (root / "SETUP_NOTES.md").write_text(
        "# Setup notes\n\n" + block + "\n", encoding="utf-8")
    return root


class RecordTests(unittest.TestCase):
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
