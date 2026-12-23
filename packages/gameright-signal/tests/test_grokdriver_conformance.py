"""The Grok Build driver's conformance leg (GR #1851):
the driver's every output form driven through the
domain serve's routing against the final schema, each
form landing or standing in the check's named
remainder set.

**The standing fact this check guards.** The driver
(`gameright.signal.grokdriver`) runs nowhere in the
live system: no runner, unit, or charge in the
deployment wires it, on either consumption path — the
fact GR #1763's accounting and GR #1769's landing
record both state, and the drift audit on GR #1742's
face verified by reading the deployment whole. The
check exists so that the day the wiring is stood up —
in the Surface Monitor's domain form, whenever that
build comes — the comparison has already been made
and kept current, rather than discovered by the
silence: on the Adapter path a poll that runs clean
and lands nothing, on the Monitor path a half-landing
that reads as health.

**The classification, as the audit found it.**
`worker.started` and `worker.finished` land — every
field the final writer reads stands in the Monitor's
form. Three forms have no home in the final schemas
and stand as this check's remainder set, no more and
no fewer: `worker.activity` and `worker.screen`,
answered `unmapped` by the domain serve's routing
(the journal-only data, named as the cut's remainder
on GR #1769's face), and `surface.record`, for which
the routing holds no branch at all — its append
target is a journal the domain composition does not
open (GR #1813).

The leg fails, named, when any of these move: a
landing form loses its home, a remainder gains one,
a form the classification does not name appears, or
a classified form stops deriving at all. The teeth
specimens below prove each failure form against
stub routings, so the check's teeth are shown, not
asserted.
"""

from __future__ import annotations

import os
import tempfile
import threading
import unittest
from pathlib import Path

from gameright.signal import publish
from gameright.signal.domainwrite import DomainWriter
from gameright.signal.envelope import make_event
from gameright.signal.grokdriver import GrokBuildDriver
from gameright.signal.surfaceadapter import adapter_for
from gameright.signal.surfacemonitor import SurfaceMonitor

from test_grokdriver import (  # noqa: E402
    CHILD, PARENT, T0, grok_iso, tool_call, write_meta, write_session,
)

DSN_ENV = "GAMERIGHT_TEST_POSTGRES_DSN"

#: The forms the final writer lands, read back from
#: the domain tables by this leg.
LANDING = {"worker.started", "worker.finished"}

#: The check's named remainder set: the forms the
#: audit found homeless in the final schemas, exactly
#: these, no more and no fewer.
REMAINDERS = {"worker.activity", "worker.screen", "surface.record"}


class RoutingSink:
    """A journal-shaped sink that is not a journal:
    every event the Monitor or the Adapter appends is
    routed through the domain serve, and the routing's
    answer recorded by type — (writes, unmapped) per
    event, in arrival order."""

    def __init__(self, serve):
        self.serve = serve
        self.outcomes: dict[str, list[tuple[list, list]]] = {}

    def append(self, event):
        writes, unmapped = self.serve.route_event(event.to_dict())
        self.outcomes.setdefault(event.type, []).append(
            (writes, unmapped))


def conformance_verdict(outcomes) -> list[str]:
    """The check's judgment over one run's routing
    outcomes, as a list of named problems — empty is
    conforming. Every form the two paths derived is
    judged against the classification: a landing form
    must have landed on every event, a remainder must
    stand unmapped on every event, an unnamed form is
    a problem in itself, and a classified form that
    derived nothing is a problem — the check does not
    pass vacuously over a form that went missing."""
    problems: list[str] = []
    for etype in sorted(set(outcomes) | LANDING | REMAINDERS):
        seen = outcomes.get(etype)
        if etype not in LANDING and etype not in REMAINDERS:
            problems.append(
                f"{etype}: a form the classification does not "
                "name derived, with no home judged for it")
            continue
        if not seen:
            problems.append(
                f"{etype}: a classified form derived nothing "
                "in this run — the check does not pass over "
                "a missing form")
            continue
        for writes, unmapped in seen:
            if etype in LANDING and (not writes or unmapped):
                problems.append(
                    f"{etype}: a landing form did not land "
                    f"(writes={writes}, unmapped={unmapped})")
            if etype in REMAINDERS and (writes or unmapped != [etype]):
                problems.append(
                    f"{etype}: a remainder form no longer "
                    f"stands homeless (writes={writes}, "
                    f"unmapped={unmapped})")
    return problems


def _domain_serve(db):
    """The domain serve's routing over the real writer,
    in the domain serve suite's bare form: route_event
    is the routing, and it is the routing this leg
    drives — no HTTP stands in its path."""
    serve = object.__new__(publish.DomainServe)
    serve._write_lock = threading.Lock()
    serve._writer = DomainWriter(db)
    serve.document_fetcher = None
    return serve


@unittest.skipUnless(os.environ.get(DSN_ENV),
                     f"{DSN_ENV} is not set — no Postgres server "
                     "stands for this proof")
class GrokDriverConformancePostgresTests(unittest.TestCase):
    """The leg over a real Postgres server, in the
    domain suites' standing form."""

    @classmethod
    def setUpClass(cls):
        try:
            import psycopg
            from psycopg import conninfo
        except ImportError:
            raise unittest.SkipTest(
                "psycopg is not installed — the postgres extra "
                "is the cure")
        dsn = os.environ[DSN_ENV]
        try:
            maint = psycopg.connect(dsn, connect_timeout=5,
                                    autocommit=True)
        except Exception as exc:
            raise unittest.SkipTest(
                f"the named Postgres server does not answer: {exc}")
        import uuid

        cls._scratch = f"gr_conformance_test_{uuid.uuid4().hex[:12]}"
        create = psycopg.sql.SQL("CREATE DATABASE {}")
        maint.execute(create.format(psycopg.sql.Identifier(cls._scratch)))
        maint.close()
        cls._maint_dsn = dsn
        cls.dsn = conninfo.make_conninfo(dsn, dbname=cls._scratch)

    @classmethod
    def tearDownClass(cls):
        import psycopg

        maint = psycopg.connect(cls._maint_dsn, connect_timeout=5,
                                autocommit=True)
        maint.execute(
            "SELECT pg_terminate_backend(pid) FROM pg_stat_activity"
            " WHERE datname = %s", (cls._scratch,))
        drop = psycopg.sql.SQL("DROP DATABASE IF EXISTS {}")
        maint.execute(drop.format(psycopg.sql.Identifier(cls._scratch)))
        maint.close()

    def setUp(self):
        import psycopg

        from gameright.signal import domainread, domainschema

        self.db = psycopg.connect(self.dsn)
        self.db.execute("DROP SCHEMA public CASCADE")
        self.db.execute("CREATE SCHEMA public")
        self.db.commit()
        domainschema.apply_schema(self.db)
        domainread.apply_read_layer(self.db)
        self.tmp = tempfile.TemporaryDirectory()
        self.store = Path(self.tmp.name) / "sessions"
        self.parent_dir = write_session(
            self.store, "Repo", PARENT, T0, updates=[])

    def tearDown(self):
        self.db.close()
        self.tmp.cleanup()

    def _spawn_child(self):
        write_session(self.store, "Repo-7", CHILD, T0 + 61, updates=[
            tool_call("call-1", "run_terminal_command",
                      {"command": "git status --short"}, T0 + 62),
            tool_call("call-2", "read_file",
                      {"target_file": "docs/x.md"}, T0 + 63),
        ])
        return write_meta(
            self.parent_dir, CHILD,
            prompt="TASK: Fix the widget — a small cure\n\nThe brief.",
            started=T0 + 60, status="running", completed=None)

    def _run_both_paths(self, sink):
        """The Monitor path whole — baseline, spawn,
        completion — then the Adapter path over the
        same store, every derived event routed."""
        monitor = SurfaceMonitor(GrokBuildDriver(self.store),
                                 sink=sink)
        monitor.poll(T0 + 10)  # the baseline: silent
        meta_path = self._spawn_child()
        monitor.poll(T0 + 120)
        import json

        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        meta["status"] = "completed"
        meta["completed_at"] = grok_iso(T0 + 590)
        meta_path.write_text(json.dumps(meta), encoding="utf-8")
        monitor.poll(T0 + 700)
        app = adapter_for("grok-build", root=str(self.store),
                          journal=sink)
        app.poll(T0 + 700)

    def test_every_form_lands_or_stands_in_the_remainder_set(self):
        sink = RoutingSink(_domain_serve(self.db))
        self._run_both_paths(sink)
        self.assertEqual(conformance_verdict(sink.outcomes), [])
        # The landing forms' rows, read back from the
        # domain tables: the child's row stands, opened
        # by the derived start and closed by the
        # derived finish.
        row = self.db.execute(
            "SELECT standing FROM workers WHERE name = %s",
            (CHILD,)).fetchone()
        self.assertIsNotNone(row)
        self.assertEqual(row[0], "finished")
        # The remainder forms wrote nothing anywhere:
        # no table holds an activity, a screen, or a
        # surface record — the child's row and its
        # parent's are the run's whole footprint in
        # the workers table.
        names = {r[0] for r in self.db.execute(
            "SELECT name FROM workers").fetchall()}
        self.assertEqual(names, {PARENT, CHILD})


class _StubServe:
    """A routing in the serve's shape, with one
    disposition bent per specimen: the teeth's stage."""

    def __init__(self, bend):
        self.bend = bend

    def route_event(self, event):
        etype = event["type"]
        if etype == self.bend.get("unmap"):
            return [], [etype]
        if etype == self.bend.get("land"):
            return ["worker.stubbed"], []
        if etype in LANDING:
            return ["worker.stubbed"], []
        return [], [etype]


def _full_outcomes(serve) -> dict:
    """Every classified form driven once through a
    routing, in the sink's outcome shape."""
    sink = RoutingSink(serve)
    for etype in sorted(LANDING | REMAINDERS):
        sink.append(make_event(
            etype, occurred_at=T0, observed_at=T0,
            provenance="observed", source_key=f"teeth:{etype}",
            worker=CHILD))
    return sink.outcomes


class ConformanceTeethTests(unittest.TestCase):
    """The check can fail, in each failure form, named:
    a landing form's home removed, a remainder gaining
    a home, and a form the classification does not
    name. Staged over stub routings — the check's
    judgment is the subject, and it is exercised
    against the dispositions it exists to catch."""

    def test_a_landing_form_unmapped_fails_named(self):
        outcomes = _full_outcomes(_StubServe({"unmap": "worker.finished"}))
        problems = conformance_verdict(outcomes)
        self.assertTrue(any("worker.finished" in p for p in problems),
                        problems)

    def test_a_remainder_landing_fails_named(self):
        outcomes = _full_outcomes(_StubServe({"land": "worker.activity"}))
        problems = conformance_verdict(outcomes)
        self.assertTrue(any("worker.activity" in p for p in problems),
                        problems)

    def test_an_unnamed_form_fails_named(self):
        outcomes = _full_outcomes(_StubServe({}))
        outcomes["worker.teleported"] = [([], ["worker.teleported"])]
        problems = conformance_verdict(outcomes)
        self.assertTrue(any("worker.teleported" in p for p in problems),
                        problems)

    def test_the_unbent_routing_conforms(self):
        self.assertEqual(
            conformance_verdict(_full_outcomes(_StubServe({}))), [])


if __name__ == "__main__":
    unittest.main()
