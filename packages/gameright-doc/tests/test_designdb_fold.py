"""The fold (GR #3032), against a scratch PostgreSQL the
caller stands: the DSN stands in GAMERIGHT_TEST_POSTGRES_DSN,
and the whole module skips where it does not — the PG
families' standing form. Each case drops and re-applies the
design schema, so the database it runs against must be a
scratch the caller owns.

The pinned behaviour: a fold appends exactly one section row
on the statement's piece, established by the statement, its
body the statement's text carried whole under a provenance
head of the closed set (source, author, verbatim origin —
each only where it stands, nothing beyond); the statement's
row is never edited by its fold; the three refusals write
nothing (the statement does not stand, does not stand
`standing`, or already carries its fold); the unfolded set
reads standing prose statements at or above the floor
carrying no fold, and a folded statement leaves the set —
the drain the Document worker's no-loop property stands on.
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


@unittest.skipUnless(DSN and HAVE_DRIVER, "no scratch PostgreSQL named")
class DesignDbFoldTests(unittest.TestCase):
    def setUp(self):
        from gameright.doc.designdb import fold, schema, store

        self.fold = fold
        self.conn = store.connect(DSN)
        self.conn.autocommit = True
        with self.conn.cursor() as cur:
            cur.execute(
                f"DROP SCHEMA IF EXISTS {schema.SCHEMA} CASCADE")
        schema.apply(self.conn)
        with self.conn.cursor() as cur:
            cur.execute(
                "INSERT INTO design.pieces (path, title, stratum) "
                "VALUES ('design/signal.md', 'Signal', 'prose') "
                "RETURNING id")
            self.prose = cur.fetchone()[0]
            cur.execute(
                "INSERT INTO design.pieces (path, title, stratum) "
                "VALUES ('design/routes.yaml', 'Routes', 'fact') "
                "RETURNING id")
            self.fact = cur.fetchone()[0]

    def tearDown(self):
        self.conn.close()

    def _statement(self, piece, body="a ruling", *,
                   kind="settlement", standing="standing",
                   source="", author=""):
        with self.conn.cursor() as cur:
            cur.execute(
                "INSERT INTO design.statements "
                "(piece_id, kind, body, standing, source, author) "
                "VALUES (%s, %s, %s, %s, %s, %s) RETURNING id",
                (piece, kind, body, standing, source, author))
            return cur.fetchone()[0]

    def _sections(self, statement_id):
        with self.conn.cursor() as cur:
            cur.execute(
                "SELECT id, piece_id, slug, ordinal, body, "
                "statement_id FROM design.sections "
                "WHERE statement_id = %s", (statement_id,))
            return cur.fetchall()

    def test_fold_appends_one_section_established_by_the_statement(self):
        sid = self._statement(
            self.prose, "the settlement text",
            source="GameRight#3026", author="main")
        landed = self.fold.fold_statement(self.conn, sid)
        self.assertEqual(landed["statement"], sid)
        self.assertEqual(landed["piece"], "design/signal.md")
        self.assertEqual(landed["slug"], f"statement-{sid}")
        rows = self._sections(sid)
        self.assertEqual(len(rows), 1)
        _, piece_id, slug, ordinal, body, statement_id = rows[0]
        self.assertEqual(piece_id, self.prose)
        self.assertEqual(slug, f"statement-{sid}")
        self.assertEqual(statement_id, sid)
        self.assertEqual(
            body,
            "Source: GameRight#3026\nAuthor: main\n\n"
            "the settlement text")

    def test_fold_carries_the_closed_provenance_set_only(self):
        sid = self._statement(self.prose, "the ruling")
        landed_body = None
        self.fold.fold_statement(
            self.conn, sid,
            source="GameRight#3027 — the Author's commission",
            verbatim_origin="every single NOTIFY on the db has "
                            "to be readable on the signal page.")
        rows = self._sections(sid)
        landed_body = rows[0][4]
        self.assertEqual(
            landed_body,
            "Source: GameRight#3027 — the Author's commission\n"
            "Verbatim origin: every single NOTIFY on the db has "
            "to be readable on the signal page.\n\n"
            "the ruling")

    def test_fold_without_provenance_carries_the_body_alone(self):
        sid = self._statement(self.prose, "bare text")
        self.fold.fold_statement(self.conn, sid)
        rows = self._sections(sid)
        self.assertEqual(rows[0][4], "bare text")

    def test_fold_never_edits_the_statement_row(self):
        sid = self._statement(
            self.prose, "the text", source="", author="main")
        before = self.fold.read_statement(self.conn, sid)
        self.fold.fold_statement(
            self.conn, sid, source="supplied at the origin")
        after = self.fold.read_statement(self.conn, sid)
        self.assertEqual(before, after)
        self.assertEqual(after["source"], "")

    def test_fold_refuses_a_statement_that_does_not_stand(self):
        from gameright.doc.designdb.store import DesignDbError

        with self.assertRaises(DesignDbError):
            self.fold.fold_statement(self.conn, 999999)
        with self.conn.cursor() as cur:
            cur.execute("SELECT count(*) FROM design.sections")
            self.assertEqual(cur.fetchone()[0], 0)

    def test_fold_refuses_a_statement_not_standing(self):
        from gameright.doc.designdb.store import DesignDbError

        sid = self._statement(self.prose, standing="open")
        with self.assertRaises(DesignDbError):
            self.fold.fold_statement(self.conn, sid)
        self.assertEqual(self._sections(sid), [])

    def test_fold_refuses_a_second_fold(self):
        from gameright.doc.designdb.store import DesignDbError

        sid = self._statement(self.prose)
        self.fold.fold_statement(self.conn, sid)
        with self.assertRaises(DesignDbError):
            self.fold.fold_statement(self.conn, sid)
        self.assertEqual(len(self._sections(sid)), 1)

    def test_unfolded_set_reads_prose_at_the_floor_unfolded(self):
        below = self._statement(self.prose, "below the floor")
        first = self._statement(self.prose, "first awaiting")
        fact_stmt = self._statement(self.fact, "a fact note")
        opened = self._statement(
            self.prose, "a question", kind="question",
            standing="open")
        rows = self.fold.unfolded_statements(
            self.conn, floor_id=first)
        ids = [r["id"] for r in rows]
        self.assertEqual(ids, [first])
        self.assertNotIn(below, ids)
        self.assertNotIn(fact_stmt, ids)
        self.assertNotIn(opened, ids)

    def test_a_folded_statement_leaves_the_unfolded_set(self):
        first = self._statement(self.prose, "first awaiting")
        second = self._statement(self.prose, "second awaiting")
        self.fold.fold_statement(self.conn, first)
        rows = self.fold.unfolded_statements(
            self.conn, floor_id=first)
        self.assertEqual([r["id"] for r in rows], [second])
        self.fold.fold_unfolded(self.conn, floor_id=first)
        self.assertEqual(
            self.fold.unfolded_statements(self.conn, floor_id=first),
            [])

    def test_fold_unfolded_supplies_provenance_per_statement(self):
        sid = self._statement(self.prose, "the ruling", author="main")
        self.fold.fold_unfolded(
            self.conn, floor_id=sid,
            provenance={sid: {"source": "GameRight#3028",
                              "verbatim_origin": "her words"}})
        rows = self._sections(sid)
        self.assertEqual(
            rows[0][4],
            "Source: GameRight#3028\nAuthor: main\n"
            "Verbatim origin: her words\n\nthe ruling")


if __name__ == "__main__":
    unittest.main()
