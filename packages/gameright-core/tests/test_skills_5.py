from skillskit import *  # noqa: F401,F403
import io
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from types import SimpleNamespace
from gameright.core import skills as skills_mod
from gameright.core.cli import build_parser
from gameright.core.contract import Reporter
from gameright.core.generate import _command_schema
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
from skillskit import CORE_ROOT, FLOW_DECLARATION


class FlowBindingRenderTests(unittest.TestCase):
    """Issue #1443: the prove step's language prints in
    the one unconditional form the tree's prove binding
    shapes — under prove-cases the selection text with
    no umbrella branch standing in it, under the
    interim prove-umbrella the composed verdict stated
    as the text's own form — read from the prove step's
    impl in the tree's own design/flow.yaml, so a
    binding change serves the new form with no edit to
    the skill's source."""

    def _ctx_at(self, root, name):
        registry = load_registry()
        command = registry.get("doc", "skills")
        out = Reporter(io.StringIO())
        args = SimpleNamespace(
            name=name, route=None, pack=None, root=str(root))
        return Context(command, args, out, registry), out

    def _declaration(self, impl):
        return FLOW_DECLARATION.format(
            gather="true", understand="true").replace(
            "impl: prove-cases", f"impl: {impl}")

    def _tree(self, impl="prove-cases"):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        folder = root / "design"
        folder.mkdir()
        (folder / "flow.yaml").write_text(
            self._declaration(impl), encoding="utf-8")
        return root

    def test_cases_binding_serves_the_selection_form(self):
        ctx, out = self._ctx_at(self._tree(), "flow-prove")
        status, fields = skills_mod.skills(ctx)
        self.assertEqual(status, "PASS")
        body = "\n".join(out.buffered)
        self.assertIn("2. Selection is the command's", body)
        self.assertIn("baseline capture over every live case", body)
        self.assertIn("3. Read the verdicts artefact whole", body)
        self.assertNotIn("prove umbrella", body)
        self.assertNotIn("landing check", body)
        self.assertNotIn("gameright-setting", body)
        self.assertEqual(
            fields["settings"],
            "flow_prove_binding prove_cases (recorded)")

    def test_umbrella_binding_serves_the_composed_verdict_form(self):
        ctx, out = self._ctx_at(
            self._tree("prove-umbrella"), "flow-prove")
        status, fields = skills_mod.skills(ctx)
        self.assertEqual(status, "PASS")
        body = "\n".join(out.buffered)
        self.assertIn(
            "2. The command runs the prove umbrella "
            "over the working tree", body)
        self.assertIn(
            "composes its verdict with the landing check", body)
        self.assertIn("3. Read the verdicts artefact whole", body)
        self.assertNotIn("Selection is the command's", body)
        self.assertNotIn("baseline capture", body)
        self.assertNotIn(
            "Under the interim prove-umbrella binding", body)
        self.assertNotIn("gameright-setting", body)
        self.assertEqual(
            fields["settings"],
            "flow_prove_binding prove_umbrella (recorded)")

    def test_a_binding_change_serves_the_new_form(self):
        root = self._tree()
        ctx, out = self._ctx_at(root, "flow-prove")
        status, _fields = skills_mod.skills(ctx)
        self.assertEqual(status, "PASS")
        self.assertIn(
            "Selection is the command's", "\n".join(out.buffered))
        (root / "design" / "flow.yaml").write_text(
            self._declaration("prove-umbrella"), encoding="utf-8")
        ctx, out = self._ctx_at(root, "flow-prove")
        status, fields = skills_mod.skills(ctx)
        self.assertEqual(status, "PASS")
        body = "\n".join(out.buffered)
        self.assertIn("runs the prove umbrella", body)
        self.assertNotIn("Selection is the command's", body)
        self.assertEqual(
            fields["settings"],
            "flow_prove_binding prove_umbrella (recorded)")


class OptionalPositionalTests(unittest.TestCase):
    def test_the_skills_positional_parses_bare_and_named(self):
        parser = build_parser(load_registry())
        args = parser.parse_args(["doc", "skills"])
        self.assertIsNone(args.name)
        args = parser.parse_args(["doc", "skills", "oversized-files"])
        self.assertEqual(args.name, "oversized-files")

    def test_a_required_positional_still_refuses_omission(self):
        parser = build_parser(load_registry())
        with self.assertRaises(SystemExit) as caught:
            parser.parse_args(["doc", "changelog"])
        self.assertEqual(caught.exception.code, 2)

    def test_the_mcp_schema_marks_only_the_optional_positional_optional(self):
        registry = load_registry()
        skills_schema = _command_schema(registry.get("doc", "skills"))
        self.assertNotIn("name", skills_schema.get("required", []))
        changelog_schema = _command_schema(registry.get("doc", "changelog"))
        self.assertIn("action", changelog_schema.get("required", []))

    def test_optional_is_refused_off_a_single_positional(self):
        with self.assertRaises(ValueError):
            Arg("x", kind="option", optional=True)
        with self.assertRaises(ValueError):
            Arg("x", kind="positional", many=True, optional=True)


class PackagingTests(unittest.TestCase):
    def test_the_skills_stand_inside_the_built_core_wheel(self):
        with tempfile.TemporaryDirectory() as tmp:
            out_dir = Path(tmp)
            proc = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "pip",
                    "wheel",
                    str(CORE_ROOT),
                    "--no-deps",
                    "-w",
                    str(out_dir),
                ],
                capture_output=True,
                text=True,
                timeout=300,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr[-2000:])
            wheels = list(out_dir.glob("gameright_core-*.whl"))
            self.assertEqual(len(wheels), 1)
            with zipfile.ZipFile(wheels[0]) as zf:
                names = zf.namelist()
            for skill in load_skills():
                entry = f"gameright/core/data/skills/{skill.name}.md"
                self.assertIn(entry, names)
            for name, route in load_variants():
                entry = f"gameright/core/data/skills/{name}.{route}.md"
                self.assertIn(entry, names)


if __name__ == "__main__":
    unittest.main()
