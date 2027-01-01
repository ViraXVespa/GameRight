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

The protocol travel (GR #3060; statement 112, the SQL Design
desk's verdict Beautiful in the ruled form) pins the split: a
protocol piece's statement travels the design route only (the
fold wake); its section travels gameright_protocol, keyed by
unit — the piece key plus the unit's letter where the piece is
a unit's piece, the piece key alone where it carries no unit;
and a protocol statement marked immediate fires its interrupt
at its landing on both channels, the adoption marker a stated
key field in each payload, read back from the design record
before any fold. A design piece's writes keep the standing
form whole, its marker inert beyond naming.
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
            cur.execute("LISTEN gameright_protocol")
        with self.conn.cursor() as cur:
            cur.execute(
                "INSERT INTO design.pieces (path, title, stratum) "
                "VALUES ('design/signal.md', 'Signal', 'prose') "
                "RETURNING id")
            self.piece = cur.fetchone()[0]

    def tearDown(self):
        self.listener.close()
        self.conn.close()

    def _heard(self):
        return [(n.channel, json.loads(n.payload))
                for n in self.listener.notifies(timeout=2, stop_after=8)]

    def _notices(self):
        return [payload for channel, payload in self._heard()
                if channel == "gameright_design"]

    def _protocol_notices(self):
        return [payload for channel, payload in self._heard()
                if channel == "gameright_protocol"]

    def _record(self):
        with self.conn.cursor() as cur:
            cur.execute(
                "SELECT channel, payload FROM design.notices "
                "ORDER BY id")
            return [(channel, json.loads(payload))
                    for channel, payload in cur.fetchall()]

    def _statement(self, cur, body="a ruling", piece=None, adoption=None):
        if adoption is None:
            cur.execute(
                "INSERT INTO design.statements (piece_id, kind, body) "
                "VALUES (%s, 'settlement', %s) RETURNING id",
                (self.piece if piece is None else piece, body))
        else:
            cur.execute(
                "INSERT INTO design.statements "
                "(piece_id, kind, body, adoption) "
                "VALUES (%s, 'settlement', %s, %s) RETURNING id",
                (self.piece if piece is None else piece, body, adoption))
        return cur.fetchone()[0]

    def _unit_piece(self, path="protocol/gather.md", letter="G"):
        with self.conn.transaction():
            with self.conn.cursor() as cur:
                cur.execute(
                    "INSERT INTO design.pieces (path, title, stratum) "
                    "VALUES (%s, 'Gather', 'prose') RETURNING id",
                    (path,))
                piece = cur.fetchone()[0]
                cur.execute(
                    "INSERT INTO design.protocol_units "
                    "(letter, piece_id, name, tier, ordinal) "
                    "VALUES (%s, %s, 'Gather', 'machinery', 9)",
                    (letter, piece))
        return piece

    def _trunk_piece(self, path="protocol/trunk.md"):
        with self.conn.transaction():
            with self.conn.cursor() as cur:
                cur.execute(
                    "INSERT INTO design.pieces (path, title, stratum) "
                    "VALUES (%s, 'Trunk', 'prose') RETURNING id",
                    (path,))
                piece = cur.fetchone()[0]
        return piece

    def _section(self, cur, piece, slug="scope", body="the body",
                 statement=None):
        cur.execute(
            "INSERT INTO design.sections "
            "(piece_id, slug, body, statement_id) "
            "VALUES (%s, %s, %s, %s) RETURNING id",
            (piece, slug, body, statement))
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

    # The protocol travel (GR #3060): the split by class and
    # face, the unit keying, and the immediate interrupt.

    def test_a_protocol_statement_travels_the_design_route_only(self):
        piece = self._unit_piece()
        with self.conn.transaction():
            with self.conn.cursor() as cur:
                statement = self._statement(cur, piece=piece)
        heard = self._heard()
        self.assertEqual(
            [p for c, p in heard if c == "gameright_design"],
            [{"piece": piece, "statement": statement}])
        self.assertEqual(
            [p for c, p in heard if c == "gameright_protocol"], [])
        self.assertEqual(
            self._record(),
            [("gameright_design",
              {"piece": piece, "statement": statement})])

    def test_a_protocol_section_travels_keyed_by_its_unit(self):
        piece = self._unit_piece()
        with self.conn.transaction():
            with self.conn.cursor() as cur:
                statement = self._statement(cur, piece=piece)
        self._heard()
        with self.conn.transaction():
            with self.conn.cursor() as cur:
                self._section(cur, piece, statement=statement)
                self._section(cur, piece, slug="other")
        heard = self._heard()
        self.assertEqual(
            [p for c, p in heard if c == "gameright_design"], [])
        self.assertEqual(
            [p for c, p in heard if c == "gameright_protocol"],
            [{"piece": piece, "statement": statement, "unit": "G"},
             {"piece": piece, "unit": "G"}])

    def test_an_immediate_protocol_statement_fires_its_interrupt(self):
        # The verdict's added acceptance: the interrupt stands
        # in the record at the statement's landing, on both
        # channels, before any fold — this case folds nothing,
        # and reads the record with no section standing for
        # the statement.
        piece = self._unit_piece()
        with self.conn.transaction():
            with self.conn.cursor() as cur:
                statement = self._statement(
                    cur, piece=piece, adoption="immediate")
        heard = self._heard()
        self.assertEqual(
            [p for c, p in heard if c == "gameright_design"],
            [{"piece": piece, "statement": statement,
              "adoption": "immediate"}])
        self.assertEqual(
            [p for c, p in heard if c == "gameright_protocol"],
            [{"piece": piece, "statement": statement, "unit": "G",
              "adoption": "immediate"}])
        self.assertEqual(
            self._record(),
            [("gameright_design",
              {"piece": piece, "statement": statement,
               "adoption": "immediate"}),
             ("gameright_protocol",
              {"piece": piece, "statement": statement, "unit": "G",
               "adoption": "immediate"})])
        with self.conn.cursor() as cur:
            cur.execute(
                "SELECT count(*) FROM design.sections "
                "WHERE statement_id = %s", (statement,))
            self.assertEqual(cur.fetchone()[0], 0)

    def test_a_boundary_protocol_statement_fires_no_interrupt(self):
        piece = self._unit_piece()
        with self.conn.transaction():
            with self.conn.cursor() as cur:
                statement = self._statement(
                    cur, piece=piece, adoption="boundary")
        heard = self._heard()
        self.assertEqual(
            [p for c, p in heard if c == "gameright_design"],
            [{"piece": piece, "statement": statement}])
        self.assertEqual(
            [p for c, p in heard if c == "gameright_protocol"], [])
        self.assertEqual(
            [row for row in self._record()
             if row[0] == "gameright_protocol"], [])

    def test_a_trunk_piece_fires_with_the_piece_key_alone(self):
        piece = self._trunk_piece()
        with self.conn.transaction():
            with self.conn.cursor() as cur:
                self._section(cur, piece)
        heard = self._heard()
        self.assertEqual(
            [p for c, p in heard if c == "gameright_protocol"],
            [{"piece": piece}])
        self.assertEqual(
            [p for c, p in heard if c == "gameright_design"], [])
        with self.conn.transaction():
            with self.conn.cursor() as cur:
                statement = self._statement(
                    cur, piece=piece, adoption="immediate")
        heard = self._heard()
        self.assertEqual(
            [p for c, p in heard if c == "gameright_protocol"],
            [{"piece": piece, "statement": statement,
              "adoption": "immediate"}])
        self.assertEqual(
            [p for c, p in heard if c == "gameright_design"],
            [{"piece": piece, "statement": statement,
              "adoption": "immediate"}])

    def test_a_design_piece_immediate_statement_keeps_todays_form(self):
        with self.conn.transaction():
            with self.conn.cursor() as cur:
                statement = self._statement(cur, adoption="immediate")
        heard = self._heard()
        self.assertEqual(
            [p for c, p in heard if c == "gameright_design"],
            [{"piece": self.piece, "statement": statement}])
        self.assertEqual(
            [p for c, p in heard if c == "gameright_protocol"], [])

    def test_a_protocol_statement_and_section_deliver_once_each(self):
        piece = self._unit_piece()
        with self.conn.transaction():
            with self.conn.cursor() as cur:
                statement = self._statement(cur, piece=piece)
                self._section(cur, piece, statement=statement)
        heard = self._heard()
        self.assertEqual(
            [p for c, p in heard if c == "gameright_design"],
            [{"piece": piece, "statement": statement}])
        self.assertEqual(
            [p for c, p in heard if c == "gameright_protocol"],
            [{"piece": piece, "statement": statement, "unit": "G"}])


if __name__ == "__main__":
    unittest.main()
