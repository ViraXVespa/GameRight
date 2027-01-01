from __future__ import annotations

import os
import unittest

DSN_ENV = "GAMERIGHT_TEST_POSTGRES_DSN"


class DeskEnrolmentAssetsPostgresTests(unittest.TestCase):
    """GR #3074's two shapes, proved against a scratch
    database: desk enrolment as a derivation (the
    registration records carried in by the populate
    leg's act, enrolment read back from the derived
    set — automatic under the Author's house setting,
    opt-in by absence's default, the exclusion
    overriding both modes and lifting by its own
    row), and the identity assets record (subjects
    under the registry's foreign key, provenance as
    source + digest, standing the latest per subject
    and kind by fetched_at then row id), with the
    owner identity standing as its own registry
    record and the owner check reading it. The class
    stands only where ``GAMERIGHT_TEST_POSTGRES_DSN``
    names a reachable server the run may create a
    scratch database on; elsewhere it skips with the
    reason named, in the standing form."""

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
            raise unittest.SkipTest(
                "psycopg is not installed — the postgres extra is the cure")
        try:
            maint = psycopg.connect(dsn, connect_timeout=5, autocommit=True)
        except Exception as exc:
            raise unittest.SkipTest(
                f"the named Postgres server does not answer: {exc}")
        import uuid

        cls._scratch = f"gr_3074_test_{uuid.uuid4().hex[:12]}"
        create = psycopg.sql.SQL("CREATE DATABASE {}")
        maint.execute(create.format(psycopg.sql.Identifier(cls._scratch)))
        maint.close()
        cls._maint_dsn = dsn
        cls.dsn = conninfo.make_conninfo(dsn, dbname=cls._scratch)

    @classmethod
    def tearDownClass(cls):
        import psycopg

        maint = psycopg.connect(
            cls._maint_dsn, connect_timeout=5, autocommit=True)
        maint.execute(
            "SELECT pg_terminate_backend(pid) FROM pg_stat_activity"
            " WHERE datname = %s", (cls._scratch,))
        drop = psycopg.sql.SQL("DROP DATABASE IF EXISTS {}")
        maint.execute(drop.format(psycopg.sql.Identifier(cls._scratch)))
        maint.close()

    def setUp(self):
        import psycopg

        from gameright.signal.domainschema import apply_schema
        from gameright.signal.domainread.refresh import apply_read_layer

        self.db = psycopg.connect(self.dsn)
        self.db.execute("DROP SCHEMA public CASCADE")
        self.db.execute("CREATE SCHEMA public")
        self.db.commit()
        apply_schema(self.db)
        apply_read_layer(self.db)
        # The parents' enrolment standings, on the
        # record in its own form: muse and grok-build
        # stand enrolled; grok-cli stands nowhere.
        for surface in ("muse", "grok-build"):
            self.db.execute(
                "INSERT INTO surface_enrolments"
                " (surface, standing, at, source, source_key)"
                " VALUES (%s, 'enrolled', now(), 'registry', %s)",
                (surface, f"registry:{surface}:enrolled:test"))
        # The corpus ground the assignment record
        # reads: the one repository a test desk owns.
        self.db.execute(
            "INSERT INTO repositories (owner, name)"
            " VALUES ('ViraXVespa', 'GameRight')"
            " ON CONFLICT (owner, name) DO NOTHING")
        self.db.commit()

    def tearDown(self):
        self.db.close()

    # -- helpers -------------------------------------------------

    def _enrolled(self):
        return {
            row[0]: (row[1], row[2]) for row in self.db.execute(
                "SELECT desk_name, parent_surface, via"
                " FROM standing_enrolled_desks").fetchall()}

    def _reconcile(self, desks, modes=None, exclusions=None):
        from gameright.signal.domaininit import carry_desk_declaration

        manifest = carry_desk_declaration(
            self.db, desks, parent_modes=modes,
            desk_exclusions=exclusions)
        self.db.commit()
        return manifest

    _HOUSE_DESKS = [
        {"name": "GameRight", "repo": "ViraXVespa/GameRight",
         "parent": "muse"},
        {"name": "SQL Design", "parent": "muse"},
        {"name": "Main Chat", "parent": "muse"},
    ]

    # -- the derivation ------------------------------------------

    def test_automatic_parent_enrols_every_registered_desk(self):
        manifest = self._reconcile(
            self._HOUSE_DESKS, modes={"muse": "automatic"})
        enrolled = self._enrolled()
        self.assertEqual(
            set(enrolled), {"GameRight", "SQL Design", "Main Chat"})
        for desk in enrolled:
            self.assertEqual(enrolled[desk], ("muse", "automatic"))
        acts = {e["desk"]: e["act"] for e in manifest["entries"]}
        self.assertEqual(set(acts), set(enrolled))
        # Enrolment is no row: the derived set stands
        # while no enrolment table carries the desks —
        # the records carry links and the one mode.
        self.assertEqual(
            self.db.execute(
                "SELECT count(*) FROM desk_parents").fetchone()[0], 3)
        self.assertEqual(
            self.db.execute(
                "SELECT mode FROM desk_parent_modes"
                " WHERE parent_surface = 'muse'").fetchone()[0],
            "automatic")

    def test_reconcile_is_idempotent(self):
        self._reconcile(self._HOUSE_DESKS, modes={"muse": "automatic"})
        manifest = self._reconcile(
            self._HOUSE_DESKS, modes={"muse": "automatic"})
        self.assertEqual(
            manifest["enrolment"]["appended"],
            {"links": 0, "modes": 0, "opt_ins": 0,
             "exclusions": 0, "closed": 0})
        for entry in manifest["entries"]:
            self.assertEqual(entry["act"], "already-standing")

    def test_mode_default_is_absence(self):
        # grok-build carries no mode row anywhere in
        # this test: the derivation reads opt-in from
        # the absence, and the desk stands out until
        # its own opt-in lands.
        desks = [{"name": "Build Desk", "parent": "grok-build"}]
        self._reconcile(desks)
        self.assertEqual(
            self.db.execute(
                "SELECT count(*) FROM standing_parent_modes"
                " WHERE parent_surface = 'grok-build'"
            ).fetchone()[0], 0)
        self.assertNotIn("Build Desk", self._enrolled())
        self._reconcile(
            [{"name": "Build Desk", "parent": "grok-build",
              "opted_in": True}])
        self.assertEqual(
            self._enrolled()["Build Desk"], ("grok-build", "opt-in"))

    def test_unenrolled_parent_enrols_nothing(self):
        # grok-cli stands nowhere on the enrolment
        # record: even an automatic mode stated for it
        # derives nothing — the parent's standing is
        # the derivation's first term.
        desks = [{"name": "CLI Desk", "parent": "grok-cli"}]
        manifest = self._reconcile(desks, modes={"grok-cli": "automatic"})
        self.assertNotIn("CLI Desk", self._enrolled())
        self.assertEqual(
            [h["desk"] for h in manifest["held_out"]], ["CLI Desk"])

    def test_unregistered_desk_derives_nothing(self):
        manifest = self._reconcile([{"name": "Orphan Desk"}])
        self.assertNotIn("Orphan Desk", self._enrolled())
        self.assertEqual(manifest["held_out"][0]["act"], "unregistered")
        self.assertEqual(
            self.db.execute(
                "SELECT count(*) FROM assignments"
                " WHERE name = 'Orphan Desk'").fetchone()[0], 0)

    def test_exclusion_overrides_and_lifts_by_its_own_row(self):
        self._reconcile(self._HOUSE_DESKS, modes={"muse": "automatic"})
        self.assertIn("SQL Design", self._enrolled())
        # The exclusion, stood by an act of its own
        # (the testing hold the ruling names): the
        # desk stands out under the automatic mode,
        # its siblings stand in.
        from gameright.signal.domainassign.enrolment import (
            EnrolmentDeclaration, carry_enrolment)
        carry_enrolment(
            self.db,
            EnrolmentDeclaration(exclusions=(
                ("SQL Design", "held out for testing"),)),
            source="specimen")
        self.db.commit()
        enrolled = self._enrolled()
        self.assertNotIn("SQL Design", enrolled)
        self.assertIn("Main Chat", enrolled)
        self.assertIn("GameRight", enrolled)
        # The reconcile on the exclusion: the desk's
        # entries are removed, its root stands.
        manifest = self._reconcile(
            self._HOUSE_DESKS, modes={"muse": "automatic"})
        held = {h["desk"]: h for h in manifest["held_out"]}
        self.assertEqual(held["SQL Design"]["act"], "held-out")
        self.assertEqual(
            self.db.execute(
                "SELECT standing FROM workers"
                " WHERE name = 'SQL Design' AND parent_id IS NULL"
            ).fetchone()[0], "open")
        # The lift is a row of the exclusion record's
        # own: appended, and the desk derives again —
        # the declaration's silence never lifted it,
        # because the declaration never stood it.
        self.db.execute(
            "INSERT INTO desk_exclusions"
            " (desk_name, standing, reason, source, source_key)"
            " VALUES ('SQL Design', 'lifted', '', 'specimen',"
            " 'specimen:lift:1')")
        self.db.commit()
        self.assertIn("SQL Design", self._enrolled())

    def test_parenting_reads_the_derived_set(self):
        self._reconcile(self._HOUSE_DESKS, modes={"muse": "automatic"})
        roots = {
            row[1]: row[0] for row in self.db.execute(
                "SELECT id, name FROM workers"
                " WHERE parent_id IS NULL AND kind = 'desk'").fetchall()}
        for desk in ("SQL Design", "Main Chat"):
            self.db.execute(
                "INSERT INTO workers (name, kind, standing, parent_id)"
                " VALUES (%s, 'worker', 'open', %s)",
                (f"specimen-under-{desk}", roots[desk]))
        self.db.commit()
        resolved = {
            row[0]: row[1] for row in self.db.execute(
                "SELECT name, desk_name FROM standing_workers"
                " WHERE name LIKE 'specimen-under-%'").fetchall()}
        self.assertEqual(resolved, {
            "specimen-under-SQL Design": "SQL Design",
            "specimen-under-Main Chat": "Main Chat",
        })
        self.db.execute(
            "DELETE FROM workers WHERE name LIKE 'specimen-under-%'")
        self.db.commit()

    # -- the assets record ----------------------------------------

    def test_assets_standing_is_latest_with_stated_tiebreak(self):
        from gameright.signal.domainread.reads import (
            read_identity_assets)
        from gameright.signal.domainwrite.assets import append_asset

        mark_v1 = b"<svg>v1</svg>"
        mark_v2 = b"<svg>v2</svg>"
        append_asset(self.db, "muse", "vendor-mark", "image/svg+xml",
                     mark_v1, "https://anthropic.com/press-kit")
        append_asset(self.db, "owner", "github-avatar", "image/jpeg",
                     b"\xff\xd8avatar", "https://api.github.com/users/ViraXVespa")
        self.db.commit()
        assets = {(a["subject"], a["kind"]): a
                  for a in read_identity_assets(self.db)}
        self.assertEqual(assets[("muse", "vendor-mark")]["body"], mark_v1)
        import hashlib
        self.assertEqual(
            assets[("muse", "vendor-mark")]["digest"],
            hashlib.sha256(mark_v1).hexdigest())
        # A refresh appends: the newer row stands,
        # the record keeps both.
        append_asset(self.db, "muse", "vendor-mark", "image/svg+xml",
                     mark_v2, "https://anthropic.com/press-kit")
        self.db.commit()
        assets = {(a["subject"], a["kind"]): a
                  for a in read_identity_assets(self.db)}
        self.assertEqual(assets[("muse", "vendor-mark")]["body"], mark_v2)
        self.assertEqual(
            self.db.execute(
                "SELECT count(*) FROM identity_assets"
                " WHERE subject_key = 'muse'").fetchone()[0], 2)

    def test_asset_subject_must_stand_in_the_registry(self):
        from gameright.signal.domainwrite.assets import (
            AssetRecordError, append_asset)

        with self.assertRaises(AssetRecordError):
            append_asset(self.db, "no-such-key", "vendor-mark",
                         "image/svg+xml", b"<svg/>", "nowhere")
        self.db.rollback()

    # -- the owner identity ---------------------------------------

    def test_owner_record_stands_and_the_check_reads_it(self):
        row = self.db.execute(
            "SELECT t.name, s.login FROM surfaces s"
            " JOIN surface_types t ON t.id = s.type_id"
            " WHERE s.key = 'owner'").fetchone()
        self.assertEqual(row, ("owner", "ViraXVespa"))

        import tempfile
        from pathlib import Path

        from gameright.signal.surfaceauth.registry import (
            SurfaceRegistry, SurfaceRows, save_app)

        tmp = Path(tempfile.mkdtemp())
        # The App file names a different owner: the
        # check's ground is the record, not the file.
        save_app(tmp, "client", "secret", "NotTheRecordedOwner")
        rows = SurfaceRows(lambda: __import__("psycopg").connect(self.dsn))
        registry = SurfaceRegistry(rows, tmp / "gameright-signal-app.json")
        self.assertEqual(registry.owner_login(), "ViraXVespa")
        registry._attested_login = lambda token, now: "ViraXVespa"
        self.assertTrue(registry.owner_attested("token"))
        registry._attested_login = lambda token, now: "SomeoneElse"
        self.assertFalse(registry.owner_attested("token"))


if __name__ == "__main__":
    unittest.main()
