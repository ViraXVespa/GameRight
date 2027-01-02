"""The state notice (GR #3072; statement 112's end form),
against a scratch PostgreSQL the caller stands: the DSN
stands in GAMERIGHT_TEST_POSTGRES_DSN, and the whole
module skips where it does not — the PG families'
standing form. Each case drops and re-applies both
schemas fresh, and stands its code-map rows through the
family's own row write.

The pinned behaviour: a write on the editable areas —
the insert and the in-place restatement alike, the face
being an upsert — delivers one notice on the
gameright_state channel at the transaction's commit,
its payload a key, the area's slug alone; the firing
lands in the state schema's own record (state.notices)
in the firing's transaction, and nothing fires on
gameright_design — the species travel apart, a state
write never waking the design subscription. The trigger
stands on the table, not on any route: a direct table
write fires as the face's write does. A working-state
write fires nothing on this channel or the design
channel — its faces carry no area key; its own
course-keyed firing stands as GR #3147's build, on
gameright_course through this same record, restated in
this module's working-state case at that landing. A
rolled-back write lands nowhere, and a re-apply leaves
exactly one firing per write standing.
"""
from __future__ import annotations

import json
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
SLUG = "area-fixture"


@unittest.skipUnless(HAVE_DRIVER and DSN,
                     "needs GAMERIGHT_TEST_POSTGRES_DSN")
class StateNoticeTests(unittest.TestCase):
    def setUp(self):
        from gameright.doc.designdb import (
            codemaprows,
            schema,
            stateareas,
            stateschema,
            stateworking,
            store,
        )

        self.codemaprows = codemaprows
        self.schema = schema
        self.stateareas = stateareas
        self.stateschema = stateschema
        self.stateworking = stateworking
        self.conn = store.connect(DSN)
        self.conn.autocommit = True
        with self.conn.cursor() as cur:
            cur.execute("DROP SCHEMA IF EXISTS state CASCADE")
            cur.execute(
                f"DROP SCHEMA IF EXISTS {schema.SCHEMA} CASCADE"
            )
            # The step derivation reads the layer's worker
            # record in place (GR #3071): its minimal shape
            # stands here so the schema's views apply.
            cur.execute("DROP TABLE IF EXISTS public.workers")
            cur.execute(
                "CREATE TABLE public.workers ("
                "id BIGINT GENERATED ALWAYS AS IDENTITY "
                "PRIMARY KEY, name TEXT NOT NULL, "
                "assignment_steps TEXT, assignment_routing TEXT)"
            )
        schema.apply(self.conn)
        stateschema.apply(self.conn)
        self.listener = store.connect(DSN)
        self.listener.autocommit = True
        with self.listener.cursor() as cur:
            cur.execute("LISTEN gameright_state")
            cur.execute("LISTEN gameright_design")
        with self.conn.transaction():
            self.codemaprows.write_row(
                self.conn, SYSTEM, "`src/a.py`"
            )

    def tearDown(self):
        self.listener.close()
        self.conn.close()

    def _heard(self):
        return [(n.channel, json.loads(n.payload))
                for n in self.listener.notifies(timeout=2, stop_after=8)]

    def _state_notices(self):
        return [payload for channel, payload in self._heard()
                if channel == "gameright_state"]

    def _design_notices(self):
        return [payload for channel, payload in self._heard()
                if channel == "gameright_design"]

    def _record(self, schema_name):
        with self.conn.cursor() as cur:
            cur.execute(
                f"SELECT channel, payload FROM {schema_name}.notices "
                "ORDER BY id")
            return [(channel, json.loads(payload))
                    for channel, payload in cur.fetchall()]

    def _write(self, slug, body):
        with self.conn.transaction():
            return self.stateareas.write_area(self.conn, slug, body)

    def test_an_area_write_fires_the_state_notice_with_its_key(self):
        self._write(SLUG, "First account.\n")
        self.assertEqual(self._state_notices(), [{"area": SLUG}])
        self.assertEqual(self._design_notices(), [])

    def test_the_firing_lands_in_the_state_record_only(self):
        self._write(SLUG, "First account.\n")
        self._heard()
        self.assertEqual(
            self._record("state"),
            [("gameright_state", {"area": SLUG})])
        self.assertEqual(self._record("design"), [])
        with self.conn.cursor() as cur:
            cur.execute(
                "SELECT fired_at FROM state.notices ORDER BY id")
            self.assertIsNotNone(cur.fetchone()[0])

    def test_a_restatement_fires_again(self):
        # The face is an upsert: the insert and the
        # in-place restatement are the one act the
        # notice carries, so each write fires.
        self._write(SLUG, "First account.\n")
        self.assertEqual(self._state_notices(), [{"area": SLUG}])
        self._write(SLUG, "The account, restated.\n")
        self.assertEqual(self._state_notices(), [{"area": SLUG}])
        self.assertEqual(
            self._record("state"),
            [("gameright_state", {"area": SLUG}),
             ("gameright_state", {"area": SLUG})])
        self.assertEqual(self._record("design"), [])

    def test_a_direct_table_write_fires_as_the_faces_write_does(self):
        # The trigger stands on the table, not on any
        # route: a writer that never touches the face
        # fires the same notice.
        with self.conn.transaction():
            with self.conn.cursor() as cur:
                cur.execute(
                    "INSERT INTO state.editable_areas (slug, body) "
                    "VALUES (%s, 'Written direct.\n')", (SLUG,))
        self.assertEqual(self._state_notices(), [{"area": SLUG}])
        self.assertEqual(
            self._record("state"),
            [("gameright_state", {"area": SLUG})])

    def test_a_working_state_write_fires_nothing_here(self):
        # The working state's faces carry no area key:
        # no firing stands on the state or design
        # channels for its writes. Its own course-keyed
        # firing (GR #3147) stands in the state record
        # on its own channel — the record read below
        # carries exactly the write's two course
        # firings, restated at that landing from this
        # case's earlier form, which pinned an empty
        # record when no course firing stood.
        with self.conn.transaction():
            self.stateworking.write_course(
                self.conn, "specimen-course", "A specimen course")
            self.stateworking.write_item(
                self.conn, "specimen-course", "Open items",
                "An item naming the area fixture in its prose.\n")
        self.assertEqual(self._heard(), [])
        self.assertEqual(
            self._record("state"),
            [("gameright_course", {"course": "specimen-course"}),
             ("gameright_course", {"course": "specimen-course"})])
        self.assertEqual(self._record("design"), [])

    def test_a_rolled_back_write_lands_nowhere(self):
        # The row and the notice commit together or
        # neither does: an area write rolled back leaves
        # the record empty and the listener unheard.
        try:
            with self.conn.transaction():
                self.stateareas.write_area(
                    self.conn, SLUG, "Rolled back.\n")
                raise RuntimeError("the specimen's rollback")
        except RuntimeError:
            pass
        self.assertEqual(self._heard(), [])
        self.assertEqual(self._record("state"), [])

    def test_a_reapply_leaves_one_firing_per_write(self):
        # The trigger pair stands in the drop-and-create
        # form: applying the schema over itself leaves
        # exactly one trigger standing, and one firing
        # per write.
        self.stateschema.apply(self.conn)
        with self.conn.cursor() as cur:
            cur.execute(
                "SELECT count(*) FROM pg_trigger "
                "WHERE tgname = 'state_areas_notify' "
                "AND NOT tgisinternal")
            self.assertEqual(cur.fetchone()[0], 1)
        self._write(SLUG, "First account.\n")
        self.assertEqual(self._state_notices(), [{"area": SLUG}])
        self.assertEqual(len(self._record("state")), 1)


if __name__ == "__main__":
    unittest.main()
