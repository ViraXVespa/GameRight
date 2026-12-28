from __future__ import annotations
from domainconditionskit import *  # noqa: F401,F403
import unittest
from gameright.signal import domainschema
from gameright.signal.domainwrite.deliveries import (
    UnenrolledAddress, write_delivery)
from domainconditionskit import DSN


def _scratch_dsn() -> str:
    from urllib.parse import urlsplit, urlunsplit

    parts = urlsplit(DSN)
    return urlunsplit(parts._replace(path="/gr_delivery_test_address"))


@unittest.skipUnless(DSN, "GAMERIGHT_TEST_POSTGRES_DSN is not set")
class AddressedDeliveryAddressPostgresTests(unittest.TestCase):
    """GR #2271 slice 2's specimens: addressability by
    enrollment — the addressee stands in the delivery
    row as a surfaces-table key, resolved by the write
    to the addressed row's desk and refused whole when
    the key does not stand enrolled; personas stand as
    rows in the persona shape, declared on their host
    and enrolled at the host's verified presentation.
    Against one scratch database, in the domain suites'
    form."""

    _scratch = "gr_delivery_test_address"

    @classmethod
    def setUpClass(cls):
        import psycopg
        from psycopg import sql

        cls.dsn = _scratch_dsn()
        maint = psycopg.connect(DSN, autocommit=True)
        drop = sql.SQL("DROP DATABASE IF EXISTS {}")
        create = sql.SQL("CREATE DATABASE {}")
        maint.execute(drop.format(sql.Identifier(cls._scratch)))
        maint.execute(create.format(sql.Identifier(cls._scratch)))
        maint.close()

    @classmethod
    def tearDownClass(cls):
        import psycopg
        from psycopg import sql

        maint = psycopg.connect(DSN, autocommit=True)
        drop = sql.SQL("DROP DATABASE IF EXISTS {}")
        maint.execute(drop.format(sql.Identifier(cls._scratch)))
        maint.close()

    def setUp(self):
        import psycopg

        self.db = psycopg.connect(self.dsn)
        self.db.execute("DROP SCHEMA public CASCADE")
        self.db.execute("CREATE SCHEMA public")
        self.db.commit()
        domainschema.apply_schema(self.db)
        self.addCleanup(self.db.close)

    def _enroll(self, key):
        # The surfaces check binds enrolment to its
        # credential's proof standing: a github-device
        # row stands enrolled only with its verifier's
        # hash standing beside the stamp.
        self.db.execute(
            "UPDATE surfaces SET enrolled_at = now(),"
            " verifier_hash = %s WHERE key = %s",
            ("0" * 64, key))
        self.db.commit()

    def _enroll_oidc(self, key):
        # The cloud-oidc row's enrolled form: its
        # claims standing beside the stamp, as the
        # check's second alternative requires.
        self.db.execute(
            "UPDATE surfaces SET enrolled_at = now(),"
            " subject = 'user:1', audience = 'serve',"
            " repos = ARRAY['ViraXVespa/GameRight']"
            " WHERE key = %s",
            (key,))
        self.db.commit()

    def _enroll_personas_of(self, host):
        # The host's personas enrol by the registry's
        # own act — the stamp verify fires on the
        # host's verified presentation.
        import psycopg

        from gameright.signal.surfaceauth.registry import (
            SurfaceRows)

        rows = SurfaceRows(lambda: psycopg.connect(self.dsn))
        return rows.enroll_personas(host)

    def _rows(self):
        return self.db.execute(
            "SELECT id, desk, addressee FROM deliveries"
            " ORDER BY id").fetchall()

    def test_the_seed_stands_the_personas_declared_unenrolled(self):
        rows = self.db.execute(
            "SELECT key, shape, desk, host, enrolled_at"
            " FROM surfaces WHERE shape = 'persona'"
            " ORDER BY key").fetchall()
        self.assertEqual(
            [row[0] for row in rows],
            ["bottie-boop", "graphpaw", "piper", "refactorer",
             "toolio"])
        for _key, _shape, desk, host, enrolled_at in rows:
            self.assertEqual(desk, "Refactorer")
            self.assertEqual(host, "grok-bot")
            self.assertIsNone(enrolled_at)

    def test_a_write_addressed_to_an_enrolled_surface_stands(self):
        self._enroll_oidc("grok-build")
        row = write_delivery(
            self.db, None, "desk.notice",
            "Addressed to a surface in its own name.", {},
            addressee="grok-build")
        self.db.commit()
        self.assertEqual(row[1], "Grok Build")
        self.assertEqual(row[7], "grok-build")
        self.assertEqual(
            self._rows(), [(row[0], "Grok Build", "grok-build")])

    def test_a_write_addressed_to_an_enrolled_persona_stands(self):
        self._enroll("grok-bot")
        # The persona's stamp stands by its host's
        # presentation, through the registry's act.
        self.assertTrue(self._enroll_personas_of("grok-bot"))
        row = write_delivery(
            self.db, None, "desk.notice",
            "GraphPaw, addressed directly.", {},
            addressee="graphpaw")
        self.db.commit()
        self.assertEqual(row[1], "Refactorer")
        self.assertEqual(row[7], "graphpaw")
        self.assertEqual(
            self._rows(), [(row[0], "Refactorer", "graphpaw")])

    def test_an_unenrolled_address_is_refused_whole(self):
        # grok-cli stands configured by the seed and
        # unenrolled: its row stands, enrolled_at does
        # not.
        with self.assertRaises(UnenrolledAddress):
            write_delivery(
                self.db, None, "desk.notice",
                "Speech to an unenrolled name.", {},
                addressee="grok-cli")
        self.db.rollback()
        self.assertEqual(self._rows(), [])

    def test_a_persona_unenrolled_is_refused_whole(self):
        # The persona rows stand seeded and unenrolled
        # until their host's presentation: an address to
        # one refuses whole, exactly as a surface's does.
        with self.assertRaises(UnenrolledAddress):
            write_delivery(
                self.db, None, "desk.notice",
                "GraphPaw before its host has presented.", {},
                addressee="graphpaw")
        self.db.rollback()
        self.assertEqual(self._rows(), [])

    def test_an_address_with_no_surfaces_row_is_refused_whole(self):
        with self.assertRaises(UnenrolledAddress):
            write_delivery(
                self.db, None, "desk.notice",
                "Speech to a name that stands nowhere.", {},
                addressee="no-such-surface")
        self.db.rollback()
        self.assertEqual(self._rows(), [])

    def test_a_desk_disagreeing_with_the_resolution_refuses(self):
        self._enroll_oidc("grok-build")
        with self.assertRaises(UnenrolledAddress):
            write_delivery(
                self.db, "Refactorer", "desk.notice",
                "An address and a desk that disagree.", {},
                addressee="grok-build")
        self.db.rollback()
        self.assertEqual(self._rows(), [])
        # The desk the resolution names, named beside
        # the address, stands.
        row = write_delivery(
            self.db, "Grok Build", "desk.notice",
            "An address and its own resolution, together.",
            {}, addressee="grok-build")
        self.db.commit()
        self.assertEqual(row[7], "grok-build")

    def test_a_write_without_an_address_stands_as_it_did(self):
        row = write_delivery(
            self.db, "Grok Build", "desk.notice",
            "The crossing's form, unchanged.", {})
        self.db.commit()
        self.assertIsNone(row[7])
        self.assertEqual(
            self._rows(), [(row[0], "Grok Build", None)])

    def test_the_pending_read_by_key_reads_the_resolved_desk(self):
        import psycopg

        from gameright.signal.publish.domain_serve_reads import (
            DomainServeReads)

        class _Reads(DomainServeReads):
            def _connect(self_inner):
                return psycopg.connect(self.dsn)

        self._enroll("grok-bot")
        self.assertTrue(self._enroll_personas_of("grok-bot"))
        write_delivery(
            self.db, None, "desk.notice",
            "Addressed to the persona.", {}, addressee="graphpaw")
        write_delivery(
            self.db, "Refactorer", "desk.notice",
            "The crossing's form, address-less.", {})
        self.db.commit()
        by_key = _Reads().deliveries("graphpaw")
        by_desk = _Reads().deliveries("Refactorer")
        self.assertEqual(
            [row["id"] for row in by_key],
            [row["id"] for row in by_desk])
        self.assertEqual(
            [row["addressee"] for row in by_key],
            ["graphpaw", None])

    def test_the_references_refuse_keys_with_no_row(self):
        import psycopg

        with self.assertRaises(psycopg.errors.ForeignKeyViolation):
            self.db.execute(
                "INSERT INTO deliveries (desk, kind, addressee)"
                " VALUES ('Refactorer', 'desk.notice', 'ghost')")
        self.db.rollback()
        with self.assertRaises(psycopg.errors.ForeignKeyViolation):
            self.db.execute(
                "INSERT INTO surfaces (key, shape, desk, host)"
                " VALUES ('stray', 'persona', 'Refactorer',"
                " 'no-such-host')")
        self.db.rollback()

    def _drop_check_by_definition(self, table, like):
        # The spec's checks stand auto-named on a fresh
        # schema: a check is found by its definition,
        # never by an assumed name — the fragments' own
        # form, used here to stand the schema back.
        self.db.execute(
            "DO $$\n"
            "DECLARE cname TEXT;\n"
            "BEGIN\n"
            "    SELECT conname INTO cname FROM pg_constraint\n"
            f"    WHERE conrelid = '{table}'::regclass"
            " AND contype = 'c'\n"
            f"      AND pg_get_constraintdef(oid) LIKE '%{like}%';\n"
            "    IF cname IS NOT NULL THEN\n"
            "        EXECUTE format(\n"
            f"            'ALTER TABLE {table} DROP CONSTRAINT %I',"
            " cname);\n"
            "    END IF;\n"
            "END $$")

    def test_the_fragment_stands_the_form_on_a_standing_schema(self):
        from gameright.signal.domainschema import (
            migrations_delivery_address)

        # Stand the schema back at its pre-slice shape:
        # both columns dropped with their references,
        # both checks in their old sets, the persona
        # rows and the pair check gone. The checks are
        # dropped by their definitions, in the order
        # their dependencies on the host column demand.
        self.db.execute(
            "ALTER TABLE deliveries"
            " DROP CONSTRAINT deliveries_addressee_fk")
        self.db.execute("ALTER TABLE deliveries DROP COLUMN addressee")
        self.db.execute(
            "ALTER TABLE surfaces DROP CONSTRAINT surfaces_host_fk")
        self.db.execute("DELETE FROM surfaces WHERE shape = 'persona'")
        self._drop_check_by_definition("surfaces", "chat-only")
        self.db.execute(
            "ALTER TABLE surfaces ADD CONSTRAINT"
            " surfaces_shape_check_old CHECK"
            " (shape IN ('local', 'cloud', 'chat-only'))")
        self._drop_check_by_definition("surfaces", "cardinality")
        self.db.execute(
            "ALTER TABLE surfaces ADD CONSTRAINT"
            " surfaces_enrolled_check_old CHECK"
            " (enrolled_at IS NULL OR"
            " (credential = 'github-device'"
            " AND verifier_hash IS NOT NULL) OR"
            " (credential = 'cloud-oidc' AND subject IS NOT NULL"
            " AND audience IS NOT NULL"
            " AND cardinality(repos) > 0))")
        self._drop_check_by_definition(
            "surfaces", "= (host IS NOT NULL)")
        self.db.execute("ALTER TABLE surfaces DROP COLUMN host")
        self.db.commit()
        for statement in migrations_delivery_address.STATEMENTS:
            self.db.execute(statement)
        self.db.commit()
        columns = self.db.execute(
            "SELECT table_name, column_name"
            " FROM information_schema.columns"
            " WHERE (table_name = 'deliveries'"
            " AND column_name = 'addressee')"
            " OR (table_name = 'surfaces'"
            " AND column_name = 'host')"
            " ORDER BY table_name").fetchall()
        self.assertEqual(
            columns, [("deliveries", "addressee"),
                      ("surfaces", "host")])
        # The widened checks stand: a persona row now
        # declares and enrols on its host's stamp, and
        # the addressed write resolves it whole.
        self.db.execute(
            "INSERT INTO surfaces (key, shape, desk, credential,"
            " host) VALUES ('graphpaw', 'persona', 'Refactorer',"
            " 'github-device', 'grok-bot')")
        self.db.commit()
        self._enroll("grok-bot")
        self.assertTrue(self._enroll_personas_of("grok-bot"))
        row = write_delivery(
            self.db, None, "desk.notice",
            "The standing schema, cured whole.", {},
            addressee="graphpaw")
        self.db.commit()
        self.assertEqual(row[7], "graphpaw")


@unittest.skipUnless(DSN, "GAMERIGHT_TEST_POSTGRES_DSN is not set")
class PersonaEnrollmentPostgresTests(unittest.TestCase):
    """GR #2271 slice 2's registry specimens: a persona
    declared on its host enrols at the host's verified
    presentation and unenrols at the host's revocation,
    through the registry's own rows against a real
    server."""

    _scratch = "gr_delivery_test_address"

    @classmethod
    def setUpClass(cls):
        import psycopg
        from psycopg import sql

        cls.dsn = _scratch_dsn()
        maint = psycopg.connect(DSN, autocommit=True)
        drop = sql.SQL("DROP DATABASE IF EXISTS {}")
        create = sql.SQL("CREATE DATABASE {}")
        maint.execute(drop.format(sql.Identifier(cls._scratch)))
        maint.execute(create.format(sql.Identifier(cls._scratch)))
        maint.close()

    @classmethod
    def tearDownClass(cls):
        import psycopg
        from psycopg import sql

        maint = psycopg.connect(DSN, autocommit=True)
        drop = sql.SQL("DROP DATABASE IF EXISTS {}")
        maint.execute(drop.format(sql.Identifier(cls._scratch)))
        maint.close()

    def setUp(self):
        import psycopg

        from gameright.signal.surfaceauth.registry import SurfaceRows

        self.db = psycopg.connect(self.dsn)
        self.db.execute("DROP SCHEMA public CASCADE")
        self.db.execute("CREATE SCHEMA public")
        self.db.commit()
        domainschema.apply_schema(self.db)
        self.db.close()
        self.rows = SurfaceRows(lambda: psycopg.connect(self.dsn))
        self.addCleanup(self._drop)

    def _drop(self):
        import psycopg

        db = psycopg.connect(self.dsn)
        db.execute("DROP SCHEMA public CASCADE")
        db.execute("CREATE SCHEMA public")
        db.commit()
        db.close()

    def test_a_persona_enrols_at_its_hosts_presentation(self):
        rows = self.rows
        self.assertFalse(rows.get("graphpaw")["enrolled"])
        # The host stands unenrolled: the stamp lands
        # on no other ground.
        self.assertFalse(rows.enroll_personas("grok-bot"))
        self.assertFalse(rows.get("graphpaw")["enrolled"])
        # The host's presentation stands (its binding
        # beside the stamp, the check's own form).
        db = self._connect()
        db.execute(
            "UPDATE surfaces SET enrolled_at = now(),"
            " verifier_hash = %s WHERE key = 'grok-bot'",
            ("0" * 64,))
        db.commit()
        db.close()
        self.assertTrue(rows.enroll_personas("grok-bot"))
        for key in ("refactorer", "graphpaw", "piper", "toolio",
                    "bottie-boop"):
            self.assertTrue(rows.get(key)["enrolled"], key)
        # The stamp is the act's own: fired again, it
        # changes nothing and reports so.
        self.assertFalse(rows.enroll_personas("grok-bot"))

    def test_the_hosts_revocation_unenrols_its_personas(self):
        rows = self.rows
        db = self._connect()
        db.execute(
            "UPDATE surfaces SET enrolled_at = now(),"
            " verifier_hash = %s WHERE key = 'grok-bot'",
            ("0" * 64,))
        db.commit()
        db.close()
        rows.enroll_personas("grok-bot")
        self.assertTrue(rows.get("graphpaw")["enrolled"])
        self.assertTrue(rows.revoke("grok-bot"))
        self.assertFalse(rows.get("grok-bot")["enrolled"])
        self.assertFalse(rows.get("graphpaw")["enrolled"])
        # The persona row itself stands, declared.
        self.assertEqual(rows.get("graphpaw")["shape"], "persona")

    def _connect(self):
        import psycopg

        return psycopg.connect(self.dsn)
