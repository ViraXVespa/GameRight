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
            self.assertEqual(
                values, {"understand_web_search": True})
        with tempfile.TemporaryDirectory() as tmp:
            values, problem = skillsettings.setting_values(
                Path(tmp))
            self.assertIsNone(problem)
            self.assertEqual(
                values, {"understand_web_search": False})


if __name__ == "__main__":
    unittest.main()
