from __future__ import annotations
from domainconsumekit import *  # noqa: F401,F403
import os
import unittest
from gameright.signal import (  # noqa: E402
    domainassign,
    domainconsume,
    domainread,
    domainrelay,
    domainschema,
    domainwake,
    domainwrite,
)
from domainconsumekit import DSN_ENV


class DomainRefillBase:
    @classmethod
    def setUpClass(cls):
        dsn = os.environ.get(DSN_ENV)
        if not dsn:
            raise unittest.SkipTest(
                f"{DSN_ENV} is not set — no Postgres server stands for this proof"
            )
        try:
            import psycopg
            from psycopg import conninfo
        except ImportError:
            raise unittest.SkipTest("psycopg is not installed — the postgres extra is the cure")
        try:
            maint = psycopg.connect(dsn, connect_timeout=5, autocommit=True)
        except Exception as exc:
            raise unittest.SkipTest(f"the named Postgres server does not answer: {exc}")
        import uuid

        cls._scratch = f"gr_refill_test_{uuid.uuid4().hex[:12]}"
        create = psycopg.sql.SQL("CREATE DATABASE {}")
        maint.execute(create.format(psycopg.sql.Identifier(cls._scratch)))
        maint.close()
        cls._maint_dsn = dsn
        cls.dsn = conninfo.make_conninfo(dsn, dbname=cls._scratch)

    @classmethod
    def tearDownClass(cls):
        import psycopg

        maint = psycopg.connect(cls._maint_dsn, connect_timeout=5, autocommit=True)
        maint.execute(
            "SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE datname = %s",
            (cls._scratch,),
        )
        drop = psycopg.sql.SQL("DROP DATABASE IF EXISTS {}")
        maint.execute(drop.format(psycopg.sql.Identifier(cls._scratch)))
        maint.close()

    def setUp(self):
        import psycopg

        from gameright.doc.designdb import schema as design_schema
        from gameright.doc.designdb import stateschema

        self.db = psycopg.connect(self.dsn)
        self.db.execute("DROP SCHEMA public CASCADE")
        self.db.execute("CREATE SCHEMA public")
        self.db.execute("DROP SCHEMA IF EXISTS design CASCADE")
        self.db.execute("DROP SCHEMA IF EXISTS state CASCADE")
        self.db.commit()
        domainschema.apply_schema(self.db)
        # The read layer's composed views read the
        # state schema's divergence tables (GR #3146):
        # the divergence families' own setUp form,
        # standing here since GR #3187's course found
        # this family's setUp short of it on the
        # pristine base.
        design_schema.apply(self.db)
        self.db.commit()
        stateschema.apply(self.db)
        self.db.commit()
        domainread.apply_read_layer(self.db)
        self.db.execute(
            "ALTER TABLE workers ADD COLUMN IF NOT EXISTS"
            " direction_relay_id BIGINT")
        self.db.commit()
        self.writer = domainwrite.DomainWriter(self.db)
        self._consumers = []
        self.repo = self.db.execute(
            "INSERT INTO repositories (owner, name)"
            " VALUES ('ViraXVespa', 'GameRight') RETURNING id"
        ).fetchone()[0]
        self.desk = self.db.execute(
            "INSERT INTO workers (name, kind) VALUES ('GameRight', 'desk')"
            " RETURNING id"
        ).fetchone()[0]
        self.db.commit()

    def tearDown(self):
        for consumer in self._consumers:
            consumer.listener.db.close()
            consumer.db.close()
        self.db.close()

    def _entry(self, cap=None, repo=None, door=None):
        self.db.execute(
            "INSERT INTO assignments (root_worker_id, name, repository_id,"
            " door, seat_cap) VALUES (%s, 'GameRight', %s, %s, %s)",
            (self.desk, self.repo if repo is None else repo, door, cap),
        )
        self.db.commit()

    def _seat(self, name):
        seat = self.db.execute(
            "INSERT INTO workers (name, kind, parent_id)"
            " VALUES (%s, 'seat', %s) RETURNING id",
            (name, self.desk),
        ).fetchone()[0]
        self.db.commit()
        return seat

    def _issue(self, number, repo=None, labels=(), state="open"):
        issue = self.db.execute(
            "INSERT INTO issues (repository_id, number, title, state)"
            " VALUES (%s, %s, 'the work', %s) RETURNING id",
            (self.repo if repo is None else repo, number, state),
        ).fetchone()[0]
        for label in labels:
            self.db.execute(
                "INSERT INTO issue_labels (issue_id, label) VALUES (%s, %s)",
                (issue, label),
            )
        self.db.commit()
        return issue

    def _tree(self, name="wt-1", repo=None):
        """A dispatch-born tree (GR #2252, off GR
        #2246): the course's dispatch created it, so
        its queue row stands taken from that act,
        named for the course, its Job not yet linked —
        the form the assigner's draw reads."""
        tree = self.db.execute(
            "INSERT INTO worktree_queue (name, path, repository_id,"
            " preparation, state, taken_at)"
            " VALUES (%s, %s, %s, 'clean tree at the base', 'taken',"
            " clock_timestamp()) RETURNING id",
            (name, f"/tmp/{name}", self.repo if repo is None else repo),
        ).fetchone()[0]
        self.db.commit()
        return tree

    def _grouping(self, umbrella_number, member_numbers, repo=None,
                  unready=False, member_labels=None):
        """A prepared grouping assignment as triage
        authors it on the board: an umbrella issue and
        its members standing under it by parentage, the
        umbrella carrying the unready naming where
        triage's preparation stands unfinished."""
        labels = ((domainassign.GROUPING_UNREADY_LABEL,)
                  if unready else ())
        umbrella = self._issue(umbrella_number, repo=repo, labels=labels)
        members = []
        for index, number in enumerate(member_numbers):
            member = self._issue(
                number, repo=repo,
                labels=(member_labels or {}).get(index, ()))
            self.db.execute(
                "UPDATE issues SET parent_id = %s WHERE id = %s",
                (umbrella, member),
            )
            members.append(member)
        self.db.commit()
        return umbrella, members

    def _working(self, seat, issue, door="", gate=None):
        """A seat at work: its claim on the issue (where
        ``claim`` stands) and its open Job, carrying the
        gate's started entry where one is named."""
        self.db.execute(
            "UPDATE issues SET claimed_by = %s, claimed_at = clock_timestamp()"
            " WHERE id = %s",
            (seat, issue),
        )
        gate_id = None
        if gate is not None:
            gate_id = self.db.execute(
                "INSERT INTO resource_queue (queue, kind, state, worker_id,"
                " issue_id, started_at) VALUES (%s, 'seat', 'started', %s,"
                " %s, clock_timestamp()) RETURNING id",
                (gate, seat, issue),
            ).fetchone()[0]
        job = self.db.execute(
            "INSERT INTO work_records (worker_id, issue_id, desk, door,"
            " resource_queue_id) VALUES (%s, %s, 'GameRight', %s, %s)"
            " RETURNING id",
            (seat, issue, door, gate_id),
        ).fetchone()[0]
        self.db.commit()
        return job

    def _claimless_job(self, seat, issue, door=""):
        job = self.db.execute(
            "INSERT INTO work_records (worker_id, issue_id, desk, door)"
            " VALUES (%s, %s, 'GameRight', %s) RETURNING id",
            (seat, issue, door),
        ).fetchone()[0]
        self.db.commit()
        return job

    def _finish(self, name, at=5000.0):
        return self.writer.worker_event({
            "type": "worker.finished", "worker": name,
            "occurred_at": at, "sub_contact": "GameRight", "door": "",
            "refs": {"proof_ref": "the landing"},
        })

    def _consumer(self):
        import psycopg

        listener_db = psycopg.connect(self.dsn)
        acting_db = psycopg.connect(self.dsn)
        consumer = domainconsume.RefillConsumer(listener_db, acting_db)
        consumer.listen()
        self._consumers.append(consumer)
        self.addCleanup(listener_db.close)
        self.addCleanup(acting_db.close)
        return consumer

    def _wake(self, consumer):
        for _ in range(50):
            consumer.poll(timeout=0.2)
            if consumer.listener.pending:
                return consumer.run_pending()
        self.fail("no notice woke the consumer")

    def _one(self, sql, params=()):
        return self.db.execute(sql, params).fetchone()

    def _outcomes(self, kind=None):
        if kind is None:
            return self.db.execute(
                "SELECT desk, kind, summary, refs FROM deliveries"
                " ORDER BY id").fetchall()
        return self.db.execute(
            "SELECT desk, kind, summary, refs FROM deliveries"
            " WHERE kind = %s ORDER BY id", (kind,)).fetchall()

    def _discharge_wake(self, umbrella, umbrella_number, repo=None):
        """A grouping-discharged wake standing
        undisposed, in the write side's own form: the
        umbrella as its subject, the discharged
        relation in its refs."""
        repo_id = self.repo if repo is None else repo
        full = self._one(
            "SELECT owner || '/' || name FROM repositories"
            " WHERE id = %s", (repo_id,))[0]
        wake_id = domainwake.record_wake(
            self.db, domainwake.KIND_GROUPING_DISCHARGED,
            f"{full}#{umbrella_number} stands discharged",
            issue_id=umbrella,
            refs={"repo": full, "number": umbrella_number,
                  "umbrella_issue_id": umbrella,
                  "member_issue_ids": [], "member_refs": [],
                  "blocker_issue_id": 0, "blocker_ref": "elsewhere#1",
                  "discharged_by": "blocker-closed",
                  "surface": "test"})
        self.db.commit()
        return wake_id

    def _wake_row(self, wake_id):
        return self._one(
            "SELECT disposition, disposition_reason FROM wake_entries"
            " WHERE id = %s", (wake_id,))
