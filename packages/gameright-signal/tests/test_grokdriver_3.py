"""GR #2256: the Grok desk's domain monitor, and its
NOTIFY-driven egress. The root session is the desk.
A child spawned after the baseline lands through the
domain sink. A delivery wake hands the row to the
session and marks it only after the handoff accepts.
"""
from __future__ import annotations

import tempfile
import types
import unittest
from pathlib import Path

from gameright.signal.domainconsume.notices import Notice
from gameright.signal.domainmonitor import (
    DomainSurfaceSink, build_grok_monitor,
)
from gameright.signal.grokdriver import GrokCliDriver
from gameright.signal.grokdriver.egress import (
    GrokCliEgress, DeskWork,
)
from gameright.signal.surfacemonitor import SurfaceMonitor
from grokdriverkit import (
    CHILD, PARENT, T0, write_meta, write_session,
)


class _FakeCursor:
    rowcount = 1


class _FakeDB:
    def __init__(self):
        self.rows = []

    def execute(self, sql, params):
        if "FROM surfaces" in sql:
            return types.SimpleNamespace(fetchone=lambda: (OWN_DESK,))
        self.rows.append(params)
        return _FakeCursor()

    def commit(self):
        pass

    def rollback(self):
        pass


class _Listen:
    autocommit = False


class _Rows:
    def __init__(self, rows, wakes, scope):
        self._rows = rows
        self._wakes = wakes
        self._scope = scope
        self._sql = ""

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def execute(self, sql, params=()):
        self._sql = sql
        return None

    def fetchall(self):
        if "surface_observations" in self._sql:
            return list(self._scope)
        if "standing_wake_entries" in self._sql:
            return list(self._wakes)
        return list(self._rows)


class _Acting:
    def __init__(self, rows, wakes=(), scope=()):
        self.rows = rows
        self.wakes = list(wakes)
        self.scope = list(scope)
        self.executed = []

    def cursor(self, row_factory=None):
        return _Rows(self.rows, self.wakes, self.scope)

    def execute(self, sql, params=()):
        self.executed.append((sql, params))

    def commit(self):
        pass

    def rollback(self):
        pass


AUTHOR = "ViraXVespa"
OWN_DESK = "Grok CLI"


def _delivery(row_id, *, desk=OWN_DESK):
    return {
        "id": row_id, "desk": desk, "kind": "board.claim",
        "summary": "GameRight#2256: the desk's next worker",
        "refs": {"issue_ref": "GameRight#2256"},
    }


def _wake(row_id):
    return {
        "id": row_id, "kind": "outside-pr",
        "subject": "GameRight#2257 opened outside the house",
        "refs": {"pr_ref": "GameRight#2257"},
    }


class GrokMonitorTests(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.store = Path(self.tmp.name) / "sessions"
        self.parent_dir = write_session(
            self.store, "Repo", PARENT, T0, updates=[])
        self.db = _FakeDB()

    def tearDown(self):
        self.tmp.cleanup()

    def test_a_child_after_baseline_lands_for_the_desk(self):
        mon = build_grok_monitor(
            self.db, self.store,
            sub_contacts={PARENT: "Grok CLI"})
        self.assertIsInstance(mon, SurfaceMonitor)
        self.assertIsInstance(mon.driver, GrokCliDriver)
        self.assertEqual(mon.driver.root, self.store)
        self.assertIsInstance(mon.sink, DomainSurfaceSink)
        self.assertEqual(mon.poll(T0 + 10), [])
        self.assertEqual(
            [row for row in self.db.rows if len(row) == 8], [])
        write_session(self.store, "Repo-7", CHILD, T0 + 61, updates=[])
        write_meta(
            self.parent_dir, CHILD,
            prompt="TASK: Fix the widget — a small cure\n\nThe brief.",
            started=T0 + 60, status="running")
        events = mon.poll(T0 + 120)
        started = [e for e in events if e.type == "worker.started"]
        self.assertEqual([e.worker for e in started], [CHILD])
        landed = [row for row in self.db.rows if len(row) == 8]
        started_rows = [row for row in landed if row[1] == "started"]
        self.assertEqual(len(started_rows), 1)
        self.assertEqual(started_rows[0][0], CHILD)
        self.assertEqual(started_rows[0][4], "Grok CLI")


class GrokEgressTests(unittest.TestCase):

    def _egress(self, rows, deliver, wakes=(), scope=None,
                route="desk", desk=OWN_DESK):
        if scope is None:
            scope = ({"worker": "grok-child",
                      "issue_ref": "GameRight#2256"},)
        return GrokCliEgress(
            _Listen(), _Acting(rows, wakes, scope),
            desk=desk, purview="Grok CLI", deliver=deliver,
            route=route)

    def test_the_consumer_listens_on_the_domain_and_wake_channels(self):
        self.assertEqual(
            GrokCliEgress.CHANNELS,
            ("gameright_domain", "gameright_wake"))

    def test_a_refused_handoff_leaves_the_row_unmarked(self):
        db_rows = [_delivery(7)]

        def refuse(item):
            raise RuntimeError(f"the session refused {item.id}")

        egress = self._egress(db_rows, refuse)
        with self.assertRaises(RuntimeError):
            egress._act([
                Notice("gameright_domain", {
                    "table": "deliveries", "id": 7,
                    "key": OWN_DESK}),
            ], [])
        self.assertEqual(egress.db.executed, [])

    def test_an_accepted_handoff_marks_the_row(self):
        taken = []
        egress = self._egress([_delivery(7), _delivery(8)], taken.append)
        result = egress._act([
            Notice("gameright_domain", {
                "table": "deliveries", "id": 7, "key": OWN_DESK}),
        ], [])
        self.assertEqual([item.id for item in result.handed], [7, 8])
        self.assertTrue(all(isinstance(item, DeskWork)
                            for item in result.handed))
        self.assertEqual(taken[0].summary,
                         "GameRight#2256: the desk's next worker")
        self.assertEqual(taken[0].refs["issue_ref"], "GameRight#2256")
        self.assertEqual(
            [params for _sql, params in egress.db.executed],
            [(7,), (8,)])
        for sql, _params in egress.db.executed:
            self.assertIn("delivered_at", sql)

    def test_no_handoff_leaves_the_row_standing(self):
        egress = self._egress([_delivery(7)], None)
        result = egress._act([
            Notice("gameright_domain", {
                "table": "deliveries", "id": 7, "key": OWN_DESK}),
        ], [])
        self.assertEqual(result.handed, [])
        self.assertEqual(egress.db.executed, [])

    def test_an_exception_wake_is_handed_and_not_marked(self):
        taken = []
        egress = self._egress(
            [], taken.append, wakes=[_wake(415)],
            scope=({"worker": "grok-child",
                    "issue_ref": "GameRight#2257"},),
            route="exception")
        notice = Notice("gameright_wake", {"id": 415, "key": "outside"})
        result = egress._act([notice], [])
        self.assertEqual([item.id for item in result.handed], [415])
        self.assertEqual(result.handed[0].table, "wake_entries")
        self.assertEqual(result.handed[0].desk, OWN_DESK)
        self.assertEqual(taken[0].refs["pr_ref"], "GameRight#2257")
        self.assertEqual(egress.db.executed, [])
        again = egress._act([notice], [])
        self.assertEqual(again.handed, [])

    def test_a_row_outside_the_surface_purview_is_not_handed(self):
        taken = []
        scope = ({"worker": "grok-child",
                  "issue_ref": "GameRight#1"},)
        egress = self._egress(
            [_delivery(7)], taken.append, wakes=[_wake(415)],
            scope=scope, route="exception")
        result = egress._act([
            Notice("gameright_wake", {"id": 415, "key": "outside"}),
        ], [])
        self.assertEqual(result.handed, [])
        self.assertEqual(taken, [])
        self.assertEqual(egress.db.executed, [])

    def test_the_owner_and_the_router_are_not_desks(self):
        for name in (AUTHOR, "main", "Muse"):
            with self.assertRaises(ValueError):
                self._egress([], None, desk=name)

    def test_a_desk_delivery_is_handed_without_a_purview_gate(self):
        taken = []
        egress = self._egress(
            [_delivery(7)], taken.append,
            scope=({"worker": "grok-child",
                    "issue_ref": "GameRight#1"},))
        result = egress._act([
            Notice("gameright_domain", {
                "table": "deliveries", "id": 7,
                "key": OWN_DESK}),
        ], [])
        self.assertEqual([item.id for item in result.handed], [7])
        self.assertEqual(taken[0].desk, OWN_DESK)


if __name__ == "__main__":
    unittest.main()
