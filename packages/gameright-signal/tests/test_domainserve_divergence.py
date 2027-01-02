"""GR #3146's machinery proof: the divergence cycle
seated as a serve-estate cycle — the divergence
derivation's newly standing instances routed to
their desks as wakes in the layer's standing wake
record, on the SQL Design desk's ruled form (the
bookkeeping in the wake record, keyed on the
instance; the desk derived through the routes join;
form (b) whole-set re-routing refused).

The specimens stand at the estate grain, behaviour
for behaviour: a divergence planted by a design
write alone (a statement landing on the area's own
piece after its account's last write) routes; one
planted by a state write alone (an account standing
against a retired code-map row) routes; a stated
job's step divergence routes at step grain against
its worker; a second cycle over the same standing
routes nothing again; a divergence that closes (the
account rewritten past the design moment) and
re-opens (a new statement after the new account)
routes afresh under its new instance; an area no
door governs routes nowhere and writes nothing; and
a firing under which no divergence stands wakes no
desk. Against the seat's own scratch database, in
the domain suites' form."""
from __future__ import annotations

import unittest

from domainconditionskit import DSN
from domainscratchkit import create_scratch, drop_scratch, scratch_dsn


T_ROW = "2026-12-20T00:00:00Z"
T_ACCOUNT = "2026-12-21T00:00:00Z"
T_OPEN = "2026-12-22T00:00:00Z"
T_REWRITE = "2026-12-23T00:00:00Z"
T_REOPEN = "2026-12-24T00:00:00Z"

# The derivation states its moments in the store's
# own spelling, as the wake record carries them.
T_ROW_ISO = "2026-12-20T00:00:00+00:00"
T_OPEN_ISO = "2026-12-22T00:00:00+00:00"
T_REOPEN_ISO = "2026-12-24T00:00:00+00:00"


@unittest.skipUnless(DSN, "GAMERIGHT_TEST_POSTGRES_DSN is not set")
class DivergenceCyclePostgresTests(unittest.TestCase):

    _scratch = "gr_3146_test_divergence_cycle"

    @classmethod
    def setUpClass(cls):
        cls.dsn = scratch_dsn(DSN, cls._scratch)
        create_scratch(DSN, cls._scratch)

    @classmethod
    def tearDownClass(cls):
        drop_scratch(DSN, cls._scratch)

    def setUp(self):
        import psycopg

        from gameright.doc.designdb import schema as design_schema
        from gameright.doc.designdb import stateschema
        from gameright.signal import domainread, domainschema
        from gameright.signal.publish.domain_serve import DomainServe

        self.db = psycopg.connect(self.dsn)
        for name in ("public", "design", "state"):
            self.db.execute(f"DROP SCHEMA IF EXISTS {name} CASCADE")
            self.db.execute(f"CREATE SCHEMA {name}")
        self.db.commit()
        domainschema.apply_schema(self.db)
        domainread.apply_read_layer(self.db)
        design_schema.apply(self.db)
        stateschema.apply(self.db)
        self.db.commit()
        self.serve = DomainServe(self.dsn)
        self.addCleanup(self.serve.close)
        self.addCleanup(self.db.close)

    # -- fixtures -------------------------------------------------

    def _piece(self, path, stratum="prose"):
        return self.db.execute(
            "INSERT INTO design.pieces (path, stratum)"
            " VALUES (%s, %s) RETURNING id",
            (path, stratum)).fetchone()[0]

    def _routes(self):
        door_piece = self._piece(
            "design/routes.d/specimen-door.md", "fact")
        self.db.execute(
            "INSERT INTO design.routes_doors"
            " (door, piece_id, owner)"
            " VALUES ('specimen-door', %s, 'GameRight')",
            (door_piece,))
        for system in ("specimen area", "retired area"):
            self.db.execute(
                "INSERT INTO design.routes_door_systems"
                " (door, system) VALUES ('specimen-door', %s)",
                (system,))

    def _area(self, slug, system, standing, account_at,
              row_at=T_ROW):
        self.db.execute(
            "INSERT INTO design.codemap_rows"
            " (slug, system, standing, created_at)"
            " VALUES (%s, %s, %s, %s)",
            (slug, system, standing, row_at))
        self.db.execute(
            "INSERT INTO state.editable_areas"
            " (slug, body, updated_at) VALUES (%s, %s, %s)",
            (slug, "the specimen account", account_at))
        return self._piece(f"design/code-map-rows.d/{slug}.md")

    def _statement(self, piece_id, at):
        return self.db.execute(
            "INSERT INTO design.statements"
            " (piece_id, kind, body, created_at)"
            " VALUES (%s, 'note', 'a specimen statement', %s)"
            " RETURNING id",
            (piece_id, at)).fetchone()[0]

    def _design_write_alone(self):
        """Area A: the account stands written before
        the design move; the statement landing on the
        area's own piece is the only later act — the
        divergence opens on a design write alone."""
        self._routes()
        piece = self._area(
            "specimen-area", "specimen area — the specimen",
            "standing", T_ACCOUNT)
        self._statement(piece, T_OPEN)
        self.db.commit()

    def _state_write_alone(self):
        """Area B: the code-map row stands retired;
        the account written against it is the state
        write the divergence opens under."""
        self._routes()
        self._area(
            "retired-area", "retired area — the retired",
            "retired", T_ACCOUNT)
        self.db.commit()

    def _step_grain(self):
        desk = self.db.execute(
            "INSERT INTO workers (name, kind)"
            " VALUES ('GameRight', 'desk') RETURNING id"
        ).fetchone()[0]
        repo = self.db.execute(
            "INSERT INTO repositories (owner, name)"
            " VALUES ('ViraXVespa', 'GameRight') RETURNING id"
        ).fetchone()[0]
        self.db.execute(
            "INSERT INTO assignments (root_worker_id, name,"
            " repository_id, door, seat_cap) VALUES"
            " (%s, 'GameRight', %s, 'signal.domain-consume', 7)",
            (desk, repo))
        # The seat's desk derives through the layer's
        # own chain: the desk stands enrolled under
        # its surface (the enrolment record, the
        # desk's parent stated, the opt-in standing),
        # and the seat's work record carries the desk
        # (standing_workers' legs, read at their
        # faces).
        self.db.execute(
            "INSERT INTO surface_enrolments (surface,"
            " standing, at, source, source_key) VALUES"
            " ('muse', 'enrolled', now(), 'registry',"
            " 'specimen')")
        self.db.execute(
            "INSERT INTO desk_parents (desk_name,"
            " parent_surface, standing, source, source_key)"
            " VALUES ('GameRight', 'muse', 'stated',"
            " 'specimen', 'specimen')")
        self.db.execute(
            "INSERT INTO desk_opt_ins (desk_name,"
            " standing, source, source_key) VALUES"
            " ('GameRight', 'opted-in', 'specimen',"
            " 'specimen')")
        issue = self.db.execute(
            "INSERT INTO issues (repository_id, number,"
            " title, state) VALUES (%s, 3146, 'the"
            " specimen course', 'open') RETURNING id",
            (repo,)).fetchone()[0]
        seat = self.db.execute(
            "INSERT INTO workers (name, kind, parent_id,"
            " assignment_routing, assignment_steps)"
            " VALUES ('gr-3146-seat', 'seat', %s,"
            " 'specimen-routing', 'G') RETURNING id",
            (desk,)).fetchone()[0]
        for ordinal, letter in ((1, "G"), (2, "U")):
            piece = self._piece(f"protocol/units/{letter}.md",
                                "fact")
            self.db.execute(
                "INSERT INTO design.protocol_units"
                " (letter, piece_id, name, tier, ordinal)"
                " VALUES (%s, %s, %s, 'machinery', %s)",
                (letter, piece, letter, ordinal))
        self.db.execute(
            "INSERT INTO design.protocol_routings (name)"
            " VALUES ('specimen-routing')")
        for ordinal, unit in ((1, "G"), (2, "U")):
            self.db.execute(
                "INSERT INTO design.protocol_routing_steps"
                " (routing, ordinal, unit, standing)"
                " VALUES ('specimen-routing', %s, %s,"
                " 'required')",
                (ordinal, unit))
        self.db.execute(
            "INSERT INTO work_records (worker_id,"
            " issue_id, desk) VALUES (%s, %s, 'GameRight')",
            (seat, issue))
        self.db.commit()
        return seat

    def _wakes(self):
        return self.db.execute(
            "SELECT kind, subject, worker_id, refs"
            " FROM wake_entries WHERE kind = 'divergence'"
            " ORDER BY id").fetchall()

    # -- specimens ------------------------------------------------

    def test_design_write_alone_routes(self):
        self._design_write_alone()
        result = self.serve.derive_divergence_cycle()
        self.assertEqual(
            [(g, k, d) for g, k, d, _ in result.routed],
            [("area", "specimen-area", "GameRight")])
        self.assertEqual(result.unrouted, [])
        wakes = self._wakes()
        self.assertEqual(len(wakes), 1)
        kind, subject, worker_id, refs = wakes[0]
        self.assertEqual(subject, "specimen-area")
        self.assertIsNone(worker_id)
        self.assertEqual(refs["area"], "specimen-area")
        self.assertEqual(refs["kind"],
                         "design-moved-after-state")
        self.assertEqual(refs["instance"], T_OPEN_ISO)
        self.assertEqual(refs["door"], "specimen-door")
        self.assertEqual(refs["desk"], "GameRight")
        self.assertEqual(refs["join"], "routes-join")
        # The wake's notice stands in the layer's
        # record, fired inside the write's transaction.
        notices = self.db.execute(
            "SELECT count(*) FROM notices"
            " WHERE channel = 'gameright_wake'"
            " AND payload LIKE '%specimen-area%'").fetchone()
        self.assertEqual(notices[0], 1)

    def test_state_write_alone_routes(self):
        self._state_write_alone()
        result = self.serve.derive_divergence_cycle()
        self.assertEqual(
            [(g, k, d) for g, k, d, _ in result.routed],
            [("area", "retired-area", "GameRight")])
        wakes = self._wakes()
        self.assertEqual(len(wakes), 1)
        self.assertEqual(wakes[0][3]["kind"],
                         "state-without-design")
        self.assertEqual(wakes[0][3]["instance"], T_ROW_ISO)

    def test_step_grain_routes_against_its_worker(self):
        seat = self._step_grain()
        result = self.serve.derive_divergence_cycle()
        self.assertEqual(
            [(g, k, d) for g, k, d, _ in result.routed],
            [("step", "gr-3146-seat", "GameRight")])
        wakes = self._wakes()
        self.assertEqual(len(wakes), 1)
        kind, subject, worker_id, refs = wakes[0]
        self.assertEqual(worker_id, seat)
        self.assertEqual(refs["kind"],
                         "required-step-unrecorded")
        self.assertEqual(refs["routing"], "specimen-routing")
        self.assertEqual(refs["unit"], "U")
        self.assertEqual(refs["join"],
                         "standing-workers-desk")

    def test_second_cycle_routes_nothing_again(self):
        self._design_write_alone()
        self._step_grain()
        first = self.serve.derive_divergence_cycle()
        self.assertEqual(len(first.routed), 2)
        second = self.serve.derive_divergence_cycle()
        self.assertEqual(second.routed, [])
        self.assertEqual(second.deduped, 2)
        self.assertEqual(len(self._wakes()), 2)

    def test_close_and_reopen_routes_afresh(self):
        self._design_write_alone()
        first = self.serve.derive_divergence_cycle()
        self.assertEqual(len(first.routed), 1)
        # The account rewritten past the design moment:
        # the divergence closes, and the cycle routes
        # nothing for it.
        self.db.execute(
            "UPDATE state.editable_areas SET updated_at = %s"
            " WHERE slug = 'specimen-area'", (T_REWRITE,))
        self.db.commit()
        closed = self.serve.derive_divergence_cycle()
        self.assertEqual(closed.routed, [])
        self.assertEqual(closed.deduped, 0)
        # A new statement after the new account stamp:
        # a new instance, routed afresh.
        piece = self.db.execute(
            "SELECT id FROM design.pieces"
            " WHERE path ="
            " 'design/code-map-rows.d/specimen-area.md'"
        ).fetchone()[0]
        self._statement(piece, T_REOPEN)
        self.db.commit()
        reopened = self.serve.derive_divergence_cycle()
        self.assertEqual(len(reopened.routed), 1)
        wakes = self._wakes()
        self.assertEqual(len(wakes), 2)
        self.assertEqual(wakes[1][3]["instance"], T_REOPEN_ISO)

    def test_ungoverned_area_routes_nowhere(self):
        piece = self._area(
            "orphan-area", "orphan area — the ungoverned",
            "standing", T_ACCOUNT)
        self._statement(piece, T_OPEN)
        self.db.commit()
        result = self.serve.derive_divergence_cycle()
        self.assertEqual(result.routed, [])
        self.assertEqual(
            [(g, k) for g, k, _ in result.unrouted],
            [("area", "orphan-area")])
        self.assertEqual(self._wakes(), [])

    def test_no_divergence_wakes_no_desk(self):
        self._routes()
        result = self.serve.derive_divergence_cycle()
        self.assertEqual(result.routed, [])
        self.assertEqual(result.deduped, 0)
        self.assertEqual(result.unrouted, [])
        self.assertEqual(self._wakes(), [])

    def test_wake_object_check_stands_in_its_widened_form(self):
        # An area-grain divergence row carries no
        # object; a row carrying two objects is
        # refused by the same check.
        self.db.execute(
            "INSERT INTO wake_entries (kind, subject)"
            " VALUES ('divergence', 'specimen-area')")
        self.db.commit()
        import psycopg
        with self.assertRaises(psycopg.errors.CheckViolation):
            self.db.execute(
                "INSERT INTO wake_entries"
                " (kind, subject, issue_id, worker_id)"
                " VALUES ('divergence', 'x', 1, 1)")
        self.db.rollback()


if __name__ == "__main__":
    unittest.main()
