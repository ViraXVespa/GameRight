from skillsettingskit import *  # noqa: F401,F403
import unittest
from pathlib import Path
from gameright.core import scenarioprofile, skillsettings
from skillsettingskit import NUMBERED, OFF, ON, PARAGRAPHS, VALUED, VALUED_TWO_GROUPS, problem_of, render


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
