"""The design-change notice (GR #3011), against a scratch
PostgreSQL the caller stands: the DSN stands in
GAMERIGHT_TEST_POSTGRES_DSN, and the whole module skips where
it does not — the PG families' standing form. Each case drops
and re-applies the design schema, so the database it runs
against must be a scratch the caller owns.

The pinned behaviour: a write to either face (statements,
sections) delivers one notice on the gameright_design channel
at the transaction's commit, its payload a key — the piece id,
with the statement id where the written row names a single
statement; a statement and its section written in one
transaction state the same key and deliver once; an update
fires nothing.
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


@unittest.skipUnless(DSN and HAVE_DRIVER, "no scratch PostgreSQL named")
class DesignDbNotifyTests(unittest.TestCase):
    def setUp(self):
        from gameright.doc.designdb import schema, store

        self.schema = schema
        self.conn = store.connect(DSN)
        self.conn.autocommit = True
        with self.conn.cursor() as cur:
            cur.execute(
                f"DROP SCHEMA IF EXISTS {schema.SCHEMA} CASCADE")
        schema.apply(self.conn)
        self.listener = store.connect(DSN)
        self.listener.autocommit = True
        with self.listener.cursor() as cur:
            cur.execute("LISTEN gameright_design")
        with self.conn.cursor() as cur:
            cur.execute(
                "INSERT INTO design.pieces (path, title, stratum) "
                "VALUES ('design/signal.md', 'Signal', 'prose') "
                "RETURNING id")
            self.piece = cur.fetchone()[0]

    def tearDown(self):
        self.listener.close()
        self.conn.close()

    def _notices(self):
        return [json.loads(n.payload)
                for n in self.listener.notifies(timeout=2, stop_after=8)]

    def _statement(self, cur, body="a ruling"):
        cur.execute(
            "INSERT INTO design.statements (piece_id, kind, body) "
            "VALUES (%s, 'settlement', %s) RETURNING id",
            (self.piece, body))
        return cur.fetchone()[0]

    def test_a_statement_write_notifies_its_key(self):
        with self.conn.transaction():
            with self.conn.cursor() as cur:
                statement = self._statement(cur)
        self.assertEqual(self._notices(),
                         [{"piece": self.piece, "statement": statement}])

    def test_a_statement_and_its_section_deliver_once(self):
        with self.conn.transaction():
            with self.conn.cursor() as cur:
                statement = self._statement(cur)
                cur.execute(
                    "INSERT INTO design.sections "
                    "(piece_id, slug, body, statement_id) "
                    "VALUES (%s, 'scope', 'the body', %s)",
                    (self.piece, statement))
        self.assertEqual(self._notices(),
                         [{"piece": self.piece, "statement": statement}])

    def test_a_section_without_a_statement_names_the_piece_alone(self):
        with self.conn.transaction():
            with self.conn.cursor() as cur:
                cur.execute(
                    "INSERT INTO design.sections (piece_id, slug, body) "
                    "VALUES (%s, 'scope', 'the body')", (self.piece,))
        self.assertEqual(self._notices(), [{"piece": self.piece}])

    def test_a_statement_write_lands_in_the_design_record(self):
        # GR #3027: the firing is captured at the
        # firing, in this schema's own record — the
        # notice the listener hears stands as a row
        # with its channel, its payload as fired, and
        # its moment.
        with self.conn.transaction():
            with self.conn.cursor() as cur:
                statement = self._statement(cur)
        self.assertEqual(len(self._notices()), 1)
        with self.conn.cursor() as cur:
            cur.execute(
                "SELECT channel, payload, fired_at"
                " FROM design.notices ORDER BY id")
            rows = cur.fetchall()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0][0], "gameright_design")
        self.assertEqual(
            json.loads(rows[0][1]),
            {"piece": self.piece, "statement": statement})
        self.assertIsNotNone(rows[0][2])

    def test_a_rolled_back_write_lands_nowhere(self):
        # The row and the notice commit together or
        # neither does: a statement write rolled back
        # leaves the record empty and the listener
        # unheard.
        try:
            with self.conn.transaction():
                with self.conn.cursor() as cur:
                    self._statement(cur)
                raise RuntimeError("the specimen's rollback")
        except RuntimeError:
            pass
        self.assertEqual(self._notices(), [])
        with self.conn.cursor() as cur:
            cur.execute("SELECT count(*) FROM design.notices")
            self.assertEqual(cur.fetchone()[0], 0)

    def test_an_update_fires_nothing(self):
        with self.conn.transaction():
            with self.conn.cursor() as cur:
                self._statement(cur)
        self._notices()
        with self.conn.transaction():
            with self.conn.cursor() as cur:
                cur.execute(
                    "UPDATE design.statements SET standing = 'open' "
                    "WHERE piece_id = %s", (self.piece,))
        self.assertEqual(self._notices(), [])


if __name__ == "__main__":
    unittest.main()
