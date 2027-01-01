"""The State schema's working state (GR #3070), against a
scratch PostgreSQL the caller stands: the DSN stands in
GAMERIGHT_TEST_POSTGRES_DSN, and the whole module skips
where it does not — the PG families' standing form. Each
case drops and re-applies both schemas fresh.

The pinned behaviour: a course's row and its items stand
as current state, restated in place; the population
crosses a working list whole from its files (its
past-tense section crossing in neither form), reconciles
against the files, and writes nothing on a re-run; and
the closure — its own named act — resolves every open
item in the act, writes a carried item under the
successor before the closing course's rows retire, and
refuses in plain words where an open item names no
disposition, nothing deleted.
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

INDEX = """---
id: working-list
---

# The working list

| Job | Open |
| --- | --- |
| Alpha | [alpha.md](course-correction-working-list/alpha.md) |
| Beta | [beta.md](course-correction-working-list/beta.md) |
| Landed | [landed.md](course-correction-working-list/landed.md) |
"""

ALPHA = """## Alpha

- **First item** · the desk · its account
  continues here.
- **Second item** alone.
"""

BETA = """## Beta

- **Third item** whole.
"""

LANDED = """## Landed

Steps 1-3, each on its landing record.
"""


def _fixture_tree(root: Path) -> Path:
    folder = root / "state" / "course-correction-working-list"
    folder.mkdir(parents=True)
    (root / "state" / "course-correction-working-list.md").write_text(
        INDEX, encoding="utf-8"
    )
    (folder / "alpha.md").write_text(ALPHA, encoding="utf-8")
    (folder / "beta.md").write_text(BETA, encoding="utf-8")
    (folder / "landed.md").write_text(LANDED, encoding="utf-8")
    return root


@unittest.skipUnless(HAVE_DRIVER and DSN,
                     "needs GAMERIGHT_TEST_POSTGRES_DSN")
class StateWorkingTests(unittest.TestCase):
    def setUp(self):
        from gameright.doc.designdb import (
            schema,
            stateschema,
            stateworking,
            store,
        )

        self.stateworking = stateworking
        self.store = store
        self.conn = store.connect(DSN)
        self.conn.autocommit = True
        with self.conn.cursor() as cur:
            cur.execute("DROP SCHEMA IF EXISTS state CASCADE")
            cur.execute(
                f"DROP SCHEMA IF EXISTS {schema.SCHEMA} CASCADE"
            )
        schema.apply(self.conn)
        stateschema.apply(self.conn)

    def tearDown(self):
        self.conn.close()

    def _course(self, key="specimen", title="The Specimen Course",
                standing="standing"):
        with self.conn.transaction():
            return self.stateworking.write_course(
                self.conn, key, title, standing
            )

    def _item(self, course, section, body, **kw):
        with self.conn.transaction():
            return self.stateworking.write_item(
                self.conn, course, section, body, **kw
            )

    def test_tables_shape_and_no_level_or_owner(self):
        cols = self.stateworking._rows(
            self.conn,
            "SELECT table_name, column_name FROM "
            "information_schema.columns "
            "WHERE table_schema = 'state' AND table_name IN "
            "('working_courses', 'working_items') "
            "ORDER BY table_name, ordinal_position",
        )
        shape = {}
        for table, column in cols:
            shape.setdefault(table, []).append(column)
        self.assertEqual(
            shape["working_courses"],
            ["id", "key", "title", "standing", "successor_key",
             "opened_at", "updated_at", "closed_at"],
        )
        self.assertEqual(
            shape["working_items"],
            ["id", "course_id", "section", "ordinal", "body",
             "standing", "successor_key", "updated_at"],
        )
        named = self.stateworking._rows(
            self.conn,
            "SELECT table_name, column_name FROM "
            "information_schema.columns "
            "WHERE table_schema = 'state' "
            "AND column_name IN ('level', 'owner')",
        )
        self.assertEqual(named, [])

    def test_course_and_item_round_trip(self):
        self.assertEqual(self.stateworking.read_courses(self.conn), [])
        self.assertIsNone(
            self.stateworking.read_course(self.conn, "specimen")
        )
        course = self._course()
        self.assertEqual(course["standing"], "standing")
        first = self._item(
            "specimen", "Alpha", "**First item** · its account\n"
            "  continues here."
        )
        self.assertEqual(first["ordinal"], 0)
        second = self._item("specimen", "Alpha", "**Second item**.")
        self.assertEqual(second["ordinal"], 1)
        self._item("specimen", "Beta", "**Third item** whole.")
        # A restatement at a stated place replaces the one
        # row standing there.
        restated = self._item(
            "specimen", "Alpha", "**First item**, restated.",
            ordinal=0, standing="completed",
        )
        self.assertEqual(restated["standing"], "completed")
        back = self.stateworking.read_course(self.conn, "specimen")
        self.assertEqual(back["items"], 3)
        self.assertEqual(
            [g["name"] for g in back["sections"]], ["Alpha", "Beta"]
        )
        self.assertEqual(
            back["text"],
            "## Alpha\n\n- **First item**, restated.\n"
            "- **Second item**.\n\n"
            "## Beta\n\n- **Third item** whole.",
        )
        courses = self.stateworking.read_courses(self.conn)
        self.assertEqual(
            [(c["key"], c["items"]) for c in courses],
            [("specimen", 3)],
        )

    def test_write_refusals(self):
        with self.assertRaises(self.store.DesignDbError) as caught:
            self._item("no-such-course", "Alpha", "An account.")
        self.assertIn(
            "No working course stands", str(caught.exception)
        )
        self._course()
        with self.assertRaises(self.store.DesignDbError):
            self._item(
                "specimen", "Alpha", "An account.",
                standing="bogus",
            )
        with self.assertRaises(self.store.DesignDbError) as caught:
            self._item(
                "specimen", "Alpha", "An account.",
                standing="carried",
            )
        self.assertIn("names its successor", str(caught.exception))
        with self.assertRaises(self.store.DesignDbError):
            self._item(
                "specimen", "Alpha", "An account.",
                standing="carried", successor_key="not-standing",
            )
        with self.assertRaises(self.store.DesignDbError):
            self._item(
                "specimen", "Alpha", "An account.",
                successor_key="specimen",
            )
        with self.assertRaises(self.store.DesignDbError) as caught:
            with self.conn.transaction():
                self.stateworking.write_course(
                    self.conn, "specimen", "The Specimen Course",
                    "closed",
                )
        self.assertIn("closure act", str(caught.exception))

    def test_population_reconciles_and_is_idempotent(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = _fixture_tree(Path(tmp))
            parsed = self.stateworking.parse_working_list(root)
            self.assertEqual(
                [(s["name"], len(s["items"]))
                 for s in parsed["sections"]],
                [("Alpha", 2), ("Beta", 1)],
            )
            self.assertEqual(
                parsed["excluded"],
                [{"name": "Landed",
                  "file": "course-correction-working-list/landed.md",
                  "items": 0}],
            )
            with self.conn.transaction():
                counts = self.stateworking.populate_working_list(
                    self.conn, root
                )
            self.assertEqual(
                (counts["courses"], counts["items"]), (1, 3)
            )
            back = self.stateworking.read_course(
                self.conn, self.stateworking.PLAN_KEY
            )
            self.assertEqual(back["standing"], "parked")
            self.assertEqual(back["items"], 3)
            # The rows compose back into the files' own
            # form, byte for byte per section.
            by_name = {
                g["name"]: [i["body"] for i in g["items"]]
                for g in back["sections"]
            }
            for name, text in (("Alpha", ALPHA), ("Beta", BETA)):
                self.assertEqual(
                    self.stateworking.compose_section(
                        name, by_name[name]
                    ),
                    text,
                )
            self.assertTrue(
                all(
                    i["standing"] == "open"
                    for g in back["sections"]
                    for i in g["items"]
                )
            )
            with self.conn.transaction():
                again = self.stateworking.populate_working_list(
                    self.conn, root
                )
            self.assertEqual(
                (again["courses"], again["items"]), (0, 0)
            )

    def test_population_refuses_a_differing_population(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = _fixture_tree(Path(tmp))
            with self.conn.transaction():
                self.stateworking.populate_working_list(
                    self.conn, root
                )
            self._item(
                self.stateworking.PLAN_KEY, "Alpha",
                "**First item** · the desk · its account\n"
                "  continues here.",
                ordinal=0, standing="completed",
            )
            with self.assertRaises(
                self.store.DesignDbError
            ) as caught:
                with self.conn.transaction():
                    self.stateworking.populate_working_list(
                        self.conn, root
                    )
            self.assertIn(
                "restates nothing", str(caught.exception)
            )

    def test_closure_refuses_an_undisposed_open_item(self):
        self._course()
        self._item("specimen", "Alpha", "**One**.")
        self._item("specimen", "Alpha", "**Two**.")
        with self.assertRaises(self.store.DesignDbError) as caught:
            with self.conn.transaction():
                self.stateworking.close_course(
                    self.conn, "specimen",
                    dispositions={("Alpha", 0): "completed"},
                )
        self.assertIn(
            "no disposition named", str(caught.exception)
        )
        # Nothing was deleted: the course and both items
        # still stand.
        back = self.stateworking.read_course(self.conn, "specimen")
        self.assertEqual(back["items"], 2)

    def test_closure_carries_before_retiring(self):
        self._course()
        self._course("successor-course", "The Successor Course")
        self._item("specimen", "Alpha", "**Done in life**.",
                   standing="completed")
        self._item("specimen", "Alpha", "**Carried in life**.",
                   standing="carried",
                   successor_key="successor-course")
        self._item("specimen", "Beta", "**Resolved done**.")
        self._item("specimen", "Beta", "**Resolved carried**.")
        self._item("specimen", "Beta", "**Resolved struck**.")
        with self.conn.transaction():
            closed = self.stateworking.close_course(
                self.conn, "specimen",
                dispositions={
                    ("Beta", 0): "completed",
                    ("Beta", 1): "carried",
                    ("Beta", 2): "struck",
                },
                successor_key="successor-course",
            )
        self.assertEqual(
            closed["resolved"],
            {"completed": 1, "struck": 1, "carried": 1},
        )
        self.assertEqual(closed["successor"], "successor-course")
        # The closing course's rows are gone.
        self.assertIsNone(
            self.stateworking.read_course(self.conn, "specimen")
        )
        rows = self.stateworking._rows(
            self.conn,
            "SELECT count(*) FROM state.working_items i "
            "JOIN state.working_courses c "
            "ON c.id = i.course_id "
            "WHERE c.key = 'specimen'",
        )
        self.assertEqual(rows, [(0,)])
        # Both carried items stand written under the
        # successor, as open rows with their bodies whole.
        back = self.stateworking.read_course(
            self.conn, "successor-course"
        )
        bodies = sorted(
            i["body"]
            for g in back["sections"]
            for i in g["items"]
        )
        self.assertEqual(
            bodies,
            ["**Carried in life**.", "**Resolved carried**."],
        )
        self.assertTrue(
            all(
                i["standing"] == "open"
                for g in back["sections"]
                for i in g["items"]
            )
        )

    def test_closure_carried_without_a_successor_refuses(self):
        self._course()
        self._item("specimen", "Alpha", "**Carried**.")
        with self.assertRaises(self.store.DesignDbError) as caught:
            with self.conn.transaction():
                self.stateworking.close_course(
                    self.conn, "specimen",
                    dispositions={("Alpha", 0): "carried"},
                )
        self.assertIn("names no successor", str(caught.exception))
        back = self.stateworking.read_course(self.conn, "specimen")
        self.assertEqual(back["items"], 1)


if __name__ == "__main__":
    unittest.main()
