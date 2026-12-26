from skillskit import *  # noqa: F401,F403
import io
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from gameright.core import skills as skills_mod
from gameright.core.contract import Reporter
from gameright.core.registry import Arg, Context, Registry, load_registry
from skillskit import FLOW_DECLARATION


class ChangelogModeRenderTests(unittest.TestCase):
    """Issue #1441: the changelog-entry skill prints in
    the one unconditional form the tree's declared mode
    shapes — the naming rule, the derivation, and the
    landing behaviour of that mode only — read from the
    tree's own changelog/mode, so a mode change serves
    the new form with no edit to the skill's source."""

    def _ctx_at(self, root, pack=None):
        registry = load_registry()
        command = registry.get("doc", "skills")
        out = Reporter(io.StringIO())
        args = SimpleNamespace(
            name="write-changelog-entry", route=None,
            pack=pack, root=str(root))
        return Context(command, args, out, registry), out

    def _tree(self, declaration):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        if declaration is not None:
            folder = root / "changelog"
            folder.mkdir()
            (folder / "mode").write_text(
                declaration, encoding="utf-8")
        return root

    def test_a_pooled_tree_serves_the_pooled_form(self):
        ctx, out = self._ctx_at(self._tree("mode: pooled\n"))
        status, fields = skills_mod.skills(ctx)
        self.assertEqual(status, "PASS")
        body = "\n".join(out.buffered)
        self.assertIn("Name the file for the pool", body)
        self.assertIn("One stray minor", body)
        self.assertNotIn("versionless working name", body)
        self.assertNotIn("gameright-setting", body)
        self.assertEqual(
            fields["settings"], "changelog_mode pooled (recorded)")

    def test_a_sequential_tree_serves_the_sequential_form(self):
        ctx, out = self._ctx_at(self._tree("mode: sequential\n"))
        status, fields = skills_mod.skills(ctx)
        self.assertEqual(status, "PASS")
        body = "\n".join(out.buffered)
        self.assertIn("versionless working name", body)
        self.assertIn("the landing step runs on its branch", body)
        self.assertNotIn("Name the file for the pool", body)
        self.assertNotIn("gameright-setting", body)
        self.assertEqual(
            fields["settings"],
            "changelog_mode sequential (recorded)")

    def test_no_mode_file_serves_the_default_mode(self):
        ctx, out = self._ctx_at(self._tree(None))
        status, fields = skills_mod.skills(ctx)
        self.assertEqual(status, "PASS")
        body = "\n".join(out.buffered)
        self.assertIn("versionless working name", body)
        self.assertEqual(
            fields["settings"],
            "changelog_mode sequential (default)")

    def test_a_labelled_tree_serves_the_labelled_form(self):
        ctx, out = self._ctx_at(self._tree("mode: labelled\n"))
        status, fields = skills_mod.skills(ctx)
        self.assertEqual(status, "PASS")
        body = "\n".join(out.buffered)
        self.assertIn("provisional", body)
        self.assertIn("chain walk", body)
        self.assertNotIn("Name the file for the pool", body)
        self.assertEqual(
            fields["settings"],
            "changelog_mode labelled (recorded)")

    def test_a_mode_change_serves_the_new_form(self):
        root = self._tree("mode: pooled\n")
        ctx, out = self._ctx_at(root)
        status, _fields = skills_mod.skills(ctx)
        self.assertEqual(status, "PASS")
        self.assertIn(
            "Name the file for the pool", "\n".join(out.buffered))
        (root / "changelog" / "mode").write_text(
            "mode: labelled\n", encoding="utf-8")
        ctx, out = self._ctx_at(root)
        status, fields = skills_mod.skills(ctx)
        self.assertEqual(status, "PASS")
        body = "\n".join(out.buffered)
        self.assertIn("provisional", body)
        self.assertNotIn("Name the file for the pool", body)
        self.assertEqual(
            fields["settings"],
            "changelog_mode labelled (recorded)")

    def test_a_mode_that_cannot_be_read_refuses_the_serve(self):
        ctx, out = self._ctx_at(self._tree("mode: sideways\n"))
        status, fields = skills_mod.skills(ctx)
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["error"], "settings-unreadable")

    def test_a_pack_print_renders_under_the_tree(self):
        ctx, out = self._ctx_at(
            self._tree("mode: pooled\n"), pack="landing")
        status, fields = skills_mod.skills(ctx)
        self.assertEqual(status, "PASS")
        body = "\n".join(out.buffered)
        self.assertIn("Name the file for the pool", body)
        self.assertNotIn("versionless working name", body)
        self.assertNotIn("gameright-setting", body)
        self.assertEqual(
            fields["settings"], "changelog_mode pooled (recorded)")


class FlowToggleRenderTests(unittest.TestCase):
    """Issue #1442: the flow step languages print in the
    one unconditional form the tree's flow declaration
    shapes — the understand language under the gather
    toggle, the implement language under the understand
    toggle — read from the tree's own design/flow.yaml,
    so a toggle change serves the new form with no edit
    to the skills' source."""

    def _ctx_at(self, root, name):
        registry = load_registry()
        command = registry.get("doc", "skills")
        out = Reporter(io.StringIO())
        args = SimpleNamespace(
            name=name, route=None, pack=None, root=str(root))
        return Context(command, args, out, registry), out

    def _tree(self, gather="true", understand="true"):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        folder = root / "design"
        folder.mkdir()
        (folder / "flow.yaml").write_text(
            FLOW_DECLARATION.format(
                gather=gather, understand=understand),
            encoding="utf-8")
        return root

    def test_gather_off_serves_the_seed_closing_step(self):
        ctx, out = self._ctx_at(
            self._tree(gather="false"), "flow-understand")
        status, fields = skills_mod.skills(ctx)
        self.assertEqual(status, "PASS")
        body = "\n".join(out.buffered)
        self.assertIn("4. There is no packet: close the seed", body)
        self.assertNotIn("With gather off", body)
        self.assertNotIn("gameright-setting", body)
        self.assertEqual(
            fields["settings"],
            "understand_web_search off (default); "
            "flow_gather off (recorded)")

    def test_gather_on_serves_no_seed_closing_step(self):
        ctx, out = self._ctx_at(self._tree(), "flow-understand")
        status, fields = skills_mod.skills(ctx)
        self.assertEqual(status, "PASS")
        body = "\n".join(out.buffered)
        self.assertNotIn("close the seed", body)
        self.assertNotIn("gameright-setting", body)
        self.assertEqual(
            fields["settings"],
            "understand_web_search off (default); "
            "flow_gather on (recorded)")

    def test_understand_off_serves_the_brief_form(self):
        ctx, out = self._ctx_at(
            self._tree(understand="false"), "flow-implement")
        status, fields = skills_mod.skills(ctx)
        self.assertEqual(status, "PASS")
        body = "\n".join(out.buffered)
        self.assertIn(
            "the task and the packet are the whole brief", body)
        self.assertIn("the brief's declared scope", body)
        self.assertNotIn("the approach's declared scope", body)
        self.assertNotIn("gameright-setting", body)
        self.assertEqual(
            fields["settings"], "flow_understand off (recorded)")

    def test_a_toggle_change_serves_the_new_form(self):
        root = self._tree(gather="true")
        ctx, out = self._ctx_at(root, "flow-understand")
        status, _fields = skills_mod.skills(ctx)
        self.assertEqual(status, "PASS")
        self.assertNotIn(
            "close the seed", "\n".join(out.buffered))
        (root / "design" / "flow.yaml").write_text(
            FLOW_DECLARATION.format(gather="false", understand="true"),
            encoding="utf-8")
        ctx, out = self._ctx_at(root, "flow-understand")
        status, fields = skills_mod.skills(ctx)
        self.assertEqual(status, "PASS")
        self.assertIn(
            "close the seed", "\n".join(out.buffered))
        self.assertEqual(
            fields["settings"],
            "understand_web_search off (default); "
            "flow_gather off (recorded)")
