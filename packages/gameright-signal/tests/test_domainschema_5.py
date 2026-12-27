from __future__ import annotations
from domainschemakit import *  # noqa: F401,F403
from gameright.signal import domainschema  # noqa: E402


class DomainSchemaPostgres_part4:
    """The adoption's specimens (GR #2048, carrying
    GR #2016): the apply's standing record, the
    concurrent twin, and the condition that pictures
    an amendment landed but unadopted. These
    specimens carry the "signal adopt-schema"
    command's ground — the command adapts argv to
    the apply they drive."""

    def test_the_apply_writes_the_standing_record(self):
        row = self.db.execute(
            "SELECT statements_hash, statements"
            " FROM schema_standings WHERE id = 1"
        ).fetchone()
        self.assertIsNotNone(row)
        self.assertEqual(row[0], domainschema.schema_fingerprint())
        self.assertEqual(row[1], len(domainschema.SCHEMA_STATEMENTS))
        # A re-apply updates the one record in place;
        # no second row ever stands.
        domainschema.apply_schema(self.db)
        count = self.db.execute(
            "SELECT count(*) FROM schema_standings"
        ).fetchone()[0]
        self.assertEqual(count, 1)

    def test_concurrent_applies_both_complete(self):
        # GR #2016's acceptance, in GR #1957's shape:
        # two applies racing on an unbuilt database —
        # the desk's adoption and a twin — both
        # complete, the schema standing whole. The
        # second waits on the apply's advisory lock and
        # re-states the idempotent set as a no-op
        # instead of meeting the concurrent creates'
        # UniqueViolation.
        import threading

        import psycopg

        self.db.execute("DROP SCHEMA public CASCADE")
        self.db.execute("CREATE SCHEMA public")
        self.db.commit()
        failures: list[BaseException] = []

        def apply() -> None:
            try:
                conn = psycopg.connect(self.dsn)
                domainschema.apply_schema(conn)
                conn.close()
            except Exception as exc:  # collected, asserted below
                failures.append(exc)

        threads = [threading.Thread(target=apply) for _ in range(2)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        self.assertEqual(failures, [])
        tables = {
            row[0]
            for row in self.db.execute(
                "SELECT tablename FROM pg_tables"
                " WHERE schemaname = 'public'"
            ).fetchall()
        }
        self.assertTrue(set(domainschema.TABLE_NAMES) <= tables)
        row = self.db.execute(
            "SELECT statements_hash FROM schema_standings"
            " WHERE id = 1"
        ).fetchone()
        self.assertEqual(row[0], domainschema.schema_fingerprint())

    def test_the_condition_pictures_an_unadopted_amendment(self):
        from gameright.signal import domainread

        domainread.apply_read_layer(self.db)

        def pictured() -> int:
            return self.db.execute(
                "SELECT count(*) FROM standing_conditions"
                " WHERE condition = 'schema-unadopted'"
            ).fetchone()[0]

        # Agreement: the record this build's apply just
        # wrote carries this build's fingerprint, and
        # no instance stands.
        self.assertEqual(pictured(), 0)
        # An amendment whose adoption an older form
        # performed: the record names a form this code
        # does not carry, and the condition stands.
        self.db.execute(
            "UPDATE schema_standings"
            " SET statements_hash = 'an-older-form'"
            " WHERE id = 1"
        )
        self.db.commit()
        self.assertEqual(pictured(), 1)
        # The adoption is the cure: the apply re-states
        # the record, and the condition clears.
        domainschema.apply_schema(self.db)
        self.assertEqual(pictured(), 0)
