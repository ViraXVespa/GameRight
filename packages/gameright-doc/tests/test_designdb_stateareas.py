"""The State schema's editable areas (GR #3069), against a
scratch PostgreSQL the caller stands: the DSN stands in
GAMERIGHT_TEST_POSTGRES_DSN, and the whole module skips
where it does not — the PG families' standing form. Each
case drops and re-applies both schemas fresh, and stands
its code-map rows through the family's own row write.

The pinned behaviour: the home stands empty at its
landing, no seed rows; a write under a standing row's
slug states the area's account whole and reads back at
the asking; a rewrite restates the one row in place, its
last-write moment moving with the act; a write under a
slug no code-map row names is refused in plain words, as
is a write under a slug whose row stands retired; and
the patch case — an area written against a slug whose
code-map row is then superseded by a patch — reads
against the row's current state, the reference riding
the slug through the restatement, never stranding on the
superseded version's id.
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


@unittest.skipUnless(HAVE_DRIVER and DSN,
                     "needs GAMERIGHT_TEST_POSTGRES_DSN")
class StateAreasTests(unittest.TestCase):
    def setUp(self):
        from gameright.doc.designdb import (
            codemaprows,
            schema,
            stateareas,
            stateschema,
            store,
        )

        self.codemaprows = codemaprows
        self.stateareas = stateareas
        self.store = store
        self.conn = store.connect(DSN)
        self.conn.autocommit = True
        with self.conn.cursor() as cur:
            cur.execute("DROP SCHEMA IF EXISTS state CASCADE")
            cur.execute(
                f"DROP SCHEMA IF EXISTS {schema.SCHEMA} CASCADE"
            )
        schema.apply(self.conn)
        stateschema.apply(self.conn)

    def tearDown(self):
        self.conn.close()

    def _stand_row(self, system=SYSTEM, live="`src/a.py`"):
        with self.conn.transaction():
            return self.codemaprows.write_row(
                self.conn, system, live
            )

    def _write(self, slug, body):
        with self.conn.transaction():
            return self.stateareas.write_area(self.conn, slug, body)

    def test_empty_population_stands(self):
        self.assertEqual(self.stateareas.read_areas(self.conn), [])
        self.assertIsNone(
            self.stateareas.read_area(self.conn, SLUG)
        )

    def test_write_read_round_trip(self):
        row = self._stand_row()
        area = self._write(SLUG, "First account.\n")
        self.assertEqual(area["slug"], SLUG)
        self.assertEqual(area["system"], SYSTEM)
        self.assertEqual(area["standing"], "standing")
        self.assertEqual(area["codemap_row"], row["id"])
        self.assertEqual(area["body"], "First account.\n")
        back = self.stateareas.read_area(self.conn, SLUG)
        self.assertEqual(back, area)
        # A rewrite restates the one row in place: the same
        # row, the new body, the stamp not earlier.
        restated = self._write(SLUG, "Second account.\n")
        self.assertEqual(restated["body"], "Second account.\n")
        self.assertGreaterEqual(
            restated["updated_at"], area["updated_at"]
        )
        rows = self.stateareas._rows(
            self.conn, "SELECT count(*) FROM state.editable_areas"
        )
        self.assertEqual(rows, [(1,)])
        areas = self.stateareas.read_areas(self.conn)
        self.assertEqual([a["slug"] for a in areas], [SLUG])

    def test_write_refuses_an_unknown_slug(self):
        with self.assertRaises(self.store.DesignDbError) as caught:
            self._write("no-such-area", "An account.\n")
        self.assertIn("No code-map row names", str(caught.exception))
        self.assertEqual(self.stateareas.read_areas(self.conn), [])

    def test_write_refuses_a_retired_slug(self):
        self._stand_row()
        with self.conn.transaction():
            self.codemaprows.retire_row(self.conn, SYSTEM)
        with self.assertRaises(self.store.DesignDbError) as caught:
            self._write(SLUG, "An account.\n")
        self.assertIn("stands retired", str(caught.exception))
        self.assertEqual(self.stateareas.read_areas(self.conn), [])

    def test_patch_case_reads_the_current_row(self):
        first = self._stand_row()
        area = self._write(SLUG, "The account as written.\n")
        self.assertEqual(area["codemap_row"], first["id"])
        # The patch: a superseding row under the same slug,
        # its system restated and its cell widened.
        with self.conn.transaction():
            patched = self.codemaprows.write_row(
                self.conn, SYSTEM_RESTATED, "`src/a.py`, `src/b.py`"
            )
        self.assertNotEqual(patched["id"], first["id"])
        back = self.stateareas.read_area(self.conn, SLUG)
        self.assertEqual(back["codemap_row"], patched["id"])
        self.assertEqual(back["system"], SYSTEM_RESTATED)
        self.assertEqual(back["body"], "The account as written.\n")

    def test_table_shape_and_no_level_or_owner(self):
        cols = self.stateareas._rows(
            self.conn,
            "SELECT column_name FROM information_schema.columns "
            "WHERE table_schema = 'state' "
            "AND table_name = 'editable_areas' "
            "ORDER BY ordinal_position",
        )
        self.assertEqual(
            [r[0] for r in cols],
            ["id", "slug", "body", "updated_at"],
        )
        named = self.stateareas._rows(
            self.conn,
            "SELECT table_name, column_name FROM "
            "information_schema.columns "
            "WHERE table_schema = 'state' "
            "AND column_name IN ('level', 'owner')",
        )
        self.assertEqual(named, [])


if __name__ == "__main__":
    unittest.main()
