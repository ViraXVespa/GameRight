from flowcheckkit import *  # noqa: F401,F403
import io
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from gameright.core import definitions, flowcheck, mcp
from gameright.core.contract import Reporter
from gameright.core.flowcheck import parse_declaration, read_flow
from gameright.core.registry import Context, Registry, load_registry
from flowcheckkit import BUNDLED, NOW, SHIPPED, read, write_tree


class PlanTextFormTests(unittest.TestCase):
    """Issue #1442: the assembled plan names the texts the
    declaration's toggle combination serves — for a step
    whose bundled language the flow toggles govern, the
    plan line carries the form the combination serves,
    read from the declaration itself."""

    def check(self, gather="", understand=""):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        design = root / "design"
        design.mkdir(parents=True)
        (design / "flow.yaml").write_text(
            BUNDLED.format(gather=gather, understand=understand),
            encoding="utf-8")
        return read_flow(design / "flow.yaml", root, NOW)

    def line_for(self, found, step):
        return next(
            line for line in found.lines
            if line.strip().startswith(f"{step} —"))

    def test_gather_off_names_the_gather_off_form(self):
        found, _detail = self.check(gather="    enabled: false\n")
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertIn(
            "text served: its gather-off form",
            self.line_for(found, "understand"))
        self.assertIn(
            "text served: its understand-on form",
            self.line_for(found, "implement"))

    def test_gather_on_names_the_gather_on_form(self):
        found, _detail = self.check()
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertIn(
            "text served: its gather-on form",
            self.line_for(found, "understand"))

    def test_understand_off_names_the_understand_off_form(self):
        found, _detail = self.check(understand="    enabled: false\n")
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertIn(
            "text served: its understand-off form",
            self.line_for(found, "implement"))

    def test_a_tree_carried_language_names_no_form(self):
        # The SHIPPED fixture's languages stand in the
        # tree's own design home: the tree's own text,
        # served as written — no combination form stands
        # to name.
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = write_tree(Path(tmp.name), SHIPPED)
        found, _detail = read(root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertFalse(
            any("text served" in line for line in found.lines),
            found.lines)

    def check_impl(self, impl):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        design = root / "design"
        design.mkdir(parents=True)
        (design / "flow.yaml").write_text(
            BUNDLED.format(gather="", understand="").replace(
                "impl: prove-cases", f"impl: {impl}"),
            encoding="utf-8")
        return read_flow(design / "flow.yaml", root, NOW)

    def test_cases_binding_names_the_prove_cases_form(self):
        # Issue #1443: the plan names the prove
        # language's form from the declaration's prove
        # binding, as it names the toggles' forms.
        found, _detail = self.check_impl("prove-cases")
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertIn(
            "text served: its prove-cases form",
            self.line_for(found, "prove"))

    def test_umbrella_binding_names_the_prove_umbrella_form(self):
        found, _detail = self.check_impl("prove-umbrella")
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertIn(
            "text served: its prove-umbrella form",
            self.line_for(found, "prove"))


class HandlerTests(unittest.TestCase):
    def run_handler(self, handler, root: Path, config: str = ""):
        registry = Registry()
        definitions.register(registry)
        name = "steps" if handler is flowcheck.flow_steps else "check"
        out = Reporter(io.StringIO())
        args = SimpleNamespace(root=str(root), config=config)
        ctx = Context(registry.get("flow", name), args, out, registry)
        status, fields = handler(ctx)
        return status, fields, "\n".join(out.buffered)

    def test_no_declaration_is_unverified_never_a_pass(self):
        with tempfile.TemporaryDirectory() as tmp:
            status, fields, _out = self.run_handler(flowcheck.flow_check, Path(tmp))
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["state"], "unverified")
        self.assertEqual(fields["error"], "no-declaration")

    def test_handler_reads_the_tree_declaration(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), SHIPPED)
            status, fields, _out = self.run_handler(flowcheck.flow_check, root)
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["state"], "coherent")

    def test_config_names_the_declaration_directly(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), None)
            elsewhere = Path(tmp) / "elsewhere.yaml"
            elsewhere.write_text(SHIPPED, encoding="utf-8")
            status, fields, _out = self.run_handler(
                flowcheck.flow_check, root, config=str(elsewhere)
            )
        self.assertEqual(status, "PASS", fields)

    def test_steps_view_renders_the_pipeline(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), SHIPPED)
            status, fields, out = self.run_handler(flowcheck.flow_steps, root)
        self.assertEqual(status, "INFO")
        self.assertIn("flow steps — 4 declared", out)
        self.assertIn("gather", out)

    def test_steps_view_without_a_declaration_refuses(self):
        with tempfile.TemporaryDirectory() as tmp:
            status, fields, _out = self.run_handler(flowcheck.flow_steps, Path(tmp))
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["state"], "unverified")

    def test_unreadable_declaration_is_unverified(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            design = root / "design"
            design.mkdir()
            (design / "flow.yaml").write_bytes(b"\xff\xfe not utf-8")
            found, _detail = read(root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["state"], "unverified")


if __name__ == "__main__":
    unittest.main()
