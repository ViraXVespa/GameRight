"""GR #3148's machinery proof: the State-derived
standing — a branch family in the conditions
composition whose arms read State's divergence
derivations in place (state.area_divergences,
state.step_divergences, GR #3071's family), picture
a divergence standing open past the branch's bound
(one hour, declared in the branch's own module) in
standing_conditions, and stand charged by the
estate's condition route: the area instances to
their door's owner through the routes join, the
worker instances to the worker's desk in the
standing workers form.

The specimens plant the crossings in the derived
views' inputs, in the family's forms: an account
written and a design statement landed after it on
the area's own piece (the area grain's design
move), a codemap row retired under a standing
account, a worker record standing in its form past
the bound with a stated routing's required steps
unrecorded (the step grain). The negatives stand
beside them: a divergence inside its bound
pictures nothing, an area in agreement pictures
nothing, the step kinds the derivation itself
states as no defect picture nothing, and an area
whose system names no door stands pictured and
unrouted, counted with its ground. Against the
seat's own scratch database, with the domain,
design and State schemas applied whole."""
from __future__ import annotations

import unittest

from domainconditionskit import DSN
from domainscratchkit import create_scratch, drop_scratch, scratch_dsn
from gameright.signal import domainread, domainschema
from gameright.signal.publish.domain_serve_conditionroute import (
    ROUTED_KINDS,
)


@unittest.skipUnless(DSN, "GAMERIGHT_TEST_POSTGRES_DSN is not set")
class StateDivergenceStandingPostgresTests(unittest.TestCase):

    _scratch = "gr_3148_test_divergence"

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

        self.db = psycopg.connect(self.dsn)
        self.db.execute("DROP SCHEMA public CASCADE")
        self.db.execute("CREATE SCHEMA public")
        self.db.execute("DROP SCHEMA IF EXISTS design CASCADE")
        self.db.execute("DROP SCHEMA IF EXISTS state CASCADE")
        self.db.commit()
        domainschema.apply_schema(self.db)
        design_schema.apply(self.db)
        self.db.commit()
        stateschema.apply(self.db)
        self.db.commit()
        domainread.apply_read_layer(self.db)
        self._fixtures()
        self.addCleanup(self.db.close)

    # -- fixtures --

    def _fixtures(self):
        db = self.db
        self.repo = db.execute(
            "INSERT INTO repositories (owner, name)"
            " VALUES ('ViraXVespa', 'GameRight') RETURNING id"
        ).fetchone()[0]
        self.desk = db.execute(
            "INSERT INTO workers (name, kind)"
            " VALUES ('GameRight', 'desk') RETURNING id"
        ).fetchone()[0]
        db.execute(
            "INSERT INTO assignments (root_worker_id, name,"
            " repository_id, door, seat_cap) VALUES"
            " (%s, 'GameRight', %s, 'doc.state-areas', 7)",
            (self.desk, self.repo),
        )
        # The routes family: the doc door, owned by
        # GameRight, claiming the specimen system.
        piece = db.execute(
            "INSERT INTO design.pieces (path, stratum)"
            " VALUES ('design/routes.md', 'fact')"
            " RETURNING id").fetchone()[0]
        db.execute(
            "INSERT INTO design.routes_doors"
            " (door, piece_id, owner, level)"
            " VALUES ('doc', %s, 'GameRight', 'harness')",
            (piece,),
        )
        db.execute(
            "INSERT INTO design.routes_door_systems"
            " (door, system, ordinal)"
            " VALUES ('doc', 'specimen systems', 0)")
        # The desk stands enrolled in the record's own
        # form (GR #3074): registered under muse, muse
        # enrolled, its mode automatic — a bare workers
        # row enrols nothing.
        db.execute(
            "INSERT INTO surface_enrolments"
            " (surface, standing, at, source, source_key)"
            " VALUES ('muse', 'enrolled', now(), 'registry',"
            " 'registry:muse:enrolled:read-test')"
            " ON CONFLICT (source_key) DO NOTHING")
        db.execute(
            "INSERT INTO desk_parents"
            " (desk_name, parent_surface, standing, source,"
            " source_key)"
            " VALUES ('GameRight', 'muse', 'stated', 'declaration',"
            " 'declaration:link:GameRight')"
            " ON CONFLICT (source_key) DO NOTHING")
        db.execute(
            "INSERT INTO desk_parent_modes"
            " (parent_surface, mode, source, source_key)"
            " VALUES ('muse', 'automatic', 'declaration',"
            " 'declaration:mode:muse')"
            " ON CONFLICT (source_key) DO NOTHING")
        db.commit()

    def _area(self, slug="specimen-area",
              system="specimen systems",
              row_hours=3.0, account_hours=None,
              statement_hours=None):
        """One area planted in the derivations' inputs:
        its codemap row, its account where one stands,
        and a design statement on its own piece where
        the planting calls for the design move — each
        stamp aged as the specimen states."""
        db = self.db
        row = db.execute(
            "INSERT INTO design.codemap_rows"
            " (slug, system, standing, created_at) VALUES"
            " (%s, %s, 'standing',"
            "  clock_timestamp() - (%s * interval '1 hour'))"
            " RETURNING id",
            (slug, system + " — the fixture system",
             row_hours),
        ).fetchone()[0]
        if account_hours is not None:
            db.execute(
                "INSERT INTO state.editable_areas"
                " (slug, body, updated_at) VALUES (%s, %s,"
                "  clock_timestamp()"
                "  - (%s * interval '1 hour'))",
                (slug, "the specimen account",
                 account_hours),
            )
        if statement_hours is not None:
            piece = db.execute(
                "INSERT INTO design.pieces (path, stratum)"
                " VALUES (%s, 'fact') RETURNING id",
                (f"design/code-map-rows.d/{slug}.md",),
            ).fetchone()[0]
            db.execute(
                "INSERT INTO design.statements"
                " (piece_id, kind, body, created_at)"
                " VALUES (%s, 'note', 'the design move',"
                "  clock_timestamp()"
                "  - (%s * interval '1 hour'))",
                (piece, statement_hours),
            )
        db.commit()
        return row

    def _conditions(self):
        return self.db.execute(
            "SELECT condition, \"table\", row_id, key,"
            " ground, since FROM standing_conditions"
            " WHERE condition = 'state-divergence-standing'"
            " ORDER BY key").fetchall()

    def _serve(self):
        from gameright.signal.publish.domain_serve import (
            DomainServe,
        )

        serve = DomainServe(self.dsn)
        self.addCleanup(serve.close)
        return serve

    def _deliveries(self):
        return self.db.execute(
            "SELECT desk, kind, summary, ask, refs"
            " FROM deliveries ORDER BY id").fetchall()

    # -- the area grain --

    def test_an_aged_area_divergence_pictures_with_its_ground(self):
        self._area(account_hours=3.0, statement_hours=2.0)
        rows = self._conditions()
        self.assertEqual(len(rows), 1)
        condition, table, row_id, key, ground, since = rows[0]
        self.assertEqual(table, "area_divergences")
        self.assertEqual(key, "specimen-area")
        # The ground states the derivation's own
        # ground, the bound, and the area's door.
        self.assertIn("account's currency is in doubt",
                      ground)
        self.assertIn("one hour", ground)
        self.assertIn("its door is doc", ground)
        # The instance's since is the design move's
        # moment — the later side of the disagreement.
        moved = self.db.execute(
            "SELECT created_at FROM design.statements"
        ).fetchone()[0]
        self.assertEqual(since, moved)

    def test_a_fresh_area_divergence_pictures_nothing(self):
        self._area(account_hours=0.5, statement_hours=0.25)
        self.assertEqual(self._conditions(), [])

    def test_an_area_in_agreement_pictures_nothing(self):
        self._area(account_hours=3.0)
        self.assertEqual(self._conditions(), [])

    def test_an_account_against_a_retired_row_pictures(self):
        row = self._area(account_hours=2.5)
        # The row restates as retired after the
        # account stands: the disagreement opens at
        # the later side — the retirement, two hours
        # back — not at the account's older write.
        self.db.execute(
            "INSERT INTO design.codemap_rows"
            " (slug, system, standing, created_at) VALUES"
            " ('specimen-area',"
            "  'specimen systems — the fixture system',"
            "  'retired',"
            "  clock_timestamp() - interval '2 hours')")
        self.db.commit()
        rows = self._conditions()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0][3], "specimen-area")
        self.assertIn("stands retired", rows[0][4])
        retired = self.db.execute(
            "SELECT max(created_at) FROM design.codemap_rows"
            " WHERE slug = 'specimen-area'").fetchone()[0]
        self.assertEqual(rows[0][5], retired)
        self.assertNotEqual(rows[0][2], row)

    # -- the step grain --

    def _routing(self, routing, steps):
        self.db.execute(
            "INSERT INTO design.protocol_routings (name)"
            " VALUES (%s) ON CONFLICT (name) DO NOTHING",
            (routing,),
        )
        for unit in {unit for unit, _ in steps}:
            piece = self.db.execute(
                "INSERT INTO design.pieces (path, stratum)"
                " VALUES (%s, 'fact') RETURNING id",
                (f"protocol/{unit}.md",),
            ).fetchone()[0]
            self.db.execute(
                "INSERT INTO design.protocol_units"
                " (letter, piece_id, name, tier, ordinal)"
                " VALUES (%s, %s, %s, 'machinery', 0)"
                " ON CONFLICT (letter) DO NOTHING",
                (unit, piece, unit),
            )
        for ordinal, (unit, standing) in enumerate(steps):
            self.db.execute(
                "INSERT INTO design.protocol_routing_steps"
                " (routing, ordinal, unit, standing)"
                " VALUES (%s, %s, %s, %s)",
                (routing, ordinal, unit, standing),
            )
        self.db.commit()

    def _stepped_worker(self, name, routing, steps,
                        record_hours=2.0):
        worker = self.db.execute(
            "INSERT INTO workers"
            " (name, kind, parent_id, standing, alive,"
            "  last_seen, assignment_routing,"
            "  assignment_steps, sys_period)"
            " VALUES (%s, 'seat', %s, 'open', TRUE,"
            "  clock_timestamp(), %s, %s,"
            "  tstzrange(clock_timestamp()"
            "            - (%s * interval '1 hour'),"
            "            NULL, '[)'))"
            " RETURNING id",
            (name, self.desk, routing, steps, record_hours),
        ).fetchone()[0]
        self.db.commit()
        return worker

    def test_an_aged_required_step_pictures_once_per_worker(self):
        self._routing(
            "whole-course",
            [(u, "required") for u in "GUIPD"])
        self._stepped_worker(
            "gr-stepped-seat", "whole-course", "UG")
        rows = self._conditions()
        self.assertEqual(len(rows), 1)
        condition, table, row_id, key, ground, since = rows[0]
        self.assertEqual(table, "workers")
        self.assertEqual(key, "gr-stepped-seat")
        # One row for the worker, naming every
        # required step its record lacks.
        self.assertIn("I, P, D", ground)
        self.assertIn("statement 121", ground)

    def test_a_fresh_worker_record_pictures_no_step_condition(self):
        self._routing(
            "whole-course",
            [(u, "required") for u in "GUIPD"])
        self._stepped_worker(
            "gr-stepped-seat", "whole-course", "UG",
            record_hours=0.25)
        self.assertEqual(self._conditions(), [])

    def test_the_cleared_step_kinds_picture_nothing(self):
        # The expected kind: a deviation stated, not
        # a defect. The unstated kind: neither. The
        # derivation's own grounds clear both, and
        # the branch pictures neither.
        self._routing(
            "specimen-expected", [("U", "expected")])
        self._stepped_worker(
            "gr-deviating-seat", "specimen-expected", None)
        self._stepped_worker(
            "gr-unstated-seat", "specimen-expected", "E")
        self.assertEqual(self._conditions(), [])

    # -- the route --

    def test_the_route_charges_the_areas_door_owner(self):
        self._area(account_hours=3.0, statement_hours=2.0)
        serve = self._serve()
        result = serve.derive_condition_route_cycle()
        rows = self._deliveries()
        self.assertEqual(len(rows), 1)
        desk, kind, summary, ask, refs = rows[0]
        self.assertEqual(desk, "GameRight")
        self.assertEqual(kind, "condition.routed")
        self.assertEqual(
            ask, ROUTED_KINDS["state-divergence-standing"])
        self.assertEqual(refs["condition"],
                         "state-divergence-standing")
        self.assertEqual(refs["table"], "area_divergences")
        self.assertEqual(refs["key"], "specimen-area")
        self.assertEqual(refs["join"], "routes-join")
        self.assertEqual(
            [(r[0], r[2]) for r in result.routed],
            [("state-divergence-standing", "GameRight")])
        # The second cycle dedupes against the
        # standing charge.
        second = serve.derive_condition_route_cycle()
        self.assertEqual(second.routed, [])
        self.assertEqual(second.deduped, 1)
        self.assertEqual(len(self._deliveries()), 1)

    def test_the_route_charges_the_stepped_workers_desk(self):
        self._routing(
            "whole-course",
            [(u, "required") for u in "GUIPD"])
        self._stepped_worker(
            "gr-stepped-seat", "whole-course", "UG")
        serve = self._serve()
        result = serve.derive_condition_route_cycle()
        rows = self._deliveries()
        self.assertEqual(len(rows), 1)
        desk, kind, summary, ask, refs = rows[0]
        self.assertEqual(desk, "GameRight")
        self.assertEqual(refs["table"], "workers")
        self.assertEqual(refs["key"], "gr-stepped-seat")
        self.assertEqual(refs["join"],
                         "standing-workers-desk")

    def test_an_area_with_no_door_stands_unrouted(self):
        self._area(slug="doorless-area",
                   system="doorless systems",
                   account_hours=3.0, statement_hours=2.0)
        rows = self._conditions()
        self.assertEqual(len(rows), 1)
        self.assertIn("no door stands", rows[0][4])
        serve = self._serve()
        result = serve.derive_condition_route_cycle()
        self.assertEqual(self._deliveries(), [])
        self.assertEqual(result.routed, [])
        self.assertEqual(
            [(u[0], u[1]) for u in result.unrouted],
            [("state-divergence-standing", "doorless-area")])


if __name__ == "__main__":
    unittest.main()
