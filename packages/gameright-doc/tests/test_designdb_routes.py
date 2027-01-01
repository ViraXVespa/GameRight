"""The routes family (GR #3063), against a scratch PostgreSQL
the caller stands: the DSN stands in GAMERIGHT_TEST_POSTGRES_DSN,
and the whole module skips where it does not — the PG families'
standing form. Each case drops and re-applies the design schema,
stands the protocol population (the role units' foreign key and
the routing correspondence both read it), and stands a routes
corpus in the fact stratum's own form — the routes piece's
sections and the door pieces' sections as section rows — so the
population derives from documents exactly as it will live.

The pinned behaviour: the population derives the family's typed
rows from the current fact documents and reads them back whole —
the doors with their systems and jobs in order, a door/job
lookup answering from rows alone; the boot declarations with
their letterhead left standing in the section (no row states
it); the budgets and their sets; the roles with the trunk's
files riding with no unit rows; the routings' steps as the
authored names; the triage weights' home standing at zero rows
and admitting a declared weight as data; the population
idempotent by reading and restating where a document restates;
and the two families' statements of a routing read together — a
disagreement, or a step name naming no unit, refused in plain
words with nothing written.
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

ROUTES_RECORDS = {
    "boot": {
        "owner": "Vira",
        "agents": "AGENTS.md",
        "paths": {
            "default": "CONVENTIONS.md",
            "local": "protocol/surface-local.md",
        },
    },
    "boot_max": {
        "default": ["AGENTS.md", "CONVENTIONS.md"],
        "local": ["AGENTS.md", "protocol/worker.md"],
    },
    "boot_budgets": {
        "files": {"AGENTS.md": 4096, "protocol/worker.md": 9216},
        "sets": {
            "boot-core": {
                "bytes": 33792,
                "files": ["AGENTS.md", "CONVENTIONS.md"],
            }
        },
    },
    "requires": {
        "default": ["protocol/worker.md"],
        "web": ["protocol/worker.md", "protocol/web-phases.md"],
    },
    "file_components": {
        "core": {"paths": ["packages/gameright-core/*"]},
        "doc": {"paths": ["packages/gameright-doc/*"]},
    },
    "indexes": {
        "topics": "design/README.md",
        "overview": "design/overview.md",
    },
    "gates": {
        "maintenance": {
            "file": "protocol/surface-cloud.md",
            "when": "a maintenance job runs over this tree",
        }
    },
    "worktree_roles": {
        "trunk": ["protocol/worker.md", "protocol/slice-cycle.md"],
        "gather": {"units": ["G"], "files": ["protocol/slice.md"]},
        "uip": {"units": ["U", "I", "P"], "files": ["protocol/slice.md"]},
        "build": {
            "units": ["G", "U", "I", "P", "D"],
            "files": ["protocol/slice.md"],
        },
        "document": {"units": ["D"], "files": ["protocol/slice.md"]},
    },
    "worktree_routings": {
        "gather-uip-document": {
            "gather": ["gather"],
            "uip": ["understand", "implement", "prove"],
            "document": ["document"],
        },
        "whole-course": {
            "build": ["gather", "understand", "implement", "prove",
                      "document"]
        },
    },
}

SIGNAL_JOBS = {
    "domain-serve": "design/signal-domain-serve.md",
    "relay": "design/signal-relay.md",
}


@unittest.skipUnless(DSN and HAVE_DRIVER, "no scratch PostgreSQL named")
class DesignDbRoutesTests(unittest.TestCase):
    def setUp(self):
        from gameright.doc.designdb import (
            protocolunits,
            routes,
            schema,
            sections,
            store,
        )

        self.protocolunits = protocolunits
        self.routes = routes
        self.schema = schema
        self.sections = sections
        self.store = store
        self.conn = store.connect(DSN)
        self.conn.autocommit = True
        with self.conn.cursor() as cur:
            cur.execute(f"DROP SCHEMA IF EXISTS {schema.SCHEMA} CASCADE")
        schema.apply(self.conn)
        with self.conn.transaction():
            self.protocolunits.populate(self.conn)

    def tearDown(self):
        self.conn.close()

    def _stand_piece(self, path, records, stratum="fact"):
        with self.conn.cursor() as cur:
            cur.execute(
                "INSERT INTO design.pieces (path, title, stratum) "
                "VALUES (%s, '', %s) RETURNING id",
                (path, stratum),
            )
            piece_id = cur.fetchone()[0]
            for ordinal, (slug, value) in enumerate(records.items()):
                body, document = self.sections.value_to_row(value)
                cur.execute(
                    "INSERT INTO design.sections (piece_id, slug, "
                    "ordinal, body, document) VALUES (%s, %s, %s, "
                    "%s, %s::json)",
                    (piece_id, slug, ordinal, body, document),
                )
        return piece_id

    def _stand_corpus(self, omit=()):
        records = {
            slug: value
            for slug, value in ROUTES_RECORDS.items()
            if slug not in omit
        }
        self._stand_piece("design/routes.yaml", records)
        self._stand_piece(
            "design/routes.d/signal.yaml",
            {
                "file": "design/signal.md",
                "read_when": "the signaling module",
                "systems": ["gameright-signal", "journal"],
                "jobs": dict(SIGNAL_JOBS),
            },
        )
        self._stand_piece(
            "design/routes.d/doc.yaml",
            {
                "file": "design/doc-system.md",
                "read_when": "the doc system",
                "systems": ["gameright-doc"],
                "jobs": {"design-note": "design/design-database.md"},
            },
        )
        # The standing door with no jobs section: its job set
        # states empty, as the live corpus's one such door does.
        self._stand_piece(
            "design/routes.d/sweep.yaml",
            {
                "file": "design/sweep.md",
                "read_when": "the weekly act",
                "systems": ["gameright-prove"],
            },
        )

    def _populate(self):
        with self.conn.transaction():
            return self.routes.populate(self.conn)

    def test_the_family_reads_back_from_rows(self):
        self._stand_corpus()
        counts = self._populate()
        self.assertEqual(counts["doors"], 3)
        family = self.routes.read_routes(self.conn)
        doors = {d["door"]: d for d in family["doors"]}
        self.assertEqual(set(doors), {"signal", "doc", "sweep"})
        signal = doors["signal"]
        self.assertEqual(signal["piece"], "design/routes.d/signal.yaml")
        self.assertEqual(signal["file"], "design/signal.md")
        self.assertEqual(signal["read_when"], "the signaling module")
        self.assertEqual(signal["level"], "harness")
        self.assertEqual(signal["owner"], "GameRight")
        self.assertEqual(
            signal["systems"], ["gameright-signal", "journal"]
        )
        self.assertEqual(
            [(j["job"], j["path"]) for j in signal["jobs"]],
            list(SIGNAL_JOBS.items()),
        )
        self.assertEqual(doors["sweep"]["jobs"], [])
        # The acceptance read: a door/job lookup answering from
        # rows alone.
        answer = self.routes.lookup_door_job(
            self.conn, "signal", "domain-serve"
        )
        self.assertEqual(answer["path"], "design/signal-domain-serve.md")
        self.assertEqual(answer["file"], "design/signal.md")
        self.assertIsNone(
            self.routes.lookup_door_job(self.conn, "signal", "no-such")
        )
        self.assertIsNone(self.routes.lookup_door_job(self.conn, "nope"))
        # The boot letterhead stands in the section, never as
        # rows: the paths table states only the paths mapping's
        # surfaces.
        self.assertEqual(
            {p["surface"] for p in family["boot_paths"]},
            {"default", "local"},
        )
        self.assertEqual(
            {p["path"] for p in family["boot_paths"]},
            {"CONVENTIONS.md", "protocol/surface-local.md"},
        )
        self.assertEqual(
            {(b["file"], b["bytes"]) for b in family["boot_budgets"]},
            {("AGENTS.md", 4096), ("protocol/worker.md", 9216)},
        )
        self.assertEqual(len(family["boot_budget_sets"]), 1)
        boot_core = family["boot_budget_sets"][0]
        self.assertEqual(boot_core["name"], "boot-core")
        self.assertEqual(boot_core["bytes"], 33792)
        self.assertEqual(
            boot_core["files"], ["AGENTS.md", "CONVENTIONS.md"]
        )
        roles = {r["role"]: r for r in family["roles"]}
        # The trunk's files ride with no unit rows, as the
        # section states them.
        self.assertEqual(roles["trunk"]["units"], [])
        self.assertEqual(
            roles["trunk"]["files"],
            ["protocol/worker.md", "protocol/slice-cycle.md"],
        )
        self.assertEqual(roles["uip"]["units"], ["U", "I", "P"])
        routings = {r["name"]: r for r in family["routings"]}
        self.assertEqual(
            [(s["role"], s["step"])
             for s in routings["gather-uip-document"]["steps"]],
            [
                ("gather", "gather"),
                ("uip", "understand"),
                ("uip", "implement"),
                ("uip", "prove"),
                ("document", "document"),
            ],
        )
        # The weights' home stands at zero rows.
        self.assertEqual(family["triage_weights"], [])

    def test_populate_is_idempotent_by_reading(self):
        self._stand_corpus()
        self._populate()
        counts = self._populate()
        self.assertEqual(
            counts,
            {
                "doors": 0, "door_children": 0, "boot": 0, "roles": 0,
                "role_children": 0, "routings": 0, "routing_steps": 0,
                "components": 0, "gates": 0, "indexes": 0,
            },
        )

    def test_a_restated_document_restates_the_rows(self):
        self._stand_corpus()
        self._populate()
        with self.conn.cursor() as cur:
            cur.execute(
                "SELECT id FROM design.pieces "
                "WHERE path = 'design/routes.d/signal.yaml'"
            )
            piece_id = cur.fetchone()[0]
            cur.execute(
                "SELECT COALESCE(MAX(ordinal), -1) + 1 FROM "
                "design.sections WHERE piece_id = %s",
                (piece_id,),
            )
            ordinal = cur.fetchone()[0]
        body, document = self.sections.value_to_row(
            {"relay": "design/signal-relay.md"}
        )
        with self.conn.cursor() as cur:
            cur.execute(
                "INSERT INTO design.sections (piece_id, slug, "
                "ordinal, body, document) VALUES (%s, 'jobs', %s, "
                "%s, %s::json)",
                (piece_id, ordinal, body, document),
            )
        counts = self._populate()
        self.assertGreaterEqual(counts["door_children"], 1)
        answer = self.routes.lookup_door_job(self.conn, "signal", "relay")
        self.assertEqual(answer["path"], "design/signal-relay.md")
        self.assertIsNone(
            self.routes.lookup_door_job(self.conn, "signal", "domain-serve")
        )
        counts = self._populate()
        self.assertTrue(all(v == 0 for v in counts.values()))

    def test_a_disagreement_between_the_families_is_refused(self):
        self._stand_corpus()
        self._populate()
        with self.conn.cursor() as cur:
            cur.execute(
                "UPDATE design.protocol_routing_steps SET unit = 'D' "
                "WHERE routing = 'whole-course' AND ordinal = 0"
            )
        with self.assertRaises(self.store.DesignDbError) as caught:
            self._populate()
        self.assertIn("two ways", str(caught.exception))
        # Nothing was written: the doors stand as populated.
        family = self.routes.read_routes(self.conn)
        self.assertEqual(len(family["doors"]), 3)

    def test_a_step_name_naming_no_unit_is_refused(self):
        records = dict(ROUTES_RECORDS)
        records["worktree_routings"] = {
            "whole-course": {"build": ["gather", "frobnicate"]}
        }
        self._stand_piece("design/routes.yaml", records)
        self._stand_piece(
            "design/routes.d/signal.yaml",
            {"file": "design/signal.md", "jobs": dict(SIGNAL_JOBS)},
        )
        with self.assertRaises(self.store.DesignDbError) as caught:
            self._populate()
        self.assertIn("frobnicate", str(caught.exception))

    def test_a_door_piece_standing_as_prose_is_refused(self):
        self._stand_piece("design/routes.yaml", dict(ROUTES_RECORDS))
        self._stand_piece(
            "design/routes.d/signal.yaml",
            {"file": "design/signal.md"},
            stratum="prose",
        )
        with self.assertRaises(self.store.DesignDbError):
            self._populate()

    def test_a_missing_enumerated_section_is_refused(self):
        self._stand_corpus(omit=("gates",))
        with self.assertRaises(self.store.DesignDbError) as caught:
            self._populate()
        self.assertIn("gates", str(caught.exception))

    def test_the_level_is_checked_and_a_weight_stands_as_data(self):
        self._stand_corpus()
        self._populate()
        piece_id = self._stand_piece(
            "design/routes.d/bogus.yaml", {"file": "design/bogus.md"}
        )
        with self.assertRaises(Exception):
            with self.conn.cursor() as cur:
                cur.execute(
                    "INSERT INTO design.routes_doors (door, piece_id, "
                    "level) VALUES ('bogus', %s, 'unvocabularied')",
                    (piece_id,),
                )
        # The weights' home admits a declared weight as data —
        # the first declaration is a population into the standing
        # table, not a migration.
        with self.conn.cursor() as cur:
            cur.execute(
                "INSERT INTO design.routes_triage_weights "
                "(repo, weight) VALUES ('GameRight', 1.5)"
            )
        family = self.routes.read_routes(self.conn)
        self.assertEqual(len(family["triage_weights"]), 1)
        self.assertEqual(family["triage_weights"][0]["repo"], "GameRight")
        self.assertEqual(family["triage_weights"][0]["level"], "harness")
        # And this population does not restate the home away.
        self._populate()
        family = self.routes.read_routes(self.conn)
        self.assertEqual(len(family["triage_weights"]), 1)


if __name__ == "__main__":
    unittest.main()
