"""Per-surface protocol configuration (issue #2049): the
derivation — a surface's configured protocol set computed
from its declared setup (boot.paths, requires,
surface_config) — and the defects the machinery names
when the hand-kept boot read set (boot_max) disagrees
with the derivation, or a surface carries configuration
with no declared set. The read's pin stands at the end:
``doc routes`` serves the derived sets.
"""
import io
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.core import agentroutes as routes_mod
from gameright.core.contract import Reporter
from gameright.core.found import parse_routes
from gameright.core.registry import Context, load_registry
from gameright.core.surfaceconfig import (
    configured_protocol_sets,
    surface_configuration_problems,
)

DECLARED = """\
boot:
  owner: Test Owner
  agents: AGENTS.md
  paths:
    default: CONVENTIONS.md
    local: protocol/surface-local.md
    cloud: protocol/surface-cloud.md
requires:
  default: [protocol/worker.md, protocol/slice-cycle.md]
  local: [protocol/worker.md, protocol/slice-cycle.md, protocol/handoff.md]
  cloud: [protocol/worker.md, protocol/slice-cycle.md]
surface_config:
  local:
    size_enforcement: false
  cloud:
    size_enforcement: true
  maintenance:
    size_enforcement: true
    inherits: cloud
boot_max:
  default: [AGENTS.md, CONVENTIONS.md, protocol/worker.md, protocol/slice-cycle.md]
  local: [AGENTS.md, protocol/surface-local.md, protocol/worker.md, protocol/slice-cycle.md, protocol/handoff.md]
  cloud: [AGENTS.md, protocol/surface-cloud.md, protocol/worker.md, protocol/slice-cycle.md]
"""


def _data(text=DECLARED):
    return parse_routes(text)


class DerivationTests(unittest.TestCase):
    def test_the_set_is_agents_path_then_requires_in_boot_order(self):
        sets = configured_protocol_sets(_data())
        self.assertEqual(
            sets["local"],
            [
                "AGENTS.md",
                "protocol/surface-local.md",
                "protocol/worker.md",
                "protocol/slice-cycle.md",
                "protocol/handoff.md",
            ],
        )
        self.assertEqual(
            sets["default"],
            [
                "AGENTS.md",
                "CONVENTIONS.md",
                "protocol/worker.md",
                "protocol/slice-cycle.md",
            ],
        )

    def test_an_instance_derives_the_set_it_inherits(self):
        sets = configured_protocol_sets(_data())
        self.assertEqual(sets["maintenance"], sets["cloud"])
        self.assertIsNot(sets["maintenance"], sets["cloud"])

    def test_a_duplicate_selection_stands_once(self):
        text = DECLARED.replace(
            "cloud: [protocol/worker.md, protocol/slice-cycle.md]",
            "cloud: [protocol/worker.md, protocol/surface-cloud.md, protocol/worker.md]",
        )
        sets = configured_protocol_sets(_data(text))
        self.assertEqual(
            sets["cloud"],
            [
                "AGENTS.md",
                "protocol/surface-cloud.md",
                "protocol/worker.md",
            ],
        )

    def test_no_declaration_derives_nothing_and_names_nothing(self):
        self.assertEqual(configured_protocol_sets({}), {})
        self.assertEqual(surface_configuration_problems({}), [])
        self.assertEqual(surface_configuration_problems(parse_routes("")), [])


class ProblemTests(unittest.TestCase):
    def test_agreement_with_boot_max_names_no_problem(self):
        self.assertEqual(surface_configuration_problems(_data()), [])

    def test_a_boot_doc_the_setup_does_not_select_is_named(self):
        text = DECLARED.replace(
            "cloud: [AGENTS.md, protocol/surface-cloud.md, protocol/worker.md, protocol/slice-cycle.md]",
            "cloud: [AGENTS.md, protocol/surface-cloud.md, protocol/worker.md, protocol/slice-cycle.md, protocol/pc-offload.md]",
        )
        problems = surface_configuration_problems(_data(text))
        self.assertEqual(len(problems), 1)
        self.assertIn("boot_max loads protocol/pc-offload.md", problems[0])
        self.assertIn("cloud", problems[0])
        self.assertIn("does not select", problems[0])

    def test_a_selected_doc_the_boot_set_omits_is_named(self):
        text = DECLARED.replace(
            "local: [AGENTS.md, protocol/surface-local.md, protocol/worker.md, protocol/slice-cycle.md, protocol/handoff.md]",
            "local: [AGENTS.md, protocol/surface-local.md, protocol/worker.md, protocol/slice-cycle.md]",
        )
        problems = surface_configuration_problems(_data(text))
        self.assertEqual(len(problems), 1)
        self.assertIn("selects protocol/handoff.md", problems[0])
        self.assertIn("omits it", problems[0])

    def test_a_requires_set_with_no_boot_path_is_named(self):
        text = DECLARED.replace(
            "  cloud: [protocol/worker.md, protocol/slice-cycle.md]\n",
            "  cloud: [protocol/worker.md, protocol/slice-cycle.md]\n"
            "  tablet: [protocol/worker.md]\n",
        )
        problems = surface_configuration_problems(_data(text))
        self.assertEqual(len(problems), 1)
        self.assertIn("tablet declares a requires set", problems[0])
        self.assertIn("not declared", problems[0])

    def test_settings_with_no_declared_set_are_named(self):
        text = DECLARED.replace("    inherits: cloud\n", "")
        problems = surface_configuration_problems(_data(text))
        self.assertEqual(len(problems), 1)
        self.assertIn("maintenance carries surface_config settings", problems[0])
        self.assertIn("declared nowhere", problems[0])

    def test_an_inheritance_naming_no_boot_path_is_named(self):
        text = DECLARED.replace("inherits: cloud", "inherits: nowhere")
        problems = surface_configuration_problems(_data(text))
        self.assertEqual(len(problems), 1)
        self.assertIn("maintenance inherits 'nowhere'", problems[0])


class ReadTests(unittest.TestCase):
    def test_doc_routes_serves_the_derived_sets(self):
        tmp = tempfile.TemporaryDirectory()
        root = Path(tmp.name)
        (root / "design").mkdir()
        (root / "design" / "routes.yaml").write_text(DECLARED, encoding="utf-8")
        registry = load_registry()
        out = Reporter(io.StringIO())
        args = SimpleNamespace(
            root=str(root), reach="", code="", execution="", persistence=""
        )
        ctx = Context(registry.get("doc", "routes"), args, out, registry)
        with tmp:
            status, fields = routes_mod.routes(ctx)
        body = "\n".join(out.buffered)
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["protocol_sets"], 4)
        self.assertIn("Configured protocol sets", body)
        self.assertIn("maintenance (inherits cloud)", body)
        self.assertIn("protocol/handoff.md", body)


if __name__ == "__main__":
    unittest.main()
