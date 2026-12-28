"""The boot check's surface-configuration leg (issue #2049):
prove load-graph judges each surface's hand-kept boot read
set against the protocol set its declared setup derives,
through gameright.core.surfaceconfig. The derivation's own
pins live in gameright-core's test_surfaceconfig.py; this
file pins the wiring — the check the boot check calls, over
parsed routes data.
"""
import unittest

from gameright.core.found import parse_routes
from gameright.prove.bootcheck import check_surface_configuration

AGREEING = """\
boot:
  agents: AGENTS.md
  paths:
    cloud: protocol/surface-cloud.md
requires:
  cloud: [protocol/worker.md]
boot_max:
  cloud: [AGENTS.md, protocol/surface-cloud.md, protocol/worker.md]
"""


class SurfaceConfigurationCheckTests(unittest.TestCase):
    def test_an_agreeing_tree_reads_clean(self):
        data = parse_routes(AGREEING)
        self.assertEqual(check_surface_configuration(None, data), [])

    def test_a_disagreeing_tree_is_named_by_the_boot_check(self):
        data = parse_routes(
            AGREEING.replace(
                "cloud: [AGENTS.md, protocol/surface-cloud.md, protocol/worker.md]",
                "cloud: [AGENTS.md, protocol/surface-cloud.md, protocol/worker.md, protocol/handoff.md]",
            )
        )
        problems = check_surface_configuration(None, data)
        self.assertEqual(len(problems), 1)
        self.assertIn("boot_max loads protocol/handoff.md", problems[0])

    def test_a_tree_declaring_nothing_reads_clean(self):
        self.assertEqual(check_surface_configuration(None, {}), [])


if __name__ == "__main__":
    unittest.main()
