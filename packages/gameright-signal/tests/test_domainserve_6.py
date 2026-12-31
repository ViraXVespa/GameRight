from __future__ import annotations
from domainservekit import *  # noqa: F401,F403
import os
import unittest
from gameright.signal import publish
from domainservekit import DSN_ENV, _FakeDocumentFetcher, _push_payload


@unittest.skipUnless(os.environ.get(DSN_ENV),
                     f"{DSN_ENV} is not set — no Postgres server "
                     "stands for this proof")
class PushTriggerPostgresTests(unittest.TestCase):
    """The documents' standing trigger (GR #1883): a
    push delivery moving a design document lands its
    new form in the delivery's own write, the serve
    reading exactly the moved documents through the
    fetcher seam; a push to another ref, or moving no
    design document, writes nothing; a read that
    cannot answer refuses the write whole."""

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

        cls._scratch = f"gr_push_test_{uuid.uuid4().hex[:12]}"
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
        from gameright.signal.githubadapter import AdapterConfig

        self.db = psycopg.connect(self.dsn)
        self.db.execute("DROP SCHEMA public CASCADE")
        self.db.execute("CREATE SCHEMA public")
        self.db.commit()
        domainschema.apply_schema(self.db)
        domainread.apply_read_layer(self.db)
        self.config = AdapterConfig()
        self.domain = publish.DomainServe(self.dsn)

    def tearDown(self):
        self.db.close()

    def _documents(self):
        return self.db.execute(
            "SELECT path, body, sha FROM standing_status_documents"
            " ORDER BY path").fetchall()

    def test_a_push_lands_the_moved_documents_new_form(self):
        self.domain.document_fetcher = _FakeDocumentFetcher({
            "design/roadmap.yaml": {"body": "milestones: [one]\n",
                                    "sha": "newsha"}})
        writes = self.domain.write_webhook("push", _push_payload(
            commits=[{"added": [], "modified": ["design/roadmap.yaml",
                                                 "src/x.py"],
                      "removed": []}]), self.config)
        self.assertEqual(writes, ["document.upsert", "trigger.stamped"])
        rows = self._documents()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0][0], "design/roadmap.yaml")
        self.assertEqual(rows[0][1], "milestones: [one]\n")
        self.assertEqual(rows[0][2], "newsha")
        # Exactly the moved design document was read —
        # no other path, no other repo surface.
        self.assertEqual(self.domain.document_fetcher.reads,
                         ["design/roadmap.yaml"])

    def test_a_push_to_another_ref_writes_nothing(self):
        self.domain.document_fetcher = _FakeDocumentFetcher({
            "design/roadmap.yaml": {"body": "x", "sha": "s"}})
        writes = self.domain.write_webhook("push", _push_payload(
            ref="refs/heads/seat/some-branch",
            commits=[{"modified": ["design/roadmap.yaml"]}]), self.config)
        self.assertEqual(writes, [])
        self.assertEqual(self._documents(), [])
        self.assertEqual(self.domain.document_fetcher.reads, [])

    def test_a_landed_delivery_stamps_the_webhook_row(self):
        """GR #3008: the serve stamps the webhook producer's
        census row at the landing — last_success_at stands,
        and no receipt is written for the success (the
        receipts rule: the stamp is standing, not a record).
        A delivery that lands nothing stamps nothing."""
        self.domain.document_fetcher = _FakeDocumentFetcher({
            "design/roadmap.yaml": {"body": "milestones: [one]\n",
                                    "sha": "newsha"}})
        self.domain.write_webhook("push", _push_payload(
            commits=[{"added": [], "modified": ["design/roadmap.yaml"],
                      "removed": []}]), self.config)
        row = self.db.execute(
            "SELECT last_success_at FROM triggers"
            " WHERE name = 'webhook'").fetchone()
        self.assertIsNotNone(row)
        self.assertIsNotNone(row[0])
        fires = self.db.execute(
            "SELECT count(*) FROM trigger_fires f"
            " JOIN triggers t ON t.id = f.trigger_id"
            " WHERE t.name = 'webhook'").fetchone()
        self.assertEqual(fires[0], 0)

    def test_a_removed_document_leaves_the_table(self):
        self.domain.document_fetcher = _FakeDocumentFetcher({
            "design/routes.yaml": {"body": "doors: {}\n", "sha": "r1"}})
        self.domain.write_webhook("push", _push_payload(
            commits=[{"added": ["design/routes.yaml"]}]), self.config)
        self.assertEqual(len(self._documents()), 1)
        writes = self.domain.write_webhook("push", _push_payload(
            commits=[{"removed": ["design/routes.yaml"]}]), self.config)
        self.assertEqual(writes, ["document.removed", "trigger.stamped"])
        self.assertEqual(self._documents(), [])

    def test_an_unreadable_document_refuses_the_write_whole(self):
        self.domain.document_fetcher = _FakeDocumentFetcher(
            refusing={"design/roadmap.yaml"})
        with self.assertRaises(Exception):
            self.domain.write_webhook("push", _push_payload(
                commits=[{"modified": ["design/roadmap.yaml"]}]),
                self.config)
        self.assertEqual(self._documents(), [])

    def test_a_moved_document_handed_no_form_is_refused(self):
        """The writer's own guard, under the serve: a
        push whose payload carries no documents at all
        (the enrichment bypassed) refuses in plain
        words — a sha never lands without its body."""
        from gameright.signal.domainwrite import DomainWriter

        writer = DomainWriter(self.db)
        with self.assertRaises(ValueError):
            writer.github_webhook("push", _push_payload(
                commits=[{"modified": ["design/roadmap.yaml"]}]),
                config=self.config)
        self.db.rollback()
        self.assertEqual(self._documents(), [])


if __name__ == "__main__":
    unittest.main()
