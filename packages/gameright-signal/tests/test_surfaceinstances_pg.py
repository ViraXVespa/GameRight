"""GR #2766's specimens at the layer grain, against one
scratch database in the domain suites' form: the
migration's non-disturbance proved on a pre-grain
standing form, the instance pending sets over the
serve's read, and coverage read over a planted
population."""
from __future__ import annotations

import unittest

from domainconditionskit import DSN
from domainscratchkit import create_scratch, drop_scratch, scratch_dsn
from gameright.signal import domainschema
from gameright.signal.domainwrite.deliveries import write_delivery
from gameright.signal.surfaceauth.registry import SurfaceRows

_HASH_A = "a" * 64
_HASH_B = "b" * 64
_HASH_C = "c" * 64
_HASH_D = "d" * 64

_PRE_GRAIN_SURFACES = """
CREATE TABLE surfaces (
    key TEXT PRIMARY KEY,
    shape TEXT NOT NULL,
    desk TEXT NOT NULL,
    credential TEXT NOT NULL DEFAULT 'github-device',
    verifier_hash TEXT,
    subject TEXT,
    audience TEXT,
    repos TEXT[] NOT NULL DEFAULT '{}',
    enrolled_at TIMESTAMPTZ,
    confirmed_at TIMESTAMPTZ,
    host TEXT
)"""

_PRE_GRAIN_DELIVERIES = """
CREATE TABLE deliveries (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    desk TEXT NOT NULL,
    kind TEXT NOT NULL,
    summary TEXT NOT NULL DEFAULT '',
    refs JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    delivered_at TIMESTAMPTZ,
    sender TEXT,
    ask TEXT,
    addressee TEXT
)"""


@unittest.skipUnless(DSN, "GAMERIGHT_TEST_POSTGRES_DSN is not set")
class MigrationNonDisturbanceTests(unittest.TestCase):
    """The standing rows re-read in place: a layer
    standing in the pre-grain form — the four surfaces
    and the five personas enrolled with their bindings,
    one row outside the settlement's population, and
    deliveries standing addressed — takes the grain
    from the apply, and nothing it stood with moves."""

    _scratch = "gr_2766_migration_test"

    @classmethod
    def setUpClass(cls):
        cls.dsn = scratch_dsn(DSN, cls._scratch)
        create_scratch(DSN, cls._scratch)

    @classmethod
    def tearDownClass(cls):
        drop_scratch(DSN, cls._scratch)

    def setUp(self):
        import psycopg

        self.db = psycopg.connect(self.dsn)
        self.db.execute("DROP SCHEMA public CASCADE")
        self.db.execute("CREATE SCHEMA public")
        self.db.execute(_PRE_GRAIN_SURFACES)
        self.db.execute(_PRE_GRAIN_DELIVERIES)
        plant = [
            ("muse", "local", "Muse", "github-device", _HASH_A, None, None,
             "{}", "2026-12-28 10:00+00", None),
            ("grok-cli", "local", "Grok CLI", "github-device", _HASH_B, None,
             None, "{}", "2026-12-28 10:01+00", None),
            ("grok-build", "cloud", "Grok Build", "cloud-oidc", None,
             "user:562959571", "https://serve", "{github.com/o/r}",
             "2026-12-28 10:02+00", None),
            ("grok-bot", "cloud", "Grok Bot", "github-device", _HASH_C, None,
             None, "{}", "2026-12-28 10:03+00", None),
            ("graphpaw", "persona", "Refactorer", "github-device", None, None,
             None, "{}", "2026-12-28 10:04+00", "grok-bot"),
            ("deployment-laptop", "local", "Signal Deployment",
             "github-device", _HASH_D, None, None, "{}",
             "2026-12-28 10:05+00", None),
        ]
        for row in plant:
            self.db.execute(
                "INSERT INTO surfaces (key, shape, desk, credential,"
                " verifier_hash, subject, audience, repos, enrolled_at, host)"
                " VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)", row)
        self.db.execute(
            "INSERT INTO deliveries (desk, kind, summary, refs, sender,"
            " addressee) VALUES ('Refactorer', 'desk.notice',"
            " 'For GraphPaw.', '{}', 'muse', 'graphpaw')")
        self.db.execute(
            "INSERT INTO deliveries (desk, kind, summary, refs, sender,"
            " addressee, delivered_at) VALUES ('Muse', 'desk.notice',"
            " 'Bot to Muse, delivered.', '{}', 'grok-bot', 'muse',"
            " '2026-12-28 11:00+00')")
        self.db.commit()
        self.addCleanup(self.db.close)

    def _row(self, key):
        return self.db.execute(
            "SELECT s.key, t.name, s.display_name, s.login, s.verifier_hash,"
            " s.subject, s.enrolled_at FROM surfaces s"
            " LEFT JOIN surface_types t ON t.id = s.type_id WHERE s.key = %s",
            (key,)).fetchone()

    def test_the_types_stand_with_their_facts(self):
        domainschema.apply_schema(self.db)
        rows = self.db.execute(
            "SELECT name, shape, credential_forms, desk_binding"
            " FROM surface_types ORDER BY id").fetchall()
        self.assertEqual([r[0] for r in rows],
                         ["muse", "grok-cli", "grok-build", "grok-bot", "persona"])
        self.assertEqual(rows[0][1:], ("local", "github-device", "Muse"))
        self.assertEqual(rows[2][1:], ("cloud", "cloud-oidc", "Grok Build"))
        self.assertEqual(rows[4][1:], ("persona", "", ""))

    def test_the_standing_rows_are_reread_in_place(self):
        domainschema.apply_schema(self.db)
        muse = self._row("muse")
        self.assertEqual(muse[1:4], ("muse", "Muse", "ViraXVespa"))
        self.assertEqual(muse[4], _HASH_A)
        self.assertEqual(muse[6].isoformat(), "2026-12-28T10:00:00+00:00")
        build = self._row("grok-build")
        self.assertEqual(build[1:4], ("grok-build", "Grok Build", None))
        self.assertEqual(build[5], "user:562959571")
        paw = self._row("graphpaw")
        self.assertEqual(paw[1:3], ("persona", "GraphPaw"))
        self.assertIsNotNone(paw[6])
        # The deliveries stand exactly as they stood:
        # no sender or addressee re-keyed, no mark moved.
        rows = self.db.execute(
            "SELECT desk, sender, addressee, delivered_at IS NOT NULL"
            " FROM deliveries ORDER BY id").fetchall()
        self.assertEqual(rows, [("Refactorer", "muse", "graphpaw", False),
                                ("Muse", "grok-bot", "muse", True)])

    def test_a_row_outside_the_population_takes_no_type(self):
        domainschema.apply_schema(self.db)
        row = self._row("deployment-laptop")
        # Its type stands null until its next declaration
        # names one — the migration invents no kind —
        # and its binding stands as it stood.
        self.assertIsNone(row[1])
        self.assertEqual(row[4], _HASH_D)
        self.assertIsNotNone(row[6])

    def test_the_reference_and_the_refusal_indexes_stand(self):
        domainschema.apply_schema(self.db)
        names = {r[0] for r in self.db.execute(
            "SELECT indexname FROM pg_indexes WHERE tablename = 'surfaces'")}
        self.assertIn("surfaces_type_subject", names)
        self.assertIn("surfaces_type_verifier", names)
        constraints = {r[0] for r in self.db.execute(
            "SELECT conname FROM pg_constraint WHERE conrelid ="
            " 'surfaces'::regclass")}
        self.assertIn("surfaces_type_id_fkey", constraints)
        # A second apply changes nothing that stands.
        before = self.db.execute(
            "SELECT key, type_id, display_name, login FROM surfaces"
            " ORDER BY key").fetchall()
        domainschema.apply_schema(self.db)
        after = self.db.execute(
            "SELECT key, type_id, display_name, login FROM surfaces"
            " ORDER BY key").fetchall()
        self.assertEqual(before, after)


@unittest.skipUnless(DSN, "GAMERIGHT_TEST_POSTGRES_DSN is not set")
class InstanceDeliveryTests(unittest.TestCase):
    """Two instances of the grok-build type at the layer
    grain: a delivery addressed to the second stands in
    the second's pending set alone, and a reply derives
    to the instance that spoke."""

    _scratch = "gr_2766_delivery_test"

    @classmethod
    def setUpClass(cls):
        cls.dsn = scratch_dsn(DSN, cls._scratch)
        create_scratch(DSN, cls._scratch)

    @classmethod
    def tearDownClass(cls):
        drop_scratch(DSN, cls._scratch)

    def setUp(self):
        import psycopg

        self.db = psycopg.connect(self.dsn)
        self.db.execute("DROP SCHEMA public CASCADE")
        self.db.execute("CREATE SCHEMA public")
        self.db.commit()
        domainschema.apply_schema(self.db)
        self.addCleanup(self.db.close)
        self.rows = SurfaceRows(lambda: psycopg.connect(self.dsn))
        build_type = self.rows.type_row("grok-build")
        self.rows.configure("grok-build-2", "cloud", "Grok Build", "cloud-oidc",
                            type_id=build_type["id"],
                            display_name="Grok Build (DepthDriver testing)")
        self.rows.enroll_first_claims("grok-build", subject="user:111",
                                      audience="https://serve",
                                      repos=["github.com/o/r"])
        self.rows.enroll_first_claims("grok-build-2", subject="user:222",
                                      audience="https://serve",
                                      repos=["github.com/o/r"])
        self.rows.enroll_first("muse", verifier_hash=_HASH_A)

    def _reads(self):
        import psycopg

        from gameright.signal.publish.domain_serve_reads import DomainServeReads

        class _Reads(DomainServeReads):
            def _connect(self_inner):
                return psycopg.connect(self.dsn)

        return _Reads()

    def test_a_siblings_deliveries_never_stand_in_the_set(self):
        row = write_delivery(self.db, "desk.notice", "For the second Build.",
                             {}, sender="muse", addressee="grok-build-2")
        self.db.commit()
        reads = self._reads()
        self.assertEqual([r["id"] for r in reads.deliveries("grok-build-2")],
                         [row[0]])
        self.assertEqual(reads.deliveries("grok-build"), [])
        # The desk read stands as the routing resolution:
        # the desk's set carries the row.
        self.assertEqual([r["id"] for r in reads.deliveries("Grok Build")],
                         [row[0]])
        return row

    def test_a_reply_derives_to_the_instance_that_spoke(self):
        row = write_delivery(self.db, "desk.notice", "For the second Build.",
                             {}, sender="muse", addressee="grok-build-2")
        self.db.commit()
        reply = write_delivery(self.db, "desk.notice", "The second answers.",
                               {}, sender="grok-build-2", reply_to=row[0])
        self.db.commit()
        self.assertEqual(reply[8], "muse")
        reads = self._reads()
        self.assertEqual([r["id"] for r in reads.deliveries("muse")],
                         [reply[0]])
        self.assertEqual(reads.deliveries("grok-build"), [])


@unittest.skipUnless(DSN, "GAMERIGHT_TEST_POSTGRES_DSN is not set")
class CoverageTests(unittest.TestCase):
    """Coverage over a planted population: the machinery
    half derived from the layer's own record, the stated
    half open until the surface's uptake speaks."""

    _scratch = "gr_2766_coverage_test"

    @classmethod
    def setUpClass(cls):
        cls.dsn = scratch_dsn(DSN, cls._scratch)
        create_scratch(DSN, cls._scratch)

    @classmethod
    def tearDownClass(cls):
        drop_scratch(DSN, cls._scratch)

    def setUp(self):
        import psycopg

        self.db = psycopg.connect(self.dsn)
        self.db.execute("DROP SCHEMA public CASCADE")
        self.db.execute("CREATE SCHEMA public")
        self.db.commit()
        domainschema.apply_schema(self.db)
        self.addCleanup(self.db.close)
        self.rows = SurfaceRows(lambda: psycopg.connect(self.dsn))
        self.rows.enroll_first("muse", verifier_hash=_HASH_A)
        self.rows.enroll_first("grok-bot", verifier_hash=_HASH_C)
        self.rows.enroll_personas("grok-bot")
        self.db.execute(
            "INSERT INTO surface_observations (worker, kind, summary,"
            " occurred_at, source_key) VALUES ('gr-1', 'started', '',"
            " now(), 'muse:gr-1:started:1')")
        self.db.commit()
        write_delivery(self.db, "desk.notice", "For Bot, standing.",
                       {}, sender="muse", addressee="grok-bot")
        paw = write_delivery(self.db, "desk.notice", "For GraphPaw.",
                             {}, sender="muse", addressee="graphpaw")
        self.db.execute("UPDATE deliveries SET delivered_at = now()"
                        " WHERE id = %s", (paw[0],))
        self.db.commit()

    def _entry(self, coverage, key):
        return next(e for e in coverage if e["key"] == key)

    def _elements(self, coverage, key):
        out = {}
        for name, *rest in self._entry(coverage, key)["elements"]:
            out[name] = rest[0] if name == "routes" else rest
        return out

    def test_the_machinery_half_derives_from_the_record(self):
        coverage = self.rows.coverage()
        muse = self._elements(coverage, "muse")
        self.assertEqual(muse["credential"][0], True)
        routes = muse["routes"]
        self.assertEqual(routes["events"][0], True)
        self.assertEqual(routes["observations"][0], True)
        self.assertEqual(routes["deliveries-read"][0], False)
        # The claims and state forms stand underivable,
        # their ground stated — no layer record stands.
        self.assertIsNone(routes["claims"][0])
        self.assertIsNone(routes["state"][0])
        bot = self._elements(coverage, "grok-bot")
        self.assertEqual(bot["routes"]["deliveries-read"][0], True)
        self.assertEqual(bot["routes"]["deliveries-ack"][0], False)
        paw = self._elements(coverage, "graphpaw")
        # A persona's population is the stated half
        # alone: it holds no credential of its own.
        self.assertEqual(sorted(paw), ["bundle", "cadence"])

    def test_the_stated_half_opens_until_the_uptake_speaks(self):
        coverage = self.rows.coverage()
        muse = self._elements(coverage, "muse")
        self.assertEqual(muse["bundle"][0], False)
        self.assertEqual(muse["cadence"][0], False)
        self.rows.record_uptake("muse", bundle=True, cadence="on the hour")
        muse = self._elements(self.rows.coverage(), "muse")
        self.assertEqual(muse["bundle"][0], True)
        self.assertEqual(muse["cadence"][0], True)
        self.assertIn("on the hour", muse["cadence"][1])


if __name__ == "__main__":
    unittest.main()
