"""The private sphere widened to the worktree queue's
rows (GR #2942, the Author's ruling 2026-12-30, design
statement 75): a marked course's take stands in the
queue's machinery — the tree held, the course running
— and the standing read of the queue's rows presents
it anonymized, while the layer's internal record (the
base table) stands unchanged.

The Postgres specimens (the domain tests' standing
form — the class stands only where
``GAMERIGHT_TEST_POSTGRES_DSN`` names a reachable
server the run may create a scratch database on):

- a marked course's bound take presents in
  ``standing_worktree_entries`` under the constant
  name 'private-take' with its path withheld, its
  state and stamps standing; the base row carries
  the true name, path, and worker untouched.
- the unmarked control's take beside it presents
  exactly as it stands, in the view and the base
  table alike.
- a prepped row (no worker bound) presents as it
  stands — the anonymization keys on the row's
  worker, and an unbound row has none.
- the marked take anonymized still after it leaves
  'taken' for 'spent' — the mark stands, so the
  presented form stands.
- a mark standing under an agent id alone does not
  anonymize a queue row: no queue row carries an
  agent id, and the row's key to the marks table is
  its worker name.
"""

from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal import domainread, domainschema  # noqa: E402
from gameright.signal.domainwrite import DomainWriter  # noqa: E402

T0 = 1_700_000_000.0
MARKED = "gr-2942-marked"
CONTROL = "gr-2942-control"
MARKED_AGENT = "dddddddd-1111-2222-3333-444444444444"
DESK = "GameRight"
REPO = "ViraXVespa/GameRight"
MARKED_COURSE = "2942-marked-course"
CONTROL_COURSE = "2942-control-course"
MARKED_PATH = f"/specimen/{MARKED_COURSE}"
CONTROL_PATH = f"/specimen/{CONTROL_COURSE}"

DSN_ENV = "GAMERIGHT_TEST_POSTGRES_DSN"


def _started(name, at, **refs):
    return {
        "type": "worker.started", "worker": name,
        "occurred_at": at, "sub_contact": DESK, "door": "",
        "refs": {"parent": DESK, **refs},
    }


class SphereQueuePostgresTests(unittest.TestCase):
    """The widened sphere at the queue's rows, over a
    real Postgres server, in the domain tests' standing
    form."""

    @classmethod
    def setUpClass(cls):
        dsn = os.environ.get(DSN_ENV)
        if not dsn:
            raise unittest.SkipTest(
                f"{DSN_ENV} is not set — no Postgres server "
                f"stands for this proof")
        try:
            import psycopg
            from psycopg import conninfo
        except ImportError:
            raise unittest.SkipTest(
                "psycopg is not installed — the postgres "
                "extra is the cure")
        try:
            maint = psycopg.connect(
                dsn, connect_timeout=5, autocommit=True)
        except Exception as exc:
            raise unittest.SkipTest(
                f"the named Postgres server does not answer: "
                f"{exc}")
        import uuid

        cls._scratch = f"gr_private2_test_{uuid.uuid4().hex[:12]}"
        create = psycopg.sql.SQL("CREATE DATABASE {}")
        maint.execute(
            create.format(psycopg.sql.Identifier(cls._scratch)))
        maint.close()
        cls._maint_dsn = dsn
        cls.dsn = conninfo.make_conninfo(dsn, dbname=cls._scratch)

    @classmethod
    def tearDownClass(cls):
        import psycopg

        maint = psycopg.connect(
            cls._maint_dsn, connect_timeout=5, autocommit=True)
        maint.execute(
            "SELECT pg_terminate_backend(pid) FROM "
            "pg_stat_activity WHERE datname = %s",
            (cls._scratch,),
        )
        drop = psycopg.sql.SQL("DROP DATABASE IF EXISTS {}")
        maint.execute(
            drop.format(psycopg.sql.Identifier(cls._scratch)))
        maint.close()

    def setUp(self):
        import psycopg

        self.db = psycopg.connect(self.dsn)
        self.db.execute("DROP SCHEMA public CASCADE")
        self.db.execute("CREATE SCHEMA public")
        self.db.commit()
        domainschema.apply_schema(self.db)
        domainread.apply_read_layer(self.db)
        self.writer = DomainWriter(self.db)

    def tearDown(self):
        self.db.close()

    # -- acts --------------------------------------------

    def _mark(self, name=MARKED, agent=MARKED_AGENT, at=T0):
        writes = self.writer.worker_event(_started(
            name, at, issue_ref="GameRight#2942",
            private=True, agent_id=agent))
        self.db.commit()
        return writes

    def _take(self, slot_path, course, course_path, worker, at=T0):
        """A take in the machinery's own form: a row
        prepared at a slot path, then bound to its
        course by the dispatch take's binding."""
        self.writer.worktree_movement({
            "action": "prepared", "path": slot_path,
            "repo": REPO, "base": "main", "at": at})
        self.db.commit()
        row_id = self.db.execute(
            "SELECT id FROM worktree_queue WHERE path = %s",
            (slot_path,)).fetchone()[0]
        writes = self.writer.worktree_bound(
            row_id, name=course, path=course_path,
            worker=worker, at=at)
        self.db.commit()
        return writes

    # -- reads -------------------------------------------

    def _presented(self, course_path):
        return self.db.execute(
            "SELECT name, path, state FROM"
            " standing_worktree_entries"
            " WHERE id = (SELECT id FROM worktree_queue"
            "             WHERE path = %s)",
            (course_path,)).fetchone()

    def _base(self, course_path):
        return self.db.execute(
            "SELECT name, path, worker, state FROM"
            " worktree_queue WHERE path = %s",
            (course_path,)).fetchone()

    # -- the specimens -----------------------------------

    def test_a_marked_take_presents_anonymized(self):
        self._mark()
        writes = self._take(
            "/specimen/slot-9/tree", MARKED_COURSE,
            MARKED_PATH, MARKED)
        self.assertEqual(writes, ["worktree.bound"])
        name, path, state = self._presented(MARKED_PATH)
        self.assertEqual(name, "private-take")
        self.assertIsNone(path)
        self.assertEqual(state, "taken")
        # The layer's internal record stands unchanged.
        self.assertEqual(
            self._base(MARKED_PATH),
            (MARKED_COURSE, MARKED_PATH, MARKED, "taken"))

    def test_the_unmarked_control_presents_as_it_stands(self):
        self._mark()
        self._take("/specimen/slot-9/tree", MARKED_COURSE,
                   MARKED_PATH, MARKED)
        self._take("/specimen/slot-10/tree", CONTROL_COURSE,
                   CONTROL_PATH, CONTROL)
        self.assertEqual(
            self._presented(CONTROL_PATH),
            (CONTROL_COURSE, CONTROL_PATH, "taken"))
        self.assertEqual(
            self._base(CONTROL_PATH),
            (CONTROL_COURSE, CONTROL_PATH, CONTROL, "taken"))

    def test_a_prepped_row_presents_as_it_stands(self):
        self._mark()
        self.writer.worktree_movement({
            "action": "prepared", "path": "/specimen/slot-9/tree",
            "repo": REPO, "base": "main", "at": T0})
        self.db.commit()
        row = self.db.execute(
            "SELECT name, path, state FROM"
            " standing_worktree_entries"
            " WHERE path = '/specimen/slot-9/tree'").fetchone()
        self.assertEqual(
            row, ("slot-9", "/specimen/slot-9/tree", "prepped"))

    def test_a_spent_marked_take_presents_anonymized_still(self):
        self._mark()
        self._take("/specimen/slot-9/tree", MARKED_COURSE,
                   MARKED_PATH, MARKED)
        self.writer.worktree_movement({
            "action": "released", "path": MARKED_PATH,
            "at": T0 + 60})
        self.db.commit()
        name, path, state = self._presented(MARKED_PATH)
        self.assertEqual(
            (name, path, state), ("private-take", None, "spent"))
        self.assertEqual(
            self._base(MARKED_PATH),
            (MARKED_COURSE, MARKED_PATH, MARKED, "spent"))

    def test_a_mark_under_an_agent_id_alone_anonymizes_nothing(self):
        # The mark stands under the agent id only (the
        # form a directly recorded mark takes); the
        # queue row's key is its worker name, which no
        # mark names, so the take presents as it stands.
        self.db.execute(
            "INSERT INTO private_marks (name, marked_at, desk)"
            " VALUES (%s, now(), %s)", (MARKED_AGENT, DESK))
        self.db.commit()
        self._take("/specimen/slot-9/tree", MARKED_COURSE,
                   MARKED_PATH, MARKED)
        self.assertEqual(
            self._presented(MARKED_PATH),
            (MARKED_COURSE, MARKED_PATH, "taken"))


if __name__ == "__main__":
    unittest.main()
