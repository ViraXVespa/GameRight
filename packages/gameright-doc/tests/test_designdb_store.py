"""The design database's store, crossing, and render (GR #2750),
against a scratch PostgreSQL the caller stands: the DSN stands in
GAMERIGHT_TEST_POSTGRES_DSN (the one DSN form, GR #2632), and the
whole module skips where it does not — the PG families' standing
form. The schema these specimens apply is this package's own
``design`` schema; each case drops and re-applies it, so the
database it runs against must be a scratch the caller owns.
"""
from __future__ import annotations

import os
import sys
import tempfile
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
class DesignDbStoreTests(unittest.TestCase):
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

    def _piece(self, path="design/signal.md", stratum="prose"):
        with self.conn.transaction():
            with self.conn.cursor() as cur:
                cur.execute(
                    "INSERT INTO design.pieces (path, title, stratum) "
                    "VALUES (%s, %s, %s)",
                    (path, "A piece", stratum),
                )

    def test_apply_is_idempotent(self):
        with self.conn.transaction():
            self.schema.apply(self.conn)
            self.schema.apply(self.conn)

    def test_apply_carries_a_standing_statements_table_forward(self):
        # GR #3060: a statements table standing in the shape
        # before the adoption column gains the column from the
        # apply's migration, in the spec's own definition —
        # its standing rows taking the default, boundary.
        with self.conn.transaction():
            with self.conn.cursor() as cur:
                cur.execute("DROP SCHEMA design CASCADE")
                cur.execute("CREATE SCHEMA design")
                cur.execute(
                    "CREATE TABLE design.pieces ("
                    "id BIGSERIAL PRIMARY KEY, "
                    "path TEXT NOT NULL UNIQUE, "
                    "title TEXT NOT NULL DEFAULT '', "
                    "stratum TEXT NOT NULL, "
                    "standing TEXT NOT NULL DEFAULT 'standing', "
                    "created_at TIMESTAMPTZ NOT NULL DEFAULT now(), "
                    "updated_at TIMESTAMPTZ NOT NULL DEFAULT now())"
                )
                cur.execute(
                    "CREATE TABLE design.statements ("
                    "id BIGSERIAL PRIMARY KEY, "
                    "piece_id BIGINT NOT NULL "
                    "REFERENCES design.pieces(id), "
                    "kind TEXT NOT NULL, body TEXT NOT NULL, "
                    "standing TEXT NOT NULL DEFAULT 'standing', "
                    "source TEXT NOT NULL DEFAULT '', "
                    "author TEXT NOT NULL DEFAULT '', "
                    "supersedes_id BIGINT "
                    "REFERENCES design.statements(id), "
                    "created_at TIMESTAMPTZ NOT NULL DEFAULT now())"
                )
                cur.execute(
                    "INSERT INTO design.pieces (path, stratum) "
                    "VALUES ('design/signal.md', 'prose')"
                )
                cur.execute(
                    "INSERT INTO design.statements "
                    "(piece_id, kind, body) "
                    "VALUES (1, 'note', 'A standing row.')"
                )
            self.schema.apply(self.conn)
            with self.conn.cursor() as cur:
                cur.execute(
                    "SELECT adoption FROM design.statements "
                    "WHERE id = 1"
                )
                self.assertEqual(cur.fetchone()[0], "boundary")
                cur.execute(
                    "INSERT INTO design.statements "
                    "(piece_id, kind, body, adoption) "
                    "VALUES (1, 'settlement', 'A harm named.', "
                    "'immediate') RETURNING id"
                )
                self.assertIsNotNone(cur.fetchone())
            # The apply over the carried shape is idempotent.
            self.schema.apply(self.conn)

    def test_dispatch_lands_a_row_with_its_home(self):
        self._piece()
        with self.conn.transaction():
            note_id = self.store.dispatch_note(
                self.conn,
                piece_path="design/signal.md",
                kind="settlement",
                body="The thing is settled thus.",
                source="GameRight#2750",
                author="the test",
            )
        snapshot = self.store.read_snapshot(self.conn)
        self.assertEqual(len(snapshot["statements"]), 1)
        row = snapshot["statements"][0]
        self.assertEqual(row["id"], note_id)
        self.assertEqual(row["kind"], "settlement")
        self.assertEqual(row["body"], "The thing is settled thus.")

    def test_dispatch_states_its_adoption_naming(self):
        # GR #3060 (statement 112): the adoption naming is
        # data on the row, stated at the write — boundary
        # where the dispatch names none, immediate where
        # it names it.
        self._piece()
        with self.conn.transaction():
            self.store.dispatch_note(
                self.conn,
                piece_path="design/signal.md",
                kind="note",
                body="An ordinary note.",
            )
            self.store.dispatch_note(
                self.conn,
                piece_path="design/signal.md",
                kind="settlement",
                body="A change whose continued use is the harm.",
                adoption="immediate",
            )
        snapshot = self.store.read_snapshot(self.conn)
        self.assertEqual(
            [row["adoption"] for row in snapshot["statements"]],
            ["boundary", "immediate"],
        )

    def test_dispatch_refuses_an_unknown_adoption_naming(self):
        self._piece()
        with self.assertRaises(self.store.DesignDbError):
            with self.conn.transaction():
                self.store.dispatch_note(
                    self.conn,
                    piece_path="design/signal.md",
                    kind="note",
                    body="A note naming its adoption amiss.",
                    adoption="whenever",
                )
        snapshot = self.store.read_snapshot(self.conn)
        self.assertEqual(snapshot["statements"], [])

    def test_dispatch_to_an_unstanding_piece_refuses(self):
        with self.assertRaises(self.store.DesignDbError):
            with self.conn.transaction():
                self.store.dispatch_note(
                    self.conn,
                    piece_path="design/does-not-stand.md",
                    kind="note",
                    body="A note with no home.",
                )

    def test_the_schema_itself_refuses_an_unstanding_piece(self):
        import psycopg

        with self.assertRaises(psycopg.errors.ForeignKeyViolation):
            with self.conn.transaction():
                with self.conn.cursor() as cur:
                    cur.execute(
                        "INSERT INTO design.statements "
                        "(piece_id, kind, body) VALUES (999999, 'note', 'x')"
                    )

    def test_crossing_and_render_agree_as_data(self):
        from gameright.doc.designdb import crossing, render

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "design").mkdir()
            (root / "design" / "facts.yaml").write_text(
                "# The facts piece.\n\nversion: 1\nnames:\n  - one\n  - two\n",
                encoding="utf-8",
            )
            (root / "design" / "piece.md").write_text(
                "# The prose piece\n\nIts reasoning stands here.\n",
                encoding="utf-8",
            )
            with self.conn.transaction():
                counts = crossing.cross_tree(self.conn, root)
            self.assertEqual(counts["pieces"], 2)
            self.assertEqual(counts["fact_pieces"], 1)
            self.assertEqual(counts["facts"], 2)
            # The comment head crossed as a statement on the piece.
            snapshot = self.store.read_snapshot(self.conn)
            self.assertEqual(len(snapshot["statements"]), 1)
            self.assertEqual(snapshot["statements"][0]["body"], "The facts piece.")
            # The render writes the file back at data identity, and
            # the drift read agrees.
            with self.conn.transaction():
                render.render_tree(self.conn, root)
            self.assertEqual(render.check_renders(self.conn, root), [])
            self.assertTrue((root / "design" / "design-snapshot.json").exists())
            # Re-crossing the rendered tree is idempotent whole:
            # counts, statements, and titles. The rendered file's
            # only head is the render's generated notice — it never
            # lifts as a statement and never titles the piece.
            with self.conn.transaction():
                again = crossing.cross_tree(self.conn, root)
            self.assertEqual(again["pieces"], 2)
            self.assertEqual(again["facts"], 2)
            self.assertEqual(again["statements"], 0)
            snapshot = self.store.read_snapshot(self.conn)
            self.assertEqual(len(snapshot["statements"]), 1)
            titles = {p["path"]: p["title"] for p in snapshot["pieces"]}
            self.assertEqual(titles["design/facts.yaml"], "The facts piece.")


if __name__ == "__main__":
    unittest.main()
