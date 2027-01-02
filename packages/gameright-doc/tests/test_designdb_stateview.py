"""The State schema's composed view and divergence
derivation (GR #3071), against a scratch PostgreSQL the
caller stands: the DSN stands in
GAMERIGHT_TEST_POSTGRES_DSN, and the whole module skips
where it does not — the PG families' standing form. Each
case drops and re-applies both schemas fresh, stands a
minimal worker record of the layer's shape (its stated
steps and routing columns alone — the step grain reads
the record in place), and stands its code-map rows
through the family's own row write.

The pinned behaviour: the derivation stands as two views
and no new table; an area whose design record stands
still after its account reads current, stated through
the face as the derivation's answer; a design restatement
after the account's stamp, and a statement on the area's
own piece after it, each read back as a
design-moved-after-state row carrying both moments; an
account against a retired row reads state-without-design;
the step grain reads empty where no job states a routing,
and on a scratch population states statement 121's three
forms — a required step unrecorded (defective), an
expected step unrecorded (a deviation, not a defect), and
a stated step the routing does not state (neither); the
composed view answers for a specimen area from the three
sources, with the as-of moment derived from the sources'
own stamps; and no notice trigger stood on any state
table in this step's form — the state notice has since
landed (GR #3072) as the schema's one trigger, on the
editable areas alone, and the standing-form cases below
pin it as it now stands.
"""
from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

DSN = os.environ.get("GAMERIGHT_TEST_POSTGRES_DSN")

try:
    import psycopg  # noqa: F401

    HAVE_DRIVER = True
except ImportError:
    HAVE_DRIVER = False

SYSTEM = "area fixture — the first area"
SYSTEM_RESTATED = "area fixture — the first area, restated"
SLUG = "area-fixture"
CORE_SYSTEM = "gameright-core — the core package"
CORE_SLUG = "gameright-core"
PAST = "2020-01-01T00:00:00Z"
FUTURE = "2999-01-01T00:00:00Z"


@unittest.skipUnless(HAVE_DRIVER and DSN,
                     "needs GAMERIGHT_TEST_POSTGRES_DSN")
class StateViewTests(unittest.TestCase):
    def setUp(self):
        from gameright.doc.designdb import (
            codemaprows,
            schema,
            stateareas,
            stateschema,
            stateview,
            stateworking,
            store,
        )

        self.codemaprows = codemaprows
        self.stateareas = stateareas
        self.stateview = stateview
        self.stateworking = stateworking
        self.store = store
        self.conn = store.connect(DSN)
        self.conn.autocommit = True
        with self.conn.cursor() as cur:
            cur.execute("DROP SCHEMA IF EXISTS state CASCADE")
            cur.execute(
                f"DROP SCHEMA IF EXISTS {schema.SCHEMA} CASCADE"
            )
            cur.execute("DROP TABLE IF EXISTS public.workers")
            cur.execute(
                "CREATE TABLE public.workers ("
                "id BIGINT GENERATED ALWAYS AS IDENTITY "
                "PRIMARY KEY, name TEXT NOT NULL, "
                "assignment_steps TEXT, assignment_routing TEXT)"
            )
        schema.apply(self.conn)
        stateschema.apply(self.conn)

    def tearDown(self):
        self.conn.close()

    # -- fixtures -------------------------------------------------

    def _stand_row(self, system=SYSTEM, live="`src/a.py`"):
        with self.conn.transaction():
            return self.codemaprows.write_row(
                self.conn, system, live
            )

    def _write(self, slug, body, stamp=None):
        with self.conn.transaction():
            area = self.stateareas.write_area(
                self.conn, slug, body
            )
            if stamp is not None:
                with self.conn.cursor() as cur:
                    cur.execute(
                        "UPDATE state.editable_areas SET "
                        "updated_at = %s WHERE slug = %s",
                        (stamp, slug),
                    )
                area = self.stateareas.read_area(self.conn, slug)
            return area

    def _plant_statement(self, slug, body="A planted statement.",
                         created_at=None):
        with self.conn.cursor() as cur:
            cur.execute(
                "INSERT INTO design.pieces (path, stratum) "
                "VALUES (%s, 'prose') RETURNING id",
                (f"design/code-map-rows.d/{slug}.md",),
            )
            piece_id = cur.fetchone()[0]
            if created_at is None:
                cur.execute(
                    "INSERT INTO design.statements "
                    "(piece_id, kind, body) VALUES "
                    "(%s, 'note', %s) RETURNING id",
                    (piece_id, body),
                )
            else:
                cur.execute(
                    "INSERT INTO design.statements "
                    "(piece_id, kind, body, created_at) VALUES "
                    "(%s, 'note', %s, %s) RETURNING id",
                    (piece_id, body, created_at),
                )
            return cur.fetchone()[0]

    def _plant_worker(self, name, steps, routing):
        with self.conn.cursor() as cur:
            cur.execute(
                "INSERT INTO public.workers "
                "(name, assignment_steps, assignment_routing) "
                "VALUES (%s, %s, %s)",
                (name, steps, routing),
            )

    def _plant_routing(self, name, steps):
        """A scratch routing population: the units it
        names stood up as protocol units on their own
        pieces, the routing and its steps stated."""
        with self.conn.cursor() as cur:
            for letter in {unit for unit, _ in steps}:
                cur.execute(
                    "INSERT INTO design.pieces (path, stratum) "
                    "VALUES (%s, 'prose') RETURNING id",
                    (f"protocol/unit-{letter}.md",),
                )
                piece_id = cur.fetchone()[0]
                cur.execute(
                    "INSERT INTO design.protocol_units "
                    "(letter, piece_id, name, tier, ordinal) "
                    "VALUES (%s, %s, %s, 'machinery', 0) "
                    "ON CONFLICT (letter) DO NOTHING",
                    (letter, piece_id, f"unit {letter}"),
                )
            cur.execute(
                "INSERT INTO design.protocol_routings (name) "
                "VALUES (%s)",
                (name,),
            )
            for ordinal, (unit, standing) in enumerate(steps):
                cur.execute(
                    "INSERT INTO design.protocol_routing_steps "
                    "(routing, ordinal, unit, standing) "
                    "VALUES (%s, %s, %s, %s)",
                    (name, ordinal, unit, standing),
                )

    # -- the derivation's standing form ---------------------------

    def test_views_stand_and_no_new_table(self):
        views = self.stateview._rows(
            self.conn,
            "SELECT table_name FROM information_schema.views "
            "WHERE table_schema = 'state' ORDER BY table_name",
        )
        names = [r[0] for r in views]
        self.assertIn("area_divergences", names)
        self.assertIn("step_divergences", names)
        tables = self.stateview._rows(
            self.conn,
            "SELECT table_name FROM information_schema.tables "
            "WHERE table_schema = 'state' "
            "AND table_type = 'BASE TABLE' ORDER BY table_name",
        )
        # The standing families' tables, and no table of
        # this step's: the derivation is views over them.
        # The tables since added stand outside the
        # derivation each in its own course: the notices
        # record (GR #3072) — the state schema's own
        # record — and the form stamp's home (GR #3165),
        # the schema's own meta record of the form its
        # last completed apply stood up.
        self.assertEqual(len(tables), 25)
        named = self.stateview._rows(
            self.conn,
            "SELECT table_name, column_name FROM "
            "information_schema.columns "
            "WHERE table_schema = 'state' "
            "AND column_name IN ('level', 'owner')",
        )
        self.assertEqual(named, [])

    def test_the_state_notice_is_the_one_trigger_on_state(self):
        # This step stood no trigger; the state notice
        # (GR #3072, statement 112's end form) has since
        # landed as the schema's one trigger — on the
        # editable areas alone, its INSERT and UPDATE
        # events the two rows the information schema
        # states for it. No trigger stands on the
        # derivation or any other State table.
        triggers = self.stateview._rows(
            self.conn,
            "SELECT trigger_name, event_object_table FROM "
            "information_schema.triggers "
            "WHERE event_object_schema = 'state' "
            "ORDER BY trigger_name, event_object_table",
        )
        self.assertEqual(
            triggers,
            [("state_areas_notify", "editable_areas"),
             ("state_areas_notify", "editable_areas")])

    # -- the area grain -------------------------------------------

    def test_area_reads_current_through_the_face(self):
        self._stand_row()
        self._write(SLUG, "The account as it stands.\n", FUTURE)
        self.assertEqual(
            self.stateview.read_area_divergences(self.conn), []
        )
        view = self.stateview.read_area_view(self.conn, SLUG)
        self.assertEqual(view["currency"], "current")
        self.assertEqual(view["divergences"], [])
        text = "\n".join(self.stateview.render_area(view))
        self.assertIn("current — no divergence row stands", text)

    def test_design_moved_after_state_by_restatement(self):
        self._stand_row()
        area = self._write(SLUG, "The account as written.\n", PAST)
        with self.conn.transaction():
            self.codemaprows.write_row(
                self.conn, SYSTEM_RESTATED, "`src/a.py`, `src/b.py`"
            )
        rows = self.stateview.read_area_divergences(self.conn, SLUG)
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row["kind"], "design-moved-after-state")
        self.assertIsNone(row["statement_id"])
        self.assertGreater(row["row_at"], area["updated_at"])
        self.assertIn("currency is in doubt", row["ground"])
        view = self.stateview.read_area_view(self.conn, SLUG)
        self.assertEqual(view["currency"], "diverged")

    def test_design_moved_after_state_by_statement(self):
        from datetime import timedelta

        self._stand_row()
        row_at = self.stateview._current_row(
            self.conn, SLUG
        )["created_at"]
        # The account written after the row's version, the
        # statement after the account: only the statement
        # leg of the derivation can fire.
        account_at = row_at + timedelta(days=1)
        area = self._write(
            SLUG, "The account as written.\n", account_at
        )
        statement_id = self._plant_statement(
            SLUG, created_at=account_at + timedelta(days=1)
        )
        rows = self.stateview.read_area_divergences(self.conn, SLUG)
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row["kind"], "design-moved-after-state")
        self.assertEqual(row["statement_id"], statement_id)
        self.assertGreater(row["statement_at"], area["updated_at"])
        self.assertEqual(row["account_at"], area["updated_at"])

    def test_state_without_design(self):
        self._stand_row()
        self._write(SLUG, "The account as written.\n", PAST)
        with self.conn.transaction():
            self.codemaprows.retire_row(self.conn, SYSTEM)
        rows = self.stateview.read_area_divergences(self.conn, SLUG)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["kind"], "state-without-design")
        self.assertEqual(rows[0]["row_standing"], "retired")

    # -- the step grain -------------------------------------------

    def test_step_grain_reads_empty_at_landing(self):
        # The standing population's shape: stepped workers
        # state no routing; routed workers state no steps.
        self._plant_worker("stepped", "UPIG", None)
        self._plant_worker("unrouted", "GI", "")
        self.assertEqual(
            self.stateview.read_step_divergences(self.conn), []
        )

    def test_step_grain_states_the_three_forms(self):
        self._plant_routing(
            "specimen-routing",
            [("G", "required"), ("U", "expected"),
             ("I", "required")],
        )
        # G and I recorded, U not: the deviation form.
        self._plant_worker("deviating", "GI", "specimen-routing")
        # Only G recorded: the deviation and the defect.
        self._plant_worker("defective", "G", "specimen-routing")
        # Every stated step recorded, plus one the routing
        # does not state: the unstated form alone.
        self._plant_worker("unstated", "GUIP", "specimen-routing")
        # No steps recorded at all: every stated step reads.
        self._plant_worker("silent", None, "specimen-routing")
        rows = self.stateview.read_step_divergences(self.conn)
        by = {(r["worker"], r["kind"], r["unit"]) for r in rows}
        self.assertIn(
            ("deviating", "expected-step-unrecorded", "U"), by
        )
        self.assertIn(
            ("defective", "expected-step-unrecorded", "U"), by
        )
        self.assertIn(
            ("defective", "required-step-unrecorded", "I"), by
        )
        self.assertIn(
            ("unstated", "step-unstated-by-routing", "P"), by
        )
        self.assertIn(
            ("silent", "required-step-unrecorded", "G"), by
        )
        self.assertIn(
            ("silent", "required-step-unrecorded", "I"), by
        )
        self.assertIn(
            ("silent", "expected-step-unrecorded", "U"), by
        )
        self.assertEqual(len(rows), 7)
        for row in rows:
            if row["kind"] == "required-step-unrecorded":
                self.assertIn("defective", row["ground"])
                self.assertEqual(
                    row["step_standing"], "required"
                )
            if row["kind"] == "expected-step-unrecorded":
                self.assertIn("not a defect", row["ground"])
            if row["kind"] == "step-unstated-by-routing":
                self.assertIsNone(row["step_standing"])
                self.assertIsNone(row["ordinal"])

    # -- the composed view ----------------------------------------

    def _stand_firing_and_benchmarks(self):
        with self.conn.cursor() as cur:
            cur.execute(
                "INSERT INTO state.firing_records "
                "(anchor, runs_read, runs_failed, "
                "enumerated_occurrences, enumerated_distinct, "
                "stated_a, stated_b, stated_c, "
                "stated_unreached, outside_ids, "
                "outside_firings, rules_identity, sources) "
                "VALUES ('f727be17c000', 10, 1, 3, 3, 1, 1, 1, "
                "0, 0, 0, 'specimen rules', 'specimen sources') "
                "RETURNING id"
            )
            record_id = cur.fetchone()[0]
            for test_id, klass in (
                ("test_a", "a"), ("test_b", "b"), ("test_c", "c"),
            ):
                cur.execute(
                    "INSERT INTO state.firing_classifications "
                    "(record_id, suite, test_id, family, class) "
                    "VALUES (%s, 'gameright-core', %s, "
                    "'specimen', %s)",
                    (record_id, test_id, klass),
                )
            cur.execute(
                "INSERT INTO state.benchmark_results "
                "(kind, run_date, subject, source_file) "
                "VALUES ('run', DATE '2026-12-01', "
                "'specimen-subject', 'specimen.jsonl')"
            )

    def test_composed_view_answers_from_the_three_sources(self):
        self._stand_row(CORE_SYSTEM, "`packages/gameright-core/`")
        self._stand_firing_and_benchmarks()
        account = self._write(
            CORE_SLUG, "The core account stands here.\n"
        )
        with self.conn.transaction():
            self.stateworking.write_course(
                self.conn, "specimen-course", "A specimen course"
            )
            self.stateworking.write_item(
                self.conn,
                "specimen-course",
                "Building now",
                "The gameright-core specimen item, standing "
                "against the area.",
            )
        view = self.stateview.read_area_view(self.conn, CORE_SLUG)
        self.assertIsNotNone(view)
        self.assertEqual(view["account"]["body"],
                         "The core account stands here.\n")
        self.assertEqual(len(view["working"]), 1)
        self.assertEqual(
            view["working"][0]["course"], "specimen-course"
        )
        self.assertIn(
            "gameright-core", view["working"][0]["body"]
        )
        firing = view["firing"]
        self.assertIsNotNone(firing)
        self.assertEqual(firing["suite"], "gameright-core")
        self.assertEqual(
            (firing["standing"], firing["a"], firing["b"],
             firing["c"], firing["unreached"]),
            (3, 1, 1, 1, 0),
        )
        self.assertEqual(
            str(view["benchmarks"]["last_date"]), "2026-12-01"
        )
        self.assertEqual(view["currency"], "current")
        # The as-of is one of the sources' own stamps, and
        # the latest of them.
        stamps = [
            s for s in view["stamps"].values() if s is not None
        ]
        self.assertIn(view["as_of"], stamps)
        self.assertEqual(
            self.stateview._moment(view["as_of"]),
            max(self.stateview._moment(s) for s in stamps),
        )
        text = "\n".join(self.stateview.render_area(view))
        self.assertIn("The core account stands here.", text)
        self.assertIn("carried whole at their own grain", text)
        self.assertIn("never parsed", text)
        self.assertIn("current — no divergence row stands", text)

    def test_composed_view_states_a_missing_suite_plainly(self):
        self._stand_row()
        view = self.stateview.read_area_view(self.conn, SLUG)
        self.assertIsNone(view["firing"])
        text = "\n".join(self.stateview.render_area(view))
        self.assertIn("no panel stands", text)

    def test_glance_renders_the_whole_standing_set(self):
        self._stand_row()
        self._stand_row(CORE_SYSTEM, "`packages/gameright-core/`")
        self._write(SLUG, "An account.\n", PAST)
        self._plant_statement(SLUG)
        glance = self.stateview.read_glance(self.conn)
        self.assertEqual(
            [v["slug"] for v in glance["areas"]],
            [SLUG, CORE_SLUG],
        )
        self.assertEqual(
            glance["areas"][0]["currency"], "diverged"
        )
        self.assertEqual(
            glance["areas"][1]["currency"], "current"
        )
        self.assertIsNotNone(glance["as_of"])
        text = "\n".join(self.stateview.render_glance(glance))
        self.assertIn("| Area | Stands now | Divergence |", text)
        self.assertIn("design-moved-after-state", text)
        self.assertIn("Step divergences: none stand", text)


if __name__ == "__main__":
    unittest.main()
