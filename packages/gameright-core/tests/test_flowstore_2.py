from flowstorekit import *  # noqa: F401,F403
import io
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from gameright.core import definitions, flowcheck, skills as skills_mod
from gameright.core.contract import Reporter
from gameright.core.flowcheck import (
    language_ref,
    parse_declaration,
    parse_experiment,
    read_flow,
)
from gameright.core.registry import Context, Registry
from gameright.core.skills import SkillError, load_skills, parse_skill
from flowstorekit import SHIPPED, SKILLS_DIR, read, write_tree


class ExperimentHandlerTests(unittest.TestCase):
    def run_handler(self, handler, root: Path, experiment: str = ""):
        registry = Registry()
        definitions.register(registry)
        name = "steps" if handler is flowcheck.flow_steps else "check"
        out = Reporter(io.StringIO())
        args = SimpleNamespace(root=str(root), config="", experiment=experiment)
        ctx = Context(registry.get("flow", name), args, out, registry)
        status, fields = handler(ctx)
        return status, fields, "\n".join(out.buffered)

    def test_the_handler_reads_a_descriptor_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), SHIPPED)
            descriptor = Path(tmp) / "arm.yaml"
            descriptor.write_text(
                "variants:\n  understand: terse\n", encoding="utf-8"
            )
            status, fields, out = self.run_handler(
                flowcheck.flow_check, root, experiment=str(descriptor)
            )
        self.assertEqual(status, "PASS", out)
        self.assertEqual(fields["variants"], 1)
        self.assertIn("flow-understand-terse", out)

    def test_the_steps_view_names_the_selections(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), SHIPPED)
            descriptor = Path(tmp) / "arm.yaml"
            descriptor.write_text(
                "variants:\n  understand: terse\n", encoding="utf-8"
            )
            status, _fields, out = self.run_handler(
                flowcheck.flow_steps, root, experiment=str(descriptor)
            )
        self.assertEqual(status, "INFO", out)
        self.assertIn("experiment:", out)
        self.assertIn("flow-understand-terse", out)

    def test_a_malformed_descriptor_refuses_before_the_read(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), SHIPPED)
            descriptor = Path(tmp) / "arm.yaml"
            descriptor.write_text("bogus: 1\n", encoding="utf-8")
            status, fields, out = self.run_handler(
                flowcheck.flow_check, root, experiment=str(descriptor)
            )
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["error"], "defective-experiment")
        self.assertIn("unknown key 'bogus'", out)

    def test_an_unreadable_descriptor_refuses(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), SHIPPED)
            status, fields, _out = self.run_handler(
                flowcheck.flow_check, root,
                experiment=str(Path(tmp) / "missing.yaml"),
            )
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["error"], "defective-experiment")


class WordingOnlyTests(unittest.TestCase):
    def contract_of(self, text: str):
        steps, problems, _seeds = parse_declaration(text)
        self.assertEqual(problems, [])
        return [
            (
                step["name"], step["kind"], step["impl"], step["owner"],
                step["needs"], step["produces"], step["enabled"],
            )
            for step in steps
        ]

    def test_a_variant_changes_wording_only(self):
        variant_text = SHIPPED.replace(
            "    language: flow-understand\n",
            "    language: flow-understand\n    variant: terse\n",
        )
        self.assertEqual(self.contract_of(SHIPPED), self.contract_of(variant_text))
        shipped_steps, _p, _s = parse_declaration(SHIPPED)
        variant_steps, _p, _s = parse_declaration(variant_text)
        self.assertNotEqual(
            language_ref(shipped_steps[1]), language_ref(variant_steps[1])
        )

    def test_the_plan_is_identical_but_for_the_language_ref(self):
        variant_text = SHIPPED.replace(
            "    language: flow-understand\n",
            "    language: flow-understand\n    variant: terse\n",
        )
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), SHIPPED)
            _f, shipped = read(root)
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), variant_text)
            _f, varied = read(root)
        for left, right in zip(shipped["plan"], varied["plan"]):
            self.assertEqual(left["sources"], right["sources"])
            self.assertEqual(
                left["step"]["needs"], right["step"]["needs"]
            )
            self.assertEqual(
                left["step"]["produces"], right["step"]["produces"]
            )

    def test_contract_text_in_a_language_file_moves_nothing(self):
        # A tree-side language file whose body is full of
        # contract-shaped text: the declaration's contract
        # stands exactly as declared — the read never takes
        # needs/produces from a language file.
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), SHIPPED)
            planted = root / "design" / "flow-understand.md"
            planted.write_text(
                "# Understand\n\nneeds: [verdicts]\nproduces: [packet]\n"
                "kind: command\n",
                encoding="utf-8",
            )
            found, detail = read(root)
        self.assertEqual(found.status, "PASS", found.lines)
        understand = next(
            step for step in detail["steps"] if step["name"] == "understand"
        )
        self.assertEqual(understand["kind"], "agent")
        self.assertEqual(understand["needs"], ("packet", "task"))
        self.assertEqual(understand["produces"], ("approach",))


class FormatDisciplineTests(unittest.TestCase):
    def test_a_breaching_step_language_is_refused_by_the_store(self):
        text = (SKILLS_DIR / "flow-understand.md").read_text(encoding="utf-8")
        with self.assertRaises(SkillError):
            parse_skill(text.replace("Summary:", "Sum:"), "flow-understand")
        with self.assertRaises(SkillError):
            parse_skill(text + ("\n" * 40), "flow-understand")
        with self.assertRaises(SkillError):
            parse_skill(text, "flow-other")

    def test_the_step_languages_print_whole_through_doc_skills(self):
        from gameright.core.registry import load_registry

        full = load_registry()
        command = full.get("doc", "skills")
        out = Reporter(io.StringIO())
        ctx = Context(
            command, SimpleNamespace(name="flow-understand"), out, full
        )
        status, fields = skills_mod.skills(ctx)
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["version"], 4)
        self.assertIn("Summary:", "\n".join(out.buffered))


if __name__ == "__main__":
    unittest.main()
