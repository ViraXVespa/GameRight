"""The course notice (GR #3147, Course 5 under
GR #3073; the SQL Design desk's verdict Beautiful in
the ruled form, GR #3147 comment 8294323185), against
a scratch PostgreSQL the caller stands: the DSN stands
in GAMERIGHT_TEST_POSTGRES_DSN, and the whole module
skips where it does not — the PG families' standing
form. Each case drops and re-applies both schemas
fresh.

The pinned behaviour: a write on the working state's
faces fires the course notice on gameright_course
through the state schema's one recording function —
the row in state.notices and the notice commit with
the write, in the write's own transaction — on the
plan-advancing transitions stated mechanically: a
course row created; an item created; an item's
standing changed; the closure. A restatement changing
neither the set nor any standing (a course's title
restated, an item's account edited with its standing
unmoved) fires nothing. The closure's firing stands
before the retirement in the closure act's own
transaction, its payload carrying the course key and
the successor key both — the family's one bounded
exception — and the carried items stand written under
the successor in that same act, standing in the
successor's composed read. Nothing fires on
gameright_state or gameright_design from a
working-state write: the species travel apart, each
keyed by its own subject. A rolled-back write lands
nowhere, and a refused closure fires nothing. The
delivery and the record are read apart where they
differ: identical payloads in one transaction deliver
once (PostgreSQL's dedupe — the notice is the wake),
while the record carries every firing.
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

COURSE = "specimen-course"
SUCCESSOR = "successor-course"
SECTION = "Open items"


@unittest.skipUnless(HAVE_DRIVER and DSN,
                     "needs GAMERIGHT_TEST_POSTGRES_DSN")
class CourseNoticeTests(unittest.TestCase):
    def setUp(self):
        from gameright.doc.designdb import (
            schema,
            stateschema,
            stateworking,
            store,
        )

        self.schema = schema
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
            cur.execute("LISTEN gameright_course")
            cur.execute("LISTEN gameright_state")
            cur.execute("LISTEN gameright_design")

    def tearDown(self):
        self.listener.close()
        self.conn.close()

    def _gather(self):
        return [(n.channel, json.loads(n.payload))
                for n in self.listener.notifies(timeout=2, stop_after=16)]

    def _on(self, gathered, channel):
        return [payload for heard, payload in gathered
                if heard == channel]

    def _drain(self):
        list(self.listener.notifies(timeout=0.2, stop_after=64))

    def _record(self, schema_name):
        with self.conn.cursor() as cur:
            cur.execute(
                f"SELECT channel, payload FROM {schema_name}.notices "
                "ORDER BY id")
            return [(channel, json.loads(payload))
                    for channel, payload in cur.fetchall()]

    def _course_record(self):
        return [payload for channel, payload in self._record("state")
                if channel == "gameright_course"]

    def _open_course(self):
        with self.conn.transaction():
            self.stateworking.write_course(
                self.conn, COURSE, "A specimen course")
            self.stateworking.write_item(
                self.conn, COURSE, SECTION,
                "The first item's account.\n")
            self.stateworking.write_item(
                self.conn, COURSE, SECTION,
                "The second item's account.\n")

    def test_a_course_created_fires_with_its_key(self):
        with self.conn.transaction():
            self.stateworking.write_course(
                self.conn, COURSE, "A specimen course")
        gathered = self._gather()
        self.assertEqual(
            self._on(gathered, "gameright_course"),
            [{"course": COURSE}])
        self.assertEqual(
            self._on(gathered, "gameright_state"), [])
        self.assertEqual(
            self._on(gathered, "gameright_design"), [])
        self.assertEqual(
            self._course_record(), [{"course": COURSE}])
        self.assertEqual(self._record("design"), [])

    def test_a_course_restated_fires_nothing(self):
        # A restatement of a standing course — its title
        # edited, its standing unmoved — changes no
        # standing set: no firing stands for it.
        with self.conn.transaction():
            self.stateworking.write_course(
                self.conn, COURSE, "A specimen course")
        self._drain()
        with self.conn.transaction():
            self.stateworking.write_course(
                self.conn, COURSE, "A specimen course, retitled")
        self.assertEqual(
            self._on(self._gather(), "gameright_course"), [])
        self.assertEqual(
            self._course_record(), [{"course": COURSE}])

    def test_an_item_created_fires_and_a_restatement_does_not(self):
        with self.conn.transaction():
            self.stateworking.write_course(
                self.conn, COURSE, "A specimen course")
        self._drain()
        with self.conn.transaction():
            self.stateworking.write_item(
                self.conn, COURSE, SECTION,
                "The first item's account.\n")
        self.assertEqual(
            self._on(self._gather(), "gameright_course"),
            [{"course": COURSE}])
        # The account edited, its standing unmoved: the
        # plan's shape is unchanged and nothing fires.
        with self.conn.transaction():
            self.stateworking.write_item(
                self.conn, COURSE, SECTION,
                "The first item's account, restated.\n",
                ordinal=0)
        self.assertEqual(
            self._on(self._gather(), "gameright_course"), [])
        # The standing changed: the transition fires.
        with self.conn.transaction():
            self.stateworking.write_item(
                self.conn, COURSE, SECTION,
                "The first item's account, restated.\n",
                standing="completed", ordinal=0)
        self.assertEqual(
            self._on(self._gather(), "gameright_course"),
            [{"course": COURSE}])
        self.assertEqual(len(self._course_record()), 3)

    def test_the_closure_fires_with_both_keys_before_retirement(self):
        self._open_course()
        self._drain()
        with self.conn.transaction():
            closed = self.stateworking.close_course(
                self.conn, COURSE,
                dispositions={(SECTION, 0): "carried",
                              (SECTION, 1): "completed"},
                successor_key=SUCCESSOR,
                successor_title="The successor course")
        self.assertEqual(closed["successor"], SUCCESSOR)
        # The burst the closure act fires: the successor
        # opened, the carried item written under it, and
        # the closure's own firing — both keys standing
        # in its payload. The two successor firings
        # carry identical payloads in the one
        # transaction, so the delivery stands deduped
        # to one notice (PostgreSQL's own form: the
        # notice is the wake, and one wake names the
        # course); the record below carries every
        # firing, as the family's discipline states.
        gathered = self._gather()
        self.assertEqual(
            self._on(gathered, "gameright_course"),
            [{"course": SUCCESSOR},
             {"course": COURSE, "successor": SUCCESSOR}])
        self.assertEqual(
            self._on(gathered, "gameright_state"), [])
        self.assertEqual(
            self._on(gathered, "gameright_design"), [])
        # The closing course's rows retired; the carried
        # item stands under the successor, open, in its
        # composed read — the successor's inheritance as
        # a row, not a message about a row.
        self.assertIsNone(self.stateworking.read_course(self.conn, COURSE))
        successor = self.stateworking.read_course(self.conn, SUCCESSOR)
        self.assertIsNotNone(successor)
        bodies = [item["body"] for group in successor["sections"]
                  for item in group["items"]
                  if item["standing"] == "open"]
        self.assertEqual(bodies, ["The first item's account.\n"])
        # The closure's record stands in state.notices,
        # which the retirement does not touch — every
        # firing of the act, in its order, the delivered
        # dedupe notwithstanding.
        record = self._course_record()
        self.assertEqual(
            record[-3:],
            [{"course": SUCCESSOR},
             {"course": SUCCESSOR},
             {"course": COURSE, "successor": SUCCESSOR}])
        self.assertEqual(
            record[-1], {"course": COURSE, "successor": SUCCESSOR})

    def test_a_refused_closure_fires_nothing(self):
        # An open item naming no disposition refuses the
        # whole closure in plain words: the act writes
        # nothing, and no firing stands for it.
        self._open_course()
        self._drain()
        from gameright.doc.designdb.store import DesignDbError

        with self.assertRaises(DesignDbError):
            with self.conn.transaction():
                self.stateworking.close_course(self.conn, COURSE)
        self.assertEqual(
            self._on(self._gather(), "gameright_course"), [])
        self.assertEqual(len(self._course_record()), 3)
        self.assertIsNotNone(
            self.stateworking.read_course(self.conn, COURSE))

    def test_a_rolled_back_write_lands_nowhere(self):
        try:
            with self.conn.transaction():
                self.stateworking.write_course(
                    self.conn, COURSE, "A specimen course")
                raise RuntimeError("the specimen's rollback")
        except RuntimeError:
            pass
        self.assertEqual(
            self._on(self._gather(), "gameright_course"), [])
        self.assertEqual(self._record("state"), [])

    def test_the_species_travel_apart(self):
        # A working-state write fires on its own channel
        # alone: the state record carries the course
        # firings with their channel named, the design
        # record stands empty, and neither other channel
        # is heard.
        self._open_course()
        gathered = self._gather()
        self.assertEqual(
            self._on(gathered, "gameright_state"), [])
        self.assertEqual(
            self._on(gathered, "gameright_design"), [])
        self.assertEqual(self._record("design"), [])
        channels = {channel for channel, _ in self._record("state")}
        self.assertEqual(channels, {"gameright_course"})


if __name__ == "__main__":
    unittest.main()
