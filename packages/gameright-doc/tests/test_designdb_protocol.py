"""The protocol units (GR #3056), against a scratch PostgreSQL
the caller stands: the DSN stands in GAMERIGHT_TEST_POSTGRES_DSN,
and the whole module skips where it does not — the PG families'
standing form. Each case drops and re-applies the design schema,
so the database it runs against must be a scratch the caller owns.

The pinned behaviour: the population writes the ten units in
DUCTAPE RIG order, each read back from the database in the card's
form — its piece, its typed fields, its sections' text, its
variants — and the two routings at unit grain with every step
required; the population is idempotent by reading (a second run
writes nothing) and restates by appending (a diverged section is
succeeded by a newer row, never edited); the variants register's
standing is checked against the corpus's vocabulary; the render
generates the protocol tree from the pieces and the drift read
judges it by text identity; and the fact projection reads fact
pieces only — a prose piece's fold sections, which carry plain
text, stand outside it (the cure GR #3056's course recorded: the
projection JSON-parsed prose text and the snapshot read died on
the standing database once the fold landed).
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
class DesignDbProtocolTests(unittest.TestCase):
    def setUp(self):
        from gameright.doc.designdb import (
            protocolunits,
            render,
            schema,
            sections,
            store,
        )

        self.protocolunits = protocolunits
        self.render = render
        self.sections = sections
        self.store = store
        self.conn = store.connect(DSN)
        self.conn.autocommit = True
        with self.conn.cursor() as cur:
            cur.execute(f"DROP SCHEMA IF EXISTS {schema.SCHEMA} CASCADE")
        schema.apply(self.conn)

    def tearDown(self):
        self.conn.close()

    def _populate(self):
        with self.conn.transaction():
            return self.protocolunits.populate(self.conn)

    def test_the_ten_units_read_back_in_the_cards_form(self):
        counts = self._populate()
        self.assertEqual(counts["pieces"], 10)
        self.assertEqual(counts["units"], 10)
        # Four standing sections per unit, plus Gather's three
        # variant texts.
        self.assertEqual(counts["sections"], 43)
        units = self.protocolunits.read_units(self.conn)
        self.assertEqual(
            [u["letter"] for u in units],
            ["D", "U", "C", "T", "A", "P", "E", "R", "I", "G"],
        )
        for unit in units:
            self.assertEqual(
                unit["piece"], f"protocol/{unit['name'].lower()}.md"
            )
            self.assertIn(
                unit["tier"], ("machinery", "local-model", "frontier")
            )
            self.assertTrue(unit["mechanical_share"])
            for slug in ("independent", "pairing", "history", "residue"):
                self.assertTrue(unit["sections"][slug], (unit["letter"], slug))
            self.assertTrue(unit["tools"], unit["letter"])
        by_letter = {u["letter"]: u for u in units}
        # Successor notes carry their addressees as data.
        census_notes = {
            a["addressed_to"]
            for a in by_letter["C"]["artefacts"]
            if a["kind"] == "successor-note" and a["direction"] == "out"
        }
        self.assertEqual(census_notes, {"A", "E", "T"})
        fold_record = [
            a
            for a in by_letter["D"]["artefacts"]
            if a["kind"] == "successor-note"
        ]
        self.assertEqual(len(fold_record), 1)
        self.assertIsNone(fold_record[0]["addressed_to"])
        # GR #3042's population stands as rows: the filing gap on
        # the filing units, the slot-install gap on Implement.
        self.assertTrue(
            any("filing mechanics" in g for g in by_letter["A"]["gaps"])
        )
        self.assertTrue(
            any("slot install" in g for g in by_letter["I"]["gaps"])
        )
        # Gather's three generations stand as its variants.
        variants = by_letter["G"]["variants"]
        self.assertEqual(
            {v["name"] for v in variants},
            {"mechanical-seed", "gather-session", "local-model-chain"},
        )
        self.assertTrue(all(v["standing"] == "standing" for v in variants))
        self.assertIn(
            "variant/local-model-chain/text", by_letter["G"]["sections"]
        )

    def test_the_routings_stand_at_unit_grain(self):
        self._populate()
        routings = {
            r["name"]: r for r in self.protocolunits.read_routings(self.conn)
        }
        self.assertEqual(
            set(routings), {"gather-uip-document", "whole-course"}
        )
        self.assertEqual(routings["gather-uip-document"]["label"], "GUIPD")
        for routing in routings.values():
            self.assertEqual(
                [(s["unit"], s["standing"]) for s in routing["steps"]],
                [
                    ("G", "required"),
                    ("U", "required"),
                    ("I", "required"),
                    ("P", "required"),
                    ("D", "required"),
                ],
            )

    def test_populate_is_idempotent_by_reading(self):
        self._populate()
        with self.conn.cursor() as cur:
            cur.execute("SELECT count(*) FROM design.sections")
            before = cur.fetchone()[0]
        counts = self._populate()
        self.assertEqual(
            counts,
            {"pieces": 0, "units": 0, "sections": 0, "children": 0,
             "routings": 0},
        )
        with self.conn.cursor() as cur:
            cur.execute("SELECT count(*) FROM design.sections")
            self.assertEqual(cur.fetchone()[0], before)

    def test_a_diverged_section_is_restated_by_appending(self):
        self._populate()
        with self.conn.cursor() as cur:
            cur.execute(
                "SELECT id FROM design.pieces "
                "WHERE path = 'protocol/document.md'"
            )
            piece_id = cur.fetchone()[0]
            cur.execute(
                "SELECT COALESCE(MAX(ordinal), -1) + 1 FROM "
                "design.sections WHERE piece_id = %s",
                (piece_id,),
            )
            ordinal = cur.fetchone()[0]
            cur.execute(
                "INSERT INTO design.sections (piece_id, slug, "
                "ordinal, body) VALUES (%s, 'residue', %s, %s)",
                (piece_id, ordinal, "a hand's divergence"),
            )
            cur.execute(
                "SELECT count(*) FROM design.sections "
                "WHERE piece_id = %s",
                (piece_id,),
            )
            before = cur.fetchone()[0]
        self._populate()
        with self.conn.cursor() as cur:
            cur.execute(
                "SELECT count(*) FROM design.sections "
                "WHERE piece_id = %s",
                (piece_id,),
            )
            self.assertEqual(cur.fetchone()[0], before + 1)
            cur.execute(
                "SELECT body FROM design.current_sections "
                "WHERE piece_id = %s AND slug = 'residue'",
                (piece_id,),
            )
            self.assertNotEqual(cur.fetchone()[0], "a hand's divergence")

    def test_the_variants_register_checks_its_standing(self):
        self._populate()
        with self.assertRaises(Exception):
            with self.conn.cursor() as cur:
                cur.execute(
                    "INSERT INTO design.protocol_variants "
                    "(unit, name, purpose, standing) VALUES "
                    "('G', 'bogus', '', 'unvocabularied')"
                )

    def test_a_unit_piece_standing_as_fact_is_refused(self):
        with self.conn.cursor() as cur:
            cur.execute(
                "INSERT INTO design.pieces (path, title, stratum) "
                "VALUES ('protocol/document.md', 'Document', 'fact')"
            )
        with self.assertRaises(self.store.DesignDbError):
            self._populate()

    def test_the_render_generates_the_protocol_tree(self):
        self._populate()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "design").mkdir()
            written = self.render.render_tree(self.conn, root)
            self.assertEqual(written["protocol_files"], 10)
            for name in (
                "document", "understand", "census", "triage", "audit",
                "prove", "estimate", "report", "implement", "gather",
            ):
                self.assertTrue((root / "protocol" / f"{name}.md").exists())
            text = (root / "protocol" / "document.md").read_text(
                encoding="utf-8"
            )
            self.assertIn("Tier: machinery", text)
            self.assertIn("## Artefacts in", text)
            self.assertIn("## Independent", text)
            self.assertIn("the fold", text)
            self.assertEqual(self.render.check_renders(self.conn, root), [])
            (root / "protocol" / "document.md").write_text(
                text + "\na hand's edit\n", encoding="utf-8"
            )
            drift = self.render.check_renders(self.conn, root)
            self.assertTrue(
                any(d.startswith("protocol/document.md") for d in drift),
                drift,
            )

    def test_the_fact_projection_reads_fact_pieces_only(self):
        with self.conn.cursor() as cur:
            cur.execute(
                "INSERT INTO design.pieces (path, title, stratum) "
                "VALUES ('design/prose.md', 'Prose', 'prose') "
                "RETURNING id"
            )
            prose_id = cur.fetchone()[0]
            cur.execute(
                "INSERT INTO design.pieces (path, title, stratum) "
                "VALUES ('design/facts.yaml', 'Facts', 'fact') "
                "RETURNING id"
            )
            fact_id = cur.fetchone()[0]
            # A fold-form section: plain text in the body.
            cur.execute(
                "INSERT INTO design.sections (piece_id, slug, "
                "ordinal, body) VALUES (%s, 'statement-1', 0, %s)",
                (prose_id, "Source: a card\n\nthe folded text"),
            )
        body, document = self.sections.value_to_row({"key": "value"})
        with self.conn.cursor() as cur:
            cur.execute(
                "INSERT INTO design.sections (piece_id, slug, "
                "ordinal, body, document) VALUES (%s, 'key', 0, "
                "%s, %s::json)",
                (fact_id, body, document),
            )
        snapshot = self.store.read_snapshot(self.conn)
        fact_pieces = {f["piece_id"] for f in snapshot["facts"]}
        self.assertEqual(fact_pieces, {fact_id})
        texts = {
            (pid, slug): text
            for pid, slug, text, _o in self.sections.current_texts(
                self.conn
            )
        }
        self.assertEqual(
            texts[(prose_id, "statement-1")],
            "Source: a card\n\nthe folded text",
        )


if __name__ == "__main__":
    unittest.main()
