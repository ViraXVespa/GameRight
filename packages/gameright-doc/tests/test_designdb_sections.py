"""The design schema crossing (GR #2972; design §12.6): the
stopgap facts table decomposes into sections, against a scratch
PostgreSQL the caller stands (GAMERIGHT_TEST_POSTGRES_DSN; the
module skips where it does not — the PG families' standing form).

The specimens stand the old form literally — a facts table in the
GR #2750 spec, populated by hand — because that is the crossing's
input: a test that builds its input through the new code proves
nothing about the decomposition of what actually stands.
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

#: The stopgap facts table, in its standing spec (GR #2750) — the
#: crossing's input, stated here so the specimen does not borrow
#: the new schema's word for the old one's shape.
OLD_FACTS_SPEC = """
CREATE TABLE design.facts (
    id BIGSERIAL PRIMARY KEY,
    piece_id BIGINT NOT NULL REFERENCES design.pieces(id),
    fact_key TEXT NOT NULL,
    record JSON NOT NULL,
    ordinal INTEGER NOT NULL DEFAULT 0,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (piece_id, fact_key)
)"""


@unittest.skipUnless(DSN and HAVE_DRIVER, "no scratch PostgreSQL named")
class DesignDbSectionsTests(unittest.TestCase):
    def setUp(self):
        from gameright.doc.designdb import schema, store

        self.store = store
        self.schema = schema
        self.conn = store.connect(DSN)
        with self.conn.transaction():
            with self.conn.cursor() as cur:
                cur.execute(f"DROP SCHEMA IF EXISTS {schema.SCHEMA} CASCADE")
            schema.apply(self.conn)

    def tearDown(self):
        self.conn.close()

    def _stand_old_facts(self, rows: list[tuple[str, object, int]]) -> int:
        """Stand one fact piece and its facts in the old form;
        returns the piece id. rows are (key, record, ordinal)."""
        with self.conn.transaction():
            with self.conn.cursor() as cur:
                cur.execute(OLD_FACTS_SPEC)
                cur.execute(
                    """INSERT INTO design.pieces (path, title, stratum)
                       VALUES ('design/facts.yaml', 'The facts piece', 'fact')
                       RETURNING id"""
                )
                piece_id = cur.fetchone()[0]
                cur.executemany(
                    """INSERT INTO design.facts
                       (piece_id, fact_key, record, ordinal)
                       VALUES (%s, %s, %s::json, %s)""",
                    [
                        (piece_id, key, json.dumps(record), ordinal)
                        for key, record, ordinal in rows
                    ],
                )
        return piece_id

    def test_the_crossing_decomposes_every_value_form(self):
        from gameright.doc.designdb import sections

        self._stand_old_facts(
            [
                ("version", 1, 0),
                ("name", "the desk", 1),
                ("truthy", "1", 2),
                ("enabled", False, 3),
                ("owner", {"name": "the desk", "ids": [1, 2]}, 4),
                ("[0]", {"sentence": "first"}, 5),
                ("[1]", {"sentence": "second"}, 6),
            ]
        )
        with self.conn.transaction():
            result = sections.cross_facts(self.conn)
        self.assertEqual(result, {"facts": 7, "sections": 7})
        projected = {
            key: rec for _, key, rec, _ in sections.current_triples(self.conn)
        }
        self.assertEqual(
            projected,
            {
                "version": 1,
                "name": "the desk",
                "truthy": "1",
                "enabled": False,
                "owner": {"name": "the desk", "ids": [1, 2]},
                "[0]": {"sentence": "first"},
                "[1]": {"sentence": "second"},
            },
        )
        # The string "1" and the number 1 are different records, and
        # the crossing keeps them so: the snapshot's types stand.
        self.assertIsInstance(projected["truthy"], str)
        self.assertIsInstance(projected["version"], int)
        # Crossed rows carry no establishing statement: the
        # crossing's provenance is its landing record.
        with self.conn.cursor() as cur:
            cur.execute(
                "SELECT count(*) FROM design.sections "
                "WHERE statement_id IS NOT NULL"
            )
            self.assertEqual(cur.fetchone()[0], 0)

    def test_the_crossing_refuses_a_second_run(self):
        from gameright.doc.designdb import sections

        self._stand_old_facts([("version", 1, 0)])
        with self.conn.transaction():
            sections.cross_facts(self.conn)
        with self.assertRaises(sections.SectionsError):
            with self.conn.transaction():
                sections.cross_facts(self.conn)

    def test_drop_facts_takes_the_old_table_down(self):
        from gameright.doc.designdb import sections

        self._stand_old_facts([("version", 1, 0)])
        with self.conn.transaction():
            sections.cross_facts(self.conn)
            sections.drop_facts(self.conn)
        with self.conn.cursor() as cur:
            cur.execute(
                """SELECT count(*) FROM information_schema.tables
                   WHERE table_schema = 'design' AND table_name = 'facts'"""
            )
            self.assertEqual(cur.fetchone()[0], 0)
        # The schema's apply does not stand it back up.
        with self.conn.transaction():
            self.schema.apply(self.conn)
        with self.conn.cursor() as cur:
            cur.execute(
                """SELECT count(*) FROM information_schema.tables
                   WHERE table_schema = 'design' AND table_name = 'facts'"""
            )
            self.assertEqual(cur.fetchone()[0], 0)

    def test_a_superseded_statement_reads_superseded_by_its_chain(self):
        # Stand the piece the notes need, then the chain.
        with self.conn.transaction():
            with self.conn.cursor() as cur:
                cur.execute(
                    """INSERT INTO design.pieces (path, title, stratum)
                       VALUES ('design/piece.md', 'The piece', 'prose')"""
                )
            first = self.store.dispatch_note(
                self.conn,
                piece_path="design/piece.md",
                kind="settlement",
                body="The first form.",
            )
            second = self.store.dispatch_note(
                self.conn,
                piece_path="design/piece.md",
                kind="settlement",
                body="The second form.",
                supersedes_id=first,
            )
        snapshot = self.store.read_snapshot(self.conn)
        standings = {s["id"]: s["standing"] for s in snapshot["statements"]}
        self.assertEqual(standings[first], "superseded")
        self.assertEqual(standings[second], "standing")


if __name__ == "__main__":
    unittest.main()
