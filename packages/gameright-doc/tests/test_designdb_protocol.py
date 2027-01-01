"""The protocol units (GR #3056), against a scratch PostgreSQL
the caller stands: the DSN stands in GAMERIGHT_TEST_POSTGRES_DSN,
and the whole module skips where it does not — the PG families'
standing form. Each case drops and re-applies the design schema,
so the database it runs against must be a scratch the caller owns.

The pinned behaviour: the population writes the ten units in
DUCTAPE RIG order, each read back from the database in the card's
form — its piece, its typed fields, its sections' text, its
variants — and the two routings at unit grain with every step
required; every unit and routing row carries its level and owner
(statement 134: this population harness / GameRight), the level
checked against its vocabulary while a project-level row stands
as data the shape admits, and the population's migration states
the two columns on a table the earlier population stood up
without them; the population is idempotent by reading (a second
run writes nothing) and restates by appending (a diverged section
is succeeded by a newer row, never edited); the variants
register's standing is checked against the corpus's vocabulary;
the render generates the protocol tree from the pieces and the
drift read judges it by text identity; and the fact projection
reads fact pieces only — a prose piece's fold sections, which
carry plain text, stand outside it (the cure GR #3056's course
recorded: the projection JSON-parsed prose text and the snapshot
read died on the standing database once the fold landed).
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
        # Four standing sections per unit, plus Gather's four
        # variant texts.
        self.assertEqual(counts["sections"], 44)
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
            # Statement 134: this population is the harness's own
            # — every unit row states it as data.
            self.assertEqual(unit["level"], "harness")
            self.assertEqual(unit["owner"], "GameRight")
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
        # GR #3042's population stood as rows; GR #3059's build
        # retired the gaps its cures closed — the filing mechanics
        # on the filing units, Triage's unbuilt flow, Estimate's
        # missing measures read — and their tool rows name the
        # built commands. The slot-install gap on Implement
        # stands: it was never this course's named cure.
        for letter in ("C", "A", "R"):
            self.assertFalse(
                any("filing mechanics" in g
                    for g in by_letter[letter]["gaps"]),
                letter)
            self.assertTrue(
                any(t["tool"] == "gameright status issue-file"
                    for t in by_letter[letter]["tools"]),
                letter)
        self.assertEqual(by_letter["T"]["gaps"], [])
        self.assertTrue(
            any("issue-sort" in t["form"]
                for t in by_letter["T"]["tools"]))
        self.assertEqual(by_letter["E"]["gaps"], [])
        self.assertTrue(
            any(t["tool"] == "gameright signal worktrees"
                for t in by_letter["E"]["tools"]))
        self.assertTrue(
            any("slot install" in g for g in by_letter["I"]["gaps"])
        )
        # Gather's forms stand as its variants, as GR #3061's
        # re-verification settled them on its measures: the
        # gather session the standing form at frontier tier,
        # the seed its floor, the six-role chain superseded
        # (never carried into this system), the pick open and
        # not chosen; Gather's re-verification gap stands
        # closed.
        self.assertEqual(by_letter["G"]["tier"], "frontier")
        self.assertEqual(by_letter["G"]["gaps"], [])
        variants = by_letter["G"]["variants"]
        self.assertEqual(
            {v["name"] for v in variants},
            {"mechanical-seed", "gather-session",
             "local-model-chain", "local-model-pick"},
        )
        self.assertEqual(
            {v["name"]: v["standing"] for v in variants},
            {"mechanical-seed": "standing",
             "gather-session": "standing",
             "local-model-chain": "superseded",
             "local-model-pick": "open"},
        )
        self.assertIn(
            "variant/local-model-chain/text", by_letter["G"]["sections"]
        )
        self.assertIn(
            "variant/local-model-pick/text", by_letter["G"]["sections"]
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
            self.assertEqual(routing["level"], "harness")
            self.assertEqual(routing["owner"], "GameRight")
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

    def test_the_level_is_checked_and_a_project_row_stands(self):
        self._populate()
        # Statement 134: the shape admits a project's own record
        # as data — stated as that project's, at its own level —
        # beside the harness's rows, never merged into them.
        with self.conn.cursor() as cur:
            cur.execute(
                "INSERT INTO design.protocol_routings "
                "(name, label, level, owner) VALUES "
                "('a-projects-own', '', 'project', 'DepthDriver')"
            )
        routings = {
            r["name"]: r for r in self.protocolunits.read_routings(self.conn)
        }
        self.assertEqual(routings["a-projects-own"]["level"], "project")
        self.assertEqual(routings["a-projects-own"]["owner"], "DepthDriver")
        self.assertEqual(routings["whole-course"]["level"], "harness")
        # And the level itself is a checked vocabulary, on both
        # tables that carry it.
        with self.assertRaises(Exception):
            with self.conn.cursor() as cur:
                cur.execute(
                    "INSERT INTO design.protocol_routings "
                    "(name, label, level, owner) VALUES "
                    "('bogus', '', 'unvocabularied', 'GameRight')"
                )
        with self.assertRaises(Exception):
            with self.conn.cursor() as cur:
                cur.execute(
                    "UPDATE design.protocol_units "
                    "SET level = 'unvocabularied' WHERE letter = 'D'"
                )

    def test_the_population_states_the_columns_on_a_table_without(self):
        # The migration (statement 134, gained in the build): a
        # table the earlier population stood up without the two
        # columns gains them from the population act itself, its
        # standing rows stated harness / GameRight.
        self._populate()
        with self.conn.cursor() as cur:
            cur.execute(
                "ALTER TABLE design.protocol_units DROP COLUMN level"
            )
            cur.execute(
                "ALTER TABLE design.protocol_units DROP COLUMN owner"
            )
            cur.execute(
                "ALTER TABLE design.protocol_routings DROP COLUMN level"
            )
            cur.execute(
                "ALTER TABLE design.protocol_routings DROP COLUMN owner"
            )
        self._populate()
        units = self.protocolunits.read_units(self.conn)
        self.assertTrue(
            all(
                u["level"] == "harness" and u["owner"] == "GameRight"
                for u in units
            )
        )
        routings = self.protocolunits.read_routings(self.conn)
        self.assertTrue(
            all(
                r["level"] == "harness" and r["owner"] == "GameRight"
                for r in routings
            )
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
            self.assertIn("Level: harness", text)
            self.assertIn("Owner: GameRight", text)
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
