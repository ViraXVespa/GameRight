"""The apply stand-down (GR #3165), at two grains.

The unit grain (no database stands): the form digest's
properties, and the bounded retry's extension to the
sibling handlers — a fold the server aborted whole is
re-run entire under the retry GR #3164 landed for the
note alone, and a lock wait that outlived the apply's
stated posture (55P03) joins the retry's class for the
State faces.

The database grain (a scratch PostgreSQL the caller
stands: GAMERIGHT_TEST_POSTGRES_DSN, the PG families'
standing form): two acts standing back to back on an
unchanged schema — the second's apply read as stood-down
(no DDL executed, no DDL lock taken, the act landing
whole); a specs change's first act applying whole and
restamping; each schema carrying its own stamp; the
Document worker's geometry — a reader standing on the
current-sections view while a stood-down act lands whole
against it, where the full apply's view spec would have
waited for the reader; and the lock posture itself — a
wait behind a standing holder aborting at the stated
bound, in the retry's class, the aborted apply leaving
the stamp naming the form that actually stands.
"""
from __future__ import annotations

import os
import sys
import time
import unittest
from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.doc import designdb
from gameright.doc.designdb import formstamp

DSN = os.environ.get("GAMERIGHT_TEST_POSTGRES_DSN")

try:
    import psycopg  # noqa: F401

    HAVE_DRIVER = True
except ImportError:
    HAVE_DRIVER = False


class _DbError(Exception):
    """A driver error's shape: the SQLSTATE rides it."""

    def __init__(self, sqlstate, text="the server aborted the act"):
        super().__init__(text)
        self.sqlstate = sqlstate


class _Conn:
    """A connection double: a transaction per attempt."""

    def __init__(self):
        self.transactions = 0
        self.closed = False

    @contextmanager
    def transaction(self):
        self.transactions += 1
        yield

    def close(self):
        self.closed = True


class _Out:
    def __init__(self):
        self.lines = []

    def line(self, text):
        self.lines.append(text)


class FormDigestTests(unittest.TestCase):
    def test_the_digest_is_stable_and_covers_the_whole_form(self):
        specs = ("CREATE SCHEMA IF NOT EXISTS design", "CREATE TABLE x")
        self.assertEqual(
            formstamp.form_digest(specs, ("ALTER TABLE y",)),
            formstamp.form_digest(specs, ("ALTER TABLE y",)),
        )
        # The migrations are part of the stated form.
        self.assertNotEqual(
            formstamp.form_digest(specs),
            formstamp.form_digest(specs, ("ALTER TABLE y",)),
        )

    def test_a_text_only_edit_changes_the_digest(self):
        self.assertNotEqual(
            formstamp.form_digest(("CREATE TABLE x -- one",)),
            formstamp.form_digest(("CREATE TABLE x -- two",)),
        )

    def test_the_order_and_the_framing_are_the_digest_s_own(self):
        self.assertNotEqual(
            formstamp.form_digest(("a", "b")),
            formstamp.form_digest(("b", "a")),
        )
        # A repartitioned tuple cannot alias another's digest.
        self.assertNotEqual(
            formstamp.form_digest(("ab", "c")),
            formstamp.form_digest(("a", "bc")),
        )


class SiblingRetryTests(unittest.TestCase):
    """The retry extends to the sibling handlers (GR #3165):
    their apply-transactions carried the same exposure
    GR #3161 named, and their residual ground is the
    transition window the retry covers."""

    def test_a_fold_aborted_whole_is_rerun_entire(self):
        outcomes = [_DbError("40P01"), {"statement": 5, "piece": "p",
                                        "section": 9, "slug": "s"}]

        def fold(conn, statement_id, **kw):
            outcome = outcomes.pop(0)
            if isinstance(outcome, Exception):
                raise outcome
            return outcome

        conn = _Conn()
        ctx = SimpleNamespace(
            args=SimpleNamespace(statement="5", floor=None,
                                 source=None, verbatim_origin=None),
            out=_Out())
        with mock.patch.object(designdb, "_connect",
                               return_value=conn), \
                mock.patch.object(designdb.schema, "apply",
                                  return_value=True) as apply, \
                mock.patch.object(designdb.fold, "fold_statement",
                                  side_effect=fold) as act:
            status, fields = designdb.design_fold(ctx)
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["folded"], [5])
        self.assertEqual(act.call_count, 2)
        self.assertEqual(apply.call_count, 2)
        self.assertTrue(conn.closed)

    def test_a_lock_timeout_abort_joins_the_retry_for_a_state_face(self):
        outcomes = [_DbError("55P03"),
                    {"key": "specimen", "standing": "standing",
                     "title": "the specimen course"}]

        def write(conn, *args, **kw):
            outcome = outcomes.pop(0)
            if isinstance(outcome, Exception):
                raise outcome
            return outcome

        conn = _Conn()
        ctx = SimpleNamespace(
            args=SimpleNamespace(course="specimen",
                                 title="the specimen course",
                                 standing=None),
            out=_Out())
        with mock.patch.object(designdb, "_connect",
                               return_value=conn), \
                mock.patch.object(designdb.stateschema, "apply",
                                  return_value=True) as apply, \
                mock.patch.object(designdb.stateworking,
                                  "write_course",
                                  side_effect=write) as act:
            status, fields = designdb.design_state_working_course(ctx)
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["course"], "specimen")
        self.assertEqual(act.call_count, 2)
        self.assertEqual(apply.call_count, 2)
        self.assertTrue(conn.closed)


@unittest.skipUnless(HAVE_DRIVER and DSN,
                     "needs GAMERIGHT_TEST_POSTGRES_DSN")
class ApplyStandDownTests(unittest.TestCase):
    def setUp(self):
        from gameright.doc.designdb import schema, stateschema, store

        self.schema = schema
        self.stateschema = stateschema
        self.store = store
        self.conn = store.connect(DSN)
        self.conn.autocommit = True
        with self.conn.cursor() as cur:
            cur.execute("DROP SCHEMA IF EXISTS state CASCADE")
            cur.execute("DROP SCHEMA IF EXISTS design CASCADE")
            # The step derivation reads the layer's worker
            # record in place (GR #3071): its minimal shape
            # stands here so the State schema's views apply.
            cur.execute("DROP TABLE IF EXISTS public.workers")
            cur.execute(
                "CREATE TABLE public.workers ("
                "id BIGINT GENERATED ALWAYS AS IDENTITY "
                "PRIMARY KEY, name TEXT NOT NULL, "
                "assignment_steps TEXT, assignment_routing TEXT)"
            )

    def tearDown(self):
        self.conn.close()

    def _apply(self, apply_fn):
        with self.conn.transaction():
            return apply_fn(self.conn)

    def _stamp(self, schema_name):
        with self.conn.cursor() as cur:
            cur.execute(
                f"SELECT digest, applied_at FROM {schema_name}"
                ".schema_form WHERE id = 1"
            )
            return cur.fetchone()

    def _ddl_locks_held(self):
        """The AccessExclusive locks this backend holds on the
        design schema's relations, read inside the act's own
        transaction: a full apply's locks stand until commit
        (that standing is the convoy's whole geometry), a
        stood-down apply takes none."""
        with self.conn.cursor() as cur:
            cur.execute(
                "SELECT count(*) FROM pg_locks l"
                " JOIN pg_class c ON c.oid = l.relation"
                " JOIN pg_namespace n ON n.oid = c.relnamespace"
                " WHERE l.pid = pg_backend_pid()"
                " AND l.locktype = 'relation'"
                " AND l.mode = 'AccessExclusiveLock'"
                " AND n.nspname = 'design'"
            )
            return cur.fetchone()[0]

    def test_the_first_apply_runs_the_ddl_and_stamps(self):
        with self.conn.transaction():
            self.assertTrue(self.schema.apply(self.conn))
            # The full apply's locks stand in its transaction.
            self.assertGreater(self._ddl_locks_held(), 0)
        row = self._stamp("design")
        self.assertIsNotNone(row)
        self.assertEqual(
            row[0],
            formstamp.form_digest(
                self.schema.SPECS, self.schema.MIGRATIONS),
        )

    def test_the_second_apply_stands_down_and_takes_no_ddl_lock(self):
        self.assertTrue(self._apply(self.schema.apply))
        stamp_before = self._stamp("design")
        with self.conn.transaction():
            self.assertFalse(self.schema.apply(self.conn))
            self.assertEqual(self._ddl_locks_held(), 0)
        # The stood-down act did not restamp: the stamp names
        # the completed apply, and this act completed none.
        self.assertEqual(self._stamp("design"), stamp_before)

    def test_back_to_back_acts_land_whole_on_the_stood_down_apply(self):
        self.assertTrue(self._apply(self.schema.apply))
        with self.conn.transaction():
            with self.conn.cursor() as cur:
                cur.execute(
                    "INSERT INTO design.pieces (path, stratum)"
                    " VALUES ('design/specimen.md', 'prose')"
                )

        def note(body):
            return designdb._in_apply_transaction(
                self.conn,
                lambda c: self.store.dispatch_note(
                    c, piece_path="design/specimen.md", kind="note",
                    body=body, source="GameRight#3165"),
            )

        first = note("the first act's note")
        second = note("the second act's note, on the stood-down apply")
        self.assertNotEqual(first, second)
        with self.conn.cursor() as cur:
            cur.execute(
                "SELECT count(*) FROM design.statements"
                " WHERE source = 'GameRight#3165'"
            )
            self.assertEqual(cur.fetchone()[0], 2)

    def test_a_reader_standing_does_not_block_a_stood_down_act(self):
        """The Document worker's geometry (GR #3161): the
        worker's re-read stands on design.current_sections,
        and the full apply's view spec would wait for that
        reader's AccessShare with its AccessExclusive. A
        stood-down act takes no DDL lock, so it lands whole
        while the reader stands."""
        self.assertTrue(self._apply(self.schema.apply))
        with self.conn.transaction():
            with self.conn.cursor() as cur:
                cur.execute(
                    "INSERT INTO design.pieces (path, stratum)"
                    " VALUES ('design/specimen.md', 'prose')"
                )
        reader = self.store.connect(DSN)
        reader.autocommit = True
        try:
            with reader.transaction():
                with reader.cursor() as cur:
                    cur.execute(
                        "SELECT count(*) FROM design.current_sections"
                    )
                    cur.fetchone()
                # The act connection carries a guard: were
                # the act to wait on the reader, the guard
                # names it in seconds instead of hanging.
                with self.conn.cursor() as cur:
                    cur.execute("SET statement_timeout = '10s'")
                note_id = designdb._in_apply_transaction(
                    self.conn,
                    lambda c: self.store.dispatch_note(
                        c, piece_path="design/specimen.md",
                        kind="note",
                        body="landed against the standing reader",
                        source="GameRight#3165"),
                )
                self.assertIsInstance(note_id, int)
                with reader.cursor() as cur:
                    cur.execute(
                        "SELECT count(*) FROM design.current_sections"
                    )
                    cur.fetchone()
        finally:
            with self.conn.cursor() as cur:
                cur.execute("SET statement_timeout = '0'")
            reader.close()

    def test_a_specs_change_applies_whole_and_restamps(self):
        self.assertTrue(self._apply(self.schema.apply))
        self.assertFalse(self._apply(self.schema.apply))
        extended = self.schema.SPECS + (
            "CREATE TABLE IF NOT EXISTS design.specimen_extra"
            " (id INTEGER)",
        )
        with self.conn.transaction():
            self.assertTrue(
                formstamp.apply_form(
                    self.conn, "design", extended,
                    self.schema.MIGRATIONS)
            )
        row = self._stamp("design")
        self.assertEqual(
            row[0],
            formstamp.form_digest(extended, self.schema.MIGRATIONS),
        )
        # The standing specs' first act after the change is
        # itself a transition: it applies whole, restamps,
        # and the act after it stands down again.
        self.assertTrue(self._apply(self.schema.apply))
        self.assertEqual(
            self._stamp("design")[0],
            formstamp.form_digest(
                self.schema.SPECS, self.schema.MIGRATIONS),
        )
        self.assertFalse(self._apply(self.schema.apply))

    def test_the_state_schema_carries_its_own_stamp(self):
        self.assertTrue(self._apply(self.schema.apply))
        self.assertTrue(self._apply(self.stateschema.apply))
        row = self._stamp("state")
        self.assertEqual(
            row[0], formstamp.form_digest(self.stateschema.SPECS))
        self.assertNotEqual(row[0], self._stamp("design")[0])
        self.assertFalse(self._apply(self.stateschema.apply))

    def test_the_lock_posture_aborts_a_stuck_wait_in_the_retry_s_class(self):
        self.assertTrue(self._apply(self.schema.apply))
        standing = self._stamp("design")
        holder = self.store.connect(DSN)
        holder.autocommit = True
        try:
            with holder.transaction():
                with holder.cursor() as cur:
                    cur.execute("SELECT * FROM design.pieces LIMIT 1")
                    cur.fetchone()
                altered = self.schema.SPECS + (
                    "ALTER TABLE design.pieces"
                    " ADD COLUMN specimen_probe INTEGER",
                )
                started = time.monotonic()
                with mock.patch.object(formstamp, "LOCK_TIMEOUT",
                                       "300ms"):
                    with self.assertRaises(Exception) as caught:
                        with self.conn.transaction():
                            formstamp.apply_form(
                                self.conn, "design", altered,
                                self.schema.MIGRATIONS)
                self.assertLess(time.monotonic() - started, 10)
                self.assertEqual(
                    getattr(caught.exception, "sqlstate", None),
                    "55P03")
                self.assertTrue(
                    designdb._aborted_whole(caught.exception))
        finally:
            holder.close()
        # The aborted apply stamped nothing and wrote
        # nothing: the stamp still names the standing form,
        # the probe column never stood, and the next act
        # stands down on the stamp's word.
        self.assertEqual(self._stamp("design"), standing)
        with self.conn.cursor() as cur:
            cur.execute(
                "SELECT count(*) FROM information_schema.columns"
                " WHERE table_schema = 'design'"
                " AND table_name = 'pieces'"
                " AND column_name = 'specimen_probe'"
            )
            self.assertEqual(cur.fetchone()[0], 0)
        self.assertFalse(self._apply(self.schema.apply))


if __name__ == "__main__":
    unittest.main()
