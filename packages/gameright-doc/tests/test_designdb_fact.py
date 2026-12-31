"""The design database's fact route (GR #2852; the sections form,
GR #2972): one fact record stated or restated whole through
``store.state_section`` — a section under an establishing
statement — and the ``design_fact`` handler, against a scratch
PostgreSQL the caller
stands: the DSN stands in GAMERIGHT_TEST_POSTGRES_DSN (the one DSN
form, GR #2632), and the whole module skips where it does not —
the PG families' standing form. The schema these specimens apply
is this package's own ``design`` schema; each case drops and
re-applies it, so the database it runs against must be a scratch
the caller owns.
"""
from __future__ import annotations

import json
import os
import sys
import tempfile
import types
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
class DesignDbFactTests(unittest.TestCase):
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

    def _tree(self, files: dict[str, str]) -> Path:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        (root / "design").mkdir()
        for rel, text in files.items():
            (root / rel).write_text(text, encoding="utf-8")
        return root

    def _cross(self, root: Path):
        from gameright.doc.designdb import crossing

        with self.conn.transaction():
            return crossing.cross_tree(self.conn, root)

    def _facts(self, piece_path: str) -> dict:
        snapshot = self.store.read_snapshot(self.conn)
        by_id = {p["id"]: p["path"] for p in snapshot["pieces"]}
        return {
            f["key"]: f["record"]
            for f in snapshot["facts"]
            if by_id[f["piece_id"]] == piece_path
        }

    def test_a_fact_stated_through_the_route_reads_back(self):
        from gameright.doc.designdb import factsio, render

        root = self._tree(
            {"design/facts.yaml": "# The facts piece.\n\nversion: 1\n"}
        )
        self._cross(root)
        with self.conn.transaction():
            stated = self.store.state_section(
                self.conn,
                piece_path="design/facts.yaml",
                fact_key="owner",
                record={"name": "the desk"},
            )
        self.assertIsNone(stated["supersedes"])
        # The row stands, appended after the piece's standing rows.
        self.assertEqual(
            self._facts("design/facts.yaml"),
            {"version": 1, "owner": {"name": "the desk"}},
        )
        snapshot = self.store.read_snapshot(self.conn)
        ordinals = {
            f["key"]: f["ordinal"]
            for f in snapshot["facts"]
        }
        self.assertEqual(ordinals, {"version": 0, "owner": 1})
        # The render carries it, and the drift read agrees.
        with self.conn.transaction():
            render.render_tree(self.conn, root)
        standing = factsio.parse_fact_file(
            "design/facts.yaml",
            (root / "design" / "facts.yaml").read_text(encoding="utf-8"),
        )
        self.assertEqual(standing["owner"], {"name": "the desk"})
        self.assertEqual(render.check_renders(self.conn, root), [])

    def test_a_restatement_names_what_it_supersedes_and_the_chain_stands(self):
        from gameright.doc.designdb import render

        root = self._tree(
            {"design/facts.yaml": "# The facts piece.\n\nversion: 1\n"}
        )
        self._cross(root)
        with self.conn.transaction():
            first = self.store.state_section(
                self.conn,
                piece_path="design/facts.yaml",
                fact_key="version",
                record=2,
            )
        self.assertEqual(first["supersedes"], 1)
        with self.conn.transaction():
            second = self.store.state_section(
                self.conn,
                piece_path="design/facts.yaml",
                fact_key="version",
                record=3,
            )
        # The chain reads in the route's returns: each restatement
        # names the record that stood before it. Sections append:
        # the restatement is a newer row, not the same row edited —
        # both statements and both sections stand in the tables,
        # and exactly one current row stands at the key, at its
        # standing ordinal.
        self.assertEqual(second["supersedes"], 2)
        self.assertNotEqual(second["id"], first["id"])
        self.assertNotEqual(second["statement"], first["statement"])
        with self.conn.cursor() as cur:
            cur.execute(
                "SELECT count(*) FROM design.sections WHERE slug = 'version'"
            )
            self.assertEqual(cur.fetchone()[0], 3)
        self.assertEqual(self._facts("design/facts.yaml"), {"version": 3})
        snapshot = self.store.read_snapshot(self.conn)
        rows = [f for f in snapshot["facts"] if f["key"] == "version"]
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["ordinal"], 0)
        with self.conn.transaction():
            render.render_tree(self.conn, root)
        self.assertEqual(render.check_renders(self.conn, root), [])

    def test_a_standing_list_record_restates_by_its_key(self):
        root = self._tree(
            {"design/list.yaml": "# The list piece.\n\n- one\n- two\n"}
        )
        self._cross(root)
        with self.conn.transaction():
            stated = self.store.state_section(
                self.conn,
                piece_path="design/list.yaml",
                fact_key="[1]",
                record="dos",
            )
        self.assertEqual(stated["supersedes"], "two")
        self.assertEqual(
            self._facts("design/list.yaml"), {"[0]": "one", "[1]": "dos"}
        )

    def test_refusals_write_nothing(self):
        root = self._tree(
            {
                "design/facts.yaml": "# The facts piece.\n\nversion: 1\n",
                "design/facts.toml": "# The TOML piece.\n\nversion = 1\n",
                "design/piece.md": "# The prose piece\n\nIts reasoning.\n",
            }
        )
        self._cross(root)
        before = self.store.read_snapshot(self.conn)["facts"]

        def refused(**kwargs):
            with self.assertRaises(self.store.DesignDbError):
                with self.conn.transaction():
                    self.store.state_section(self.conn, **kwargs)

        # A piece that does not stand.
        refused(
            piece_path="design/does-not-stand.yaml",
            fact_key="version",
            record=2,
        )
        # A prose piece carries no fact records.
        refused(piece_path="design/piece.md", fact_key="version", record=2)
        # A record that is not JSON-carried data.
        refused(
            piece_path="design/facts.yaml",
            fact_key="bad",
            record={"a", "set"},
        )
        # A record the piece's file form cannot carry: a table
        # nested in a table stands outside the TOML writer's subset.
        refused(
            piece_path="design/facts.toml",
            fact_key="deep",
            record={"deeper": {"x": 1}},
        )
        # A new list-grained key: a list's positions are the
        # crossing's act, not the route's.
        refused(
            piece_path="design/facts.yaml", fact_key="[0]", record="x"
        )
        # An empty key.
        refused(piece_path="design/facts.yaml", fact_key=" ", record=2)
        self.assertEqual(self.store.read_snapshot(self.conn)["facts"], before)

    def test_the_handler_states_and_renders_in_one_act(self):
        from gameright.doc import designdb

        root = self._tree(
            {"design/facts.yaml": "# The facts piece.\n\nversion: 1\n"}
        )
        self._cross(root)
        lines: list[str] = []
        ctx = types.SimpleNamespace(
            args=types.SimpleNamespace(
                piece="design/facts.yaml",
                key="owner",
                record='{"name": "the desk"}',
                ordinal=None,
                root=str(root),
            ),
            out=types.SimpleNamespace(line=lines.append),
        )
        os.environ["GAMERIGHT_DESIGN_DSN"] = DSN
        try:
            verdict, payload = designdb.design_fact(ctx)
        finally:
            del os.environ["GAMERIGHT_DESIGN_DSN"]
        self.assertEqual(verdict, "PASS")
        self.assertFalse(payload["superseded"])
        # The render followed in the same act: the tree's file and
        # its snapshot both carry the stated record.
        text = (root / "design" / "facts.yaml").read_text(encoding="utf-8")
        self.assertIn("the desk", text)
        snapshot = json.loads(
            (root / "design" / "design-snapshot.json").read_text(
                encoding="utf-8"
            )
        )
        owners = [
            f for f in snapshot["facts"] if f["key"] == "owner"
        ]
        self.assertEqual(len(owners), 1)

    def test_the_handler_refuses_malformed_json_and_writes_nothing(self):
        from gameright.doc import designdb

        root = self._tree(
            {"design/facts.yaml": "# The facts piece.\n\nversion: 1\n"}
        )
        self._cross(root)
        before = self.store.read_snapshot(self.conn)["facts"]
        lines: list[str] = []
        ctx = types.SimpleNamespace(
            args=types.SimpleNamespace(
                piece="design/facts.yaml",
                key="version",
                record="{not json",
                ordinal=None,
                root=str(root),
            ),
            out=types.SimpleNamespace(line=lines.append),
        )
        verdict, payload = designdb.design_fact(ctx)
        self.assertEqual(verdict, "FAIL")
        self.assertEqual(payload["error"], "malformed-record")
        self.assertEqual(self.store.read_snapshot(self.conn)["facts"], before)


if __name__ == "__main__":
    unittest.main()
