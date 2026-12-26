from __future__ import annotations
from commandcoveragekit import *  # noqa: F401,F403
import unittest
from commandcoveragekit import NAMED_REASONS, build_map, render_map


class CommandCoverageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.map = build_map()

    def test_every_command_is_named_in_the_combined_suites(self):
        unnamed = [cid for cid, refs in self.map.items() if not refs["suite"] and not refs["guard"]]
        self.assertEqual(
            unnamed,
            [],
            "commands no test names anywhere (see the map in this module): "
            + ", ".join(unnamed),
        )

    def test_every_command_is_suite_referenced_or_carries_a_named_reason(self):
        bare = [
            cid
            for cid, refs in self.map.items()
            if not refs["suite"] and cid not in NAMED_REASONS
        ]
        self.assertEqual(
            bare,
            [],
            "guard-only commands with neither a suite reference nor a "
            "named reason in NAMED_REASONS: " + ", ".join(bare),
        )

    def test_named_reasons_are_current(self):
        problems = []
        for cid, reason in NAMED_REASONS.items():
            if cid not in self.map:
                problems.append(f"{cid}: no such command in the registry")
            elif self.map[cid]["suite"]:
                problems.append(
                    f"{cid}: now suite-referenced ({', '.join(self.map[cid]['suite'])}); "
                    "remove the stale reason"
                )
            if not reason.strip():
                problems.append(f"{cid}: the reason is empty")
        self.assertEqual(problems, [], "\n".join(problems))


if __name__ == "__main__":
    print(render_map(build_map()))
    unittest.main()
