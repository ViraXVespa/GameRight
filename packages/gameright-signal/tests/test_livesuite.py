"""The live suite's own specimens (GR #3028): the pure
forms — the leg registry's completeness against the
scenario's order, the channel census composed from both
schemas' records, the repro's mechanically written body
carrying the required command line, and the queue leg's
role derivation from the standing declaration's rows.
The legs themselves are live acts; they prove on the
live layer, in the suite's own runs, not here.
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal.livesuite import reads, runner
from gameright.signal.livesuite.legs import Leg


class _Cursor:
    def __init__(self, rows):
        self._rows = rows

    def fetchall(self):
        return self._rows

    def fetchone(self):
        return self._rows[0] if self._rows else None


class _Db:
    """A read connection's shape over canned rows, keyed
    by a marker in the query text."""

    def __init__(self, answers):
        self.answers = answers

    def execute(self, query, params=()):
        for marker, rows in self.answers:
            if marker in query:
                return _Cursor(rows)
        return _Cursor([])


class LegRegistryTests(unittest.TestCase):
    def test_every_ordered_leg_stands_registered(self):
        for name in runner.LEG_ORDER:
            self.assertIn(name, runner._LEGS)

    def test_cleanup_closes_the_order(self):
        self.assertEqual(runner.LEG_ORDER[-1], "cleanup")
        self.assertEqual(runner.LEG_ORDER[0], "surface")


class CensusTests(unittest.TestCase):
    def test_census_composes_both_schemas(self):
        db = _Db([
            ("FROM public.notices", [("gameright_domain", 10),
                                     ("gameright_wake", 2)]),
            ("FROM design.notices", [("gameright_design", 4)]),
        ])
        census = reads.channel_census(db)
        self.assertEqual(census, {"gameright_domain": 10,
                                  "gameright_wake": 2,
                                  "gameright_design": 4})


class ReproTests(unittest.TestCase):
    def test_repro_carries_the_required_command_line(self):
        run = runner.Run.__new__(runner.Run)
        run.run_id = "20270101-120000"
        run.deployment = "/deployment"
        leg = Leg("relay", "gameright_relay")
        leg.lines.append("the ask fired no relay notice")
        leg.verdict(False, "the ask fired no relay notice in"
                           " the record")
        body = runner.repro_body(run, leg)
        self.assertIn("gameright signal suite run --legs relay"
                      " --deployment /deployment", body)
        self.assertIn("the ask fired no relay notice", body)
        self.assertIn("GR #3028", body)


class RoleDerivationTests(unittest.TestCase):
    def test_routing_roles_stand_in_step_order(self):
        db = _Db([
            ("routes_worktree_routing_steps",
             [("gather", 0), ("uip", 1), ("document", 4)]),
        ])
        self.assertEqual(
            reads.routing_roles(db, "gather-uip-document"),
            ["gather", "uip", "document"])

    def test_role_units_group_by_role(self):
        db = _Db([
            ("routes_worktree_role_units",
             [("gather", "G"), ("uip", "I"), ("uip", "P"),
              ("uip", "U")]),
        ])
        roles = reads.role_units(db)
        self.assertEqual(roles["gather"], ["G"])
        self.assertEqual(sorted(roles["uip"]), ["I", "P", "U"])


if __name__ == "__main__":
    unittest.main()
