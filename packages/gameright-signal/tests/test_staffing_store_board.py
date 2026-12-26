"""The staffing evaluation over the typed store (GR #1565):
the Author's standard (1) as a proof — the evaluation
requires exactly zero GitHub API calls, because every board
fact it reads already flowed through the chain and stands
tabled in the store.

The specimens: the same board state, tabled at the boundary
from the fixture board's records, evaluates to the same
buildable heads as the live fixture read. (The command's
journal-form specimens stood here until GR #2037: the
staffing command's journal door is refused by the dispatch
now, and its form archived with the journal stores.)
"""

from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal.convert import table_boundary  # noqa: E402
from gameright.signal.envelope import make_event  # noqa: E402
from gameright.signal.sources import FixtureGitHub, IssueRecord  # noqa: E402
from gameright.signal.staffing import evaluate, parse_pools  # noqa: E402
from gameright.signal.typedstore import StoreBoard, TypedStore  # noqa: E402

DSN_ENV = "GAMERIGHT_TEST_POSTGRES_DSN"
R = "ViraXVespa/GameRight"
DESK = "GameRight desk"
T0 = 1_000_000.0
POOLS = parse_pools([
    {"name": "GameRight pool", "desk": DESK, "repos": [R], "order": 5},
])


def started(worker: str, at: float):
    return make_event(
        "worker.started", occurred_at=at, observed_at=at, provenance="reported",
        source_key=f"test:{worker}:{at}", ingress="test", sub_contact=DESK,
        worker=worker, summary=f"{worker} started",
    )


def fixture_board() -> FixtureGitHub:
    gh = FixtureGitHub(now=T0)
    for n in (101, 102, 103):
        gh.add_issue(IssueRecord(repo=R, number=n, title=f"buildable {n}",
                                 state="open"))
    # A waiting head and a closed head stand on the board
    # too — neither is buildable, in either reading.
    gh.add_issue(IssueRecord(repo=R, number=104, title="waiting", state="open",
                             labels=("blocked",)))
    gh.add_issue(IssueRecord(repo=R, number=105, title="done", state="closed"))
    return gh


class StoreBoardParityTests(unittest.TestCase):
    """The parity specimens over the typed store's one
    standing form (GR #2037): PostgreSQL, on a scratch
    database the suite's DSN gate names; the class skips
    with the reason named where no server stands, in the
    suite's standing gated form. (The command's journal
    form stood below this class and archived with the
    journal stores — the staffing command's journal door
    is refused by the dispatch now.)"""

    @classmethod
    def setUpClass(cls):
        dsn = os.environ.get(DSN_ENV)
        if not dsn:
            raise unittest.SkipTest(
                f"{DSN_ENV} is not set — no Postgres server "
                "stands for this proof")
        try:
            import psycopg
            from psycopg import conninfo
        except ImportError:
            raise unittest.SkipTest(
                "psycopg is not installed — the postgres "
                "extra is the cure")
        try:
            maint = psycopg.connect(dsn, connect_timeout=5,
                                    autocommit=True)
        except Exception as exc:
            raise unittest.SkipTest(
                f"the named Postgres server does not answer: {exc}")
        import uuid

        cls._scratch = f"gr_staffing_test_{uuid.uuid4().hex[:12]}"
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

        conn = psycopg.connect(self.dsn, autocommit=True)
        conn.execute("DROP SCHEMA public CASCADE")
        conn.execute("CREATE SCHEMA public")
        conn.close()
        self.store = TypedStore(self.dsn)
        gh = fixture_board()
        table_boundary(
            self.store, repo=R,
            issue_records=[r.record_dict() for r in gh.issues(R)])

    def tearDown(self):
        self.store.close()

    def test_the_store_board_names_the_same_heads_as_the_live_board(self):
        events = [started("w1", T0), started("w2", T0)]
        live_report, _ = evaluate(POOLS, events, fixture_board(), {}, T0)
        store_report, _ = evaluate(POOLS, events, StoreBoard(self.store), {}, T0)
        self.assertEqual(store_report.readings[0].head_refs,
                         live_report.readings[0].head_refs)
        self.assertEqual(store_report.readings[0].head_refs,
                         [f"{R}#101", f"{R}#102", f"{R}#103"])
        self.assertEqual(store_report.readings[0].open_count, 2)
        self.assertTrue(store_report.readings[0].condition)


if __name__ == "__main__":
    unittest.main()
