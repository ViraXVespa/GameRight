"""The codemap family (GR #3065), against a scratch PostgreSQL
the caller stands: the DSN stands in GAMERIGHT_TEST_POSTGRES_DSN,
and the whole module skips where it does not — the PG families'
standing form. Each case drops and re-applies the design schema,
stands the rows' head piece and the fragments' registrations as
prose pieces (their standing form at the crossing), and stands a
scratch tree carrying the head file and its fragments, so the
population seeds from the files exactly as it will live.

The pinned behaviour: the population states one row per system,
keyed by the fragment's slug, its paths as child rows carrying
the tick as authored, its resolved path, and the separator that
follows it in the cell — so the composed table renders
byte-for-byte as the fragments composed, semicolon cells
included; a second population restates nothing; the fragment
registrations retire in the same act, a standing change, never
a delete; door and jobs derive at read through the routes
family's join, the doorless declaration reading as itself, an
ungoverned row reading undecided; a row write supersedes and
fires the design notice; a created row stands undecided; a
retirement appends the terminal standing and the composition
carries the row no longer; the render carries the table and
the drift check reads it; and a tree without fragments is
refused in plain words with nothing written.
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

HEAD_TEXT = (
    "# Code-map rows\n\nThe head prose.\n\n"
    "| System | Live |\n| --- | --- |\n"
)
FRAGMENTS = {
    "alpha-system": "| alpha system — the first | `src/a.py`, `src/b.py`; `tools/` |\n",
    "beta": "| beta | `src/c.py` |\n",
}
COMPOSED = HEAD_TEXT + "".join(FRAGMENTS[s] for s in sorted(FRAGMENTS))


@unittest.skipUnless(DSN and HAVE_DRIVER, "no scratch PostgreSQL named")
class DesignDbCodemapTests(unittest.TestCase):
    def setUp(self):
        from gameright.doc.designdb import (
            codemaprows,
            protocolunits,
            render,
            routes,
            schema,
            sections,
            store,
        )

        self.codemaprows = codemaprows
        self.protocolunits = protocolunits
        self.render = render
        self.routes = routes
        self.schema = schema
        self.sections = sections
        self.store = store
        self.conn = store.connect(DSN)
        self.conn.autocommit = True
        with self.conn.cursor() as cur:
            cur.execute(f"DROP SCHEMA IF EXISTS {schema.SCHEMA} CASCADE")
        schema.apply(self.conn)
        self._stand_piece("design/code-map-rows.md", "prose")
        for slug in FRAGMENTS:
            self._stand_piece(f"design/code-map-rows.d/{slug}.md", "prose")
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        frag_dir = self.root / "design/code-map-rows.d"
        frag_dir.mkdir(parents=True)
        (self.root / "design/code-map-rows.md").write_text(
            HEAD_TEXT, encoding="utf-8"
        )
        for slug, line in FRAGMENTS.items():
            (frag_dir / f"{slug}.md").write_text(line, encoding="utf-8")

    def tearDown(self):
        self.conn.close()
        self.tmp.cleanup()

    def _stand_piece(self, path, stratum, records=None):
        with self.conn.cursor() as cur:
            cur.execute(
                "INSERT INTO design.pieces (path, title, stratum) "
                "VALUES (%s, '', %s) RETURNING id",
                (path, stratum),
            )
            piece_id = cur.fetchone()[0]
            for ordinal, (slug, value) in enumerate((records or {}).items()):
                body, document = self.sections.value_to_row(value)
                cur.execute(
                    "INSERT INTO design.sections (piece_id, slug, "
                    "ordinal, body, document) VALUES (%s, %s, %s, "
                    "%s, %s::json)",
                    (piece_id, slug, ordinal, body, document),
                )
        return piece_id

    def _populate(self):
        with self.conn.transaction():
            return self.codemaprows.populate(self.conn, self.root)

    def _one(self, sql, params=()):
        with self.conn.cursor() as cur:
            cur.execute(sql, params)
            return cur.fetchone()[0]

    def test_population_stands_rows_and_retires_registrations(self):
        counts = self._populate()
        self.assertEqual(counts["rows"], 2)
        self.assertEqual(counts["head"], 1)
        self.assertEqual(counts["pieces_retired"], 2)
        family = self.codemaprows.read_codemap(self.conn)
        self.assertEqual(family["head"], HEAD_TEXT)
        self.assertEqual(
            [r["slug"] for r in family["rows"]], ["alpha-system", "beta"]
        )
        alpha = family["rows"][0]
        self.assertEqual(alpha["system"], "alpha system — the first")
        self.assertEqual(
            alpha["live"], "`src/a.py`, `src/b.py`; `tools/`"
        )
        self.assertEqual(
            [
                (p["tick"], p["resolved"], p["separator"], p["ordinal"])
                for p in alpha["paths"]
            ],
            [
                ("src/a.py", "src/a.py", ", ", 0),
                ("src/b.py", "src/b.py", "; ", 1),
                ("tools/", "tools/", "", 2),
            ],
        )
        self.assertEqual(
            self.codemaprows.composed_text(self.conn), COMPOSED
        )
        standings = self._one(
            "SELECT count(*) FROM design.pieces "
            "WHERE path LIKE %s AND standing = 'retired'",
            ("design/code-map-rows.d/%",),
        )
        self.assertEqual(standings, 2)
        again = self._populate()
        self.assertEqual(
            again,
            {"rows": 0, "paths": 0, "head": 0, "pieces_retired": 0},
        )

    def test_the_composition_order_is_the_fragments_order(self):
        # The standing composition sorts the fragments by name
        # with extension, under which a hyphenated extension
        # of a name precedes the name itself; the render from
        # the rows carries that order whole, or it is not the
        # fragments' render.
        other = Path(self.tmp.name) / "other"
        frag_dir = other / "design/code-map-rows.d"
        frag_dir.mkdir(parents=True)
        (other / "design/code-map-rows.md").write_text(
            HEAD_TEXT, encoding="utf-8"
        )
        for slug, system in (
            ("gameright-godot", "gameright-godot — the base"),
            ("gameright-godot-shot", "gameright-godot-shot — the shots"),
        ):
            self._stand_piece(f"design/code-map-rows.d/{slug}.md", "prose")
            (frag_dir / f"{slug}.md").write_text(
                f"| {system} | `src/x.py` |\n", encoding="utf-8"
            )
        with self.conn.transaction():
            self.codemaprows.populate(self.conn, other)
        composed = self.codemaprows.composed_text(self.conn)
        self.assertLess(
            composed.index("gameright-godot-shot —"),
            composed.index("gameright-godot —"),
        )

    def test_join_derives_door_jobs_and_doorless(self):
        with self.conn.transaction():
            self.protocolunits.populate(self.conn)
        self._stand_piece(
            "design/routes.yaml",
            "fact",
            {
                "boot": {
                    "owner": "Vira",
                    "agents": "AGENTS.md",
                    "paths": {"default": "CONVENTIONS.md"},
                },
                "boot_max": {"default": ["AGENTS.md"]},
                "boot_budgets": {"files": {"AGENTS.md": 4096}, "sets": {}},
                "requires": {"default": ["protocol/worker.md"]},
                "file_components": {
                    "core": {"paths": ["packages/gameright-core/*"]}
                },
                "indexes": {"topics": "design/README.md"},
                "gates": {
                    "maintenance": {
                        "file": "protocol/surface-cloud.md",
                        "when": "a maintenance job runs",
                    }
                },
                "worktree_roles": {
                    "trunk": ["protocol/worker.md"],
                    "gather": {
                        "units": ["G"],
                        "files": ["protocol/slice.md"],
                    },
                },
                "worktree_routings": {"gather-only": {"gather": ["gather"]}},
                "doorless_systems": ["beta"],
            },
        )
        self._stand_piece(
            "design/routes.d/alpha.yaml",
            "fact",
            {
                "file": "design/alpha.md",
                "read_when": "the alpha system",
                "systems": ["alpha system"],
                "jobs": {"build": "design/alpha-build.md"},
            },
        )
        with self.conn.transaction():
            self.routes.populate(self.conn)
        self._populate()
        family = self.codemaprows.read_codemap(self.conn)
        by_slug = {r["slug"]: r for r in family["rows"]}
        self.assertEqual(by_slug["alpha-system"]["door"], "alpha")
        self.assertEqual(
            by_slug["alpha-system"]["jobs"],
            [("build", "design/alpha-build.md")],
        )
        self.assertFalse(by_slug["alpha-system"]["doorless"])
        self.assertIsNone(by_slug["beta"]["door"])
        self.assertTrue(by_slug["beta"]["doorless"])
        with self.conn.transaction():
            self.codemaprows.write_row(
                self.conn, "gamma — ungoverned", "`src/g.py`"
            )
        family = self.codemaprows.read_codemap(self.conn)
        gamma = {r["slug"]: r for r in family["rows"]}["gamma"]
        self.assertIsNone(gamma["door"])
        self.assertFalse(gamma["doorless"])

    def test_write_row_supersedes_and_fires_the_notice(self):
        self._populate()
        with self.conn.transaction():
            row = self.codemaprows.write_row(
                self.conn, "beta", "`src/c.py`, `src/d.py`"
            )
        self.assertEqual(row["standing"], "standing")
        self.assertEqual(
            [p["tick"] for p in row["paths"]], ["src/c.py", "src/d.py"]
        )
        history = self._one(
            "SELECT count(*) FROM design.codemap_rows WHERE slug = 'beta'"
        )
        self.assertEqual(history, 2)
        superseded = self._one(
            "SELECT count(*) FROM design.codemap_rows "
            "WHERE slug = 'beta' AND standing = 'superseded'"
        )
        self.assertEqual(superseded, 1)
        notices = self._one(
            "SELECT count(*) FROM design.notices "
            "WHERE channel = 'gameright_design'"
        )
        self.assertGreaterEqual(notices, 1)

    def test_retirement_appends_the_terminal_standing(self):
        self._populate()
        with self.conn.transaction():
            row = self.codemaprows.retire_row(self.conn, "beta")
        self.assertEqual(row["standing"], "retired")
        composed = self.codemaprows.composed_text(self.conn)
        self.assertNotIn("beta", composed)
        with self.assertRaises(self.store.DesignDbError):
            with self.conn.transaction():
                self.codemaprows.retire_row(self.conn, "beta")

    def test_render_carries_the_table_and_check_reads_it(self):
        self._populate()
        with self.conn.transaction():
            self.render.render_tree(self.conn, self.root)
        written = (self.root / "design/code-map-rows.md").read_text(
            encoding="utf-8"
        )
        self.assertEqual(written, COMPOSED)
        self.assertEqual(self.render.check_renders(self.conn, self.root), [])
        (self.root / "design/code-map-rows.md").write_text(
            written + "| stray | `x.py` |\n", encoding="utf-8"
        )
        drift = self.render.check_renders(self.conn, self.root)
        self.assertTrue(
            any("code-map-rows.md" in line for line in drift), drift
        )

    def test_population_refuses_a_tree_without_fragments(self):
        bare = Path(self.tmp.name) / "bare"
        (bare / "design").mkdir(parents=True)
        (bare / "design/code-map-rows.md").write_text(
            HEAD_TEXT, encoding="utf-8"
        )
        with self.assertRaises(self.store.DesignDbError):
            with self.conn.transaction():
                self.codemaprows.populate(self.conn, bare)
        self.assertEqual(
            self._one("SELECT count(*) FROM design.codemap_rows"), 0
        )


if __name__ == "__main__":
    unittest.main()
