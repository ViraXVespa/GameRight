from skillskit import *  # noqa: F401,F403
import io
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from gameright.core import skills as skills_mod
from gameright.core.contract import Reporter
from gameright.core.registry import Arg, Context, Registry, load_registry
from gameright.core.skills import (
    ROUTES,
    Skill,
    SkillError,
    check_variants,
    load_skills,
    load_store,
    load_variants,
    parse_skill,
    resolve_form,
)
from skillskit import _ctx


class HandlerTests(unittest.TestCase):
    def test_list_names_every_skill_with_its_trigger(self):
        ctx, out = _ctx()
        status, fields = skills_mod.skills(ctx)
        self.assertEqual(status, "PASS")
        body = "\n".join(out.buffered)
        for skill in load_skills():
            self.assertIn(skill.name, body)
            self.assertIn(skill.applies_when, body)
        self.assertEqual(fields["skills"], len(load_skills()))

    def test_print_returns_the_skill_text_whole(self):
        ctx, out = _ctx("oversized-files")
        status, fields = skills_mod.skills(ctx)
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["version"], 5)
        skill = next(s for s in load_skills() if s.name == "oversized-files")
        self.assertEqual("\n".join(out.buffered), "\n".join(skill.text.splitlines()))

    def test_an_unknown_name_is_refused_in_plain_words(self):
        ctx, out = _ctx("nope")
        status, fields = skills_mod.skills(ctx)
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["error"], "unknown-skill")
        self.assertIn("oversized-files", "\n".join(out.buffered))


class SettingsRenderTests(unittest.TestCase):
    """Issue #1439: a governed skill prints in the one
    unconditional form the tree's recorded settings shape —
    the specimen reads the value back in both positions
    through the product, and a tree whose block cannot be
    read is refused rather than served a guessed form."""

    def _ctx_at(self, root, name="flow-understand", pack=None):
        registry = load_registry()
        command = registry.get("doc", "skills")
        out = Reporter(io.StringIO())
        args = SimpleNamespace(
            name=name, route=None, pack=pack, root=str(root))
        return Context(command, args, out, registry), out

    def _tree(self, value):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        if value is not None:
            from gameright.core import scenarioprofile

            block = scenarioprofile.render_block(
                "shared", "2026-12-19",
                scenarioprofile.Posture(
                    "github", False,
                    understand_web_search=value))
            (root / "SETUP_NOTES.md").write_text(
                "# Setup notes\n\n" + block + "\n",
                encoding="utf-8")
        return root

    def test_the_setting_on_serves_the_search_step(self):
        ctx, out = self._ctx_at(self._tree(True))
        status, fields = skills_mod.skills(ctx)
        self.assertEqual(status, "PASS")
        body = "\n".join(out.buffered)
        self.assertIn("run a web search for prior art", body)
        self.assertNotIn("gameright-setting", body)
        self.assertEqual(
            fields["settings"],
            "understand_web_search on (recorded); "
            "flow_gather on (default)")

    def test_the_setting_off_serves_no_search_step(self):
        ctx, out = self._ctx_at(self._tree(False))
        status, fields = skills_mod.skills(ctx)
        self.assertEqual(status, "PASS")
        body = "\n".join(out.buffered)
        self.assertNotIn("prior art", body)
        self.assertNotIn("gameright-setting", body)
        # The tree declares no flow combination, so the
        # gather toggle stands at its default (on) and
        # the served text carries no gather-off step at
        # all (issue #1442); the questionnaire step
        # renumbers into the search step's place.
        self.assertNotIn("close the seed", body)
        self.assertIn(
            "4. An answered task needs no repeated opening "
            "questionnaire", body)
        self.assertEqual(
            fields["settings"],
            "understand_web_search off (recorded); "
            "flow_gather on (default)")

    def test_an_unrecorded_setting_serves_the_default(self):
        ctx, out = self._ctx_at(self._tree(None))
        status, fields = skills_mod.skills(ctx)
        self.assertEqual(status, "PASS")
        body = "\n".join(out.buffered)
        self.assertNotIn("prior art", body)
        self.assertEqual(
            fields["settings"],
            "understand_web_search off (default); "
            "flow_gather on (default)")

    def test_an_unreadable_block_refuses_the_serve(self):
        root = self._tree(True)
        notes = root / "SETUP_NOTES.md"
        notes.write_text(
            notes.read_text(encoding="utf-8").replace(
                "understand_web_search: true",
                "understand_web_search: sometimes"),
            encoding="utf-8")
        ctx, out = self._ctx_at(root)
        status, fields = skills_mod.skills(ctx)
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["error"], "settings-unreadable")

    def test_a_pack_print_renders_under_the_tree(self):
        ctx, out = self._ctx_at(
            self._tree(True), pack="full-flow")
        status, fields = skills_mod.skills(ctx)
        self.assertEqual(status, "PASS")
        body = "\n".join(out.buffered)
        self.assertIn("run a web search for prior art", body)
        self.assertNotIn("gameright-setting", body)
        self.assertEqual(
            fields["settings"],
            "understand_web_search on (recorded); "
            "flow_gather on (default)")
