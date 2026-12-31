"""Specimens for the gates registry's database form (GR #2978):
a gates file crosses into the coordination tables and renders
back byte-for-byte — including the forms that make the file
hard to model: a stub gate whose record stands under Removed,
and a label the file itself reused (an earlier G-9 removed, a
later G-9 standing), which must cross as two rows, never one.
Skips unless GAMERIGHT_TEST_POSTGRES_DSN names a scratch
PostgreSQL (the design database specimens' pattern)."""
from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path

try:
    import psycopg

    HAVE_DRIVER = True
except ImportError:  # pragma: no cover - the driver is the route's own dep
    HAVE_DRIVER = False

from gameright.doc.gatedb import load, render, schema

DSN = os.environ.get("GAMERIGHT_TEST_POSTGRES_DSN")

FIXTURE = """# Approval Gates — the live registry

The registry's standing prose.

State vocabulary: WAITING (gate in force, work undone) · RELEASED (releasing event
on record, with citation) · PARKED (held by her word until she calls the moment).

---

## G-1 · The first gate — REMOVED 2026-12-16 (see Removed gates)

## G-2 · Microverse gift PR to KsanaDock/Microverse
- **Held work:** preparing and sending the tree upstream as a PR.
- **Gates (two, both required):** (a) "we should only send it over if Full winds up showing strong results. Not just minor ones." (Vira, 2026-12-13 11:59 CST) — *Gloss (house): judged on the job-cell numbers when they land.* (b) "Really don't send it over unless I say so." (Vira, 2026-12-13 12:00 CST).
- **State:** WAITING — neither gate has released.

## G-9 · Signal actuators — direct firing
- **Held work:** any actuator firing directly.
- **Gate:** "Keep actuators evidence-gated, one by one." (Vira, 2026-12-17)
- **State:** PARTIALLY RELEASED, 2026-12-18 — the claim leg is RELEASED; the dispatch leg stays WAITING.

## Removed gates

**G-1 — removed 2026-12-16 15:45 CST on the Author's direct order (main chat, verbatim: "Can you just forget about that trailer?").**
- The reveal trailer is forgotten as held work.

**G-9 — removed 2026-12-14 05:32 CST (no gate on the theoviralogy republication).**
- Vira's ruling (main chat, 2026-12-14 05:32 CST, verbatim): "Just push it whenever it's ready."
- The republication is **not gated**.
"""


@unittest.skipUnless(DSN and HAVE_DRIVER, "no scratch PostgreSQL named")
class GateDbTests(unittest.TestCase):
    def setUp(self) -> None:
        self.conn = psycopg.connect(DSN, autocommit=True)
        self.conn.execute(f"DROP SCHEMA IF EXISTS {schema.SCHEMA} CASCADE")
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "gates.md").write_text(FIXTURE, encoding="utf-8")

    def tearDown(self) -> None:
        self.conn.execute(f"DROP SCHEMA IF EXISTS {schema.SCHEMA} CASCADE")
        self.conn.close()
        self.tmp.cleanup()

    def test_cross_and_render_byte_equal(self) -> None:
        with self.conn.transaction():
            counts = load.cross_file(self.conn, self.root)
        self.assertEqual(counts["gates"], 4)
        self.assertEqual(render.render_text(self.conn), FIXTURE)
        self.assertEqual(render.check_render(self.conn, self.root), [])

    def test_the_reused_label_crosses_as_two_rows(self) -> None:
        with self.conn.transaction():
            load.cross_file(self.conn, self.root)
        with self.conn.cursor() as cur:
            cur.execute(
                f"SELECT state, tombstone FROM {schema.SCHEMA}.gates "
                "WHERE label = 'G-9' ORDER BY tombstone"
            )
            rows = cur.fetchall()
        self.assertEqual(
            rows, [("PARTIALLY RELEASED", False), (None, True)]
        )

    def test_legs_and_events_stand_queryable(self) -> None:
        with self.conn.transaction():
            counts = load.cross_file(self.conn, self.root)
        self.assertEqual(counts["legs"], 7)
        self.assertGreaterEqual(counts["events"], 7)
        with self.conn.cursor() as cur:
            cur.execute(
                f"SELECT gl.leg, gl.state FROM {schema.SCHEMA}.gate_legs gl "
                f"JOIN {schema.SCHEMA}.gates g ON g.id = gl.gate_id "
                "WHERE g.label = 'G-9' AND NOT g.tombstone ORDER BY gl.position"
            )
            legs = cur.fetchall()
        self.assertEqual(legs[0], ("claim", "RELEASED"))
        self.assertEqual(legs[1], ("dispatch", "WAITING"))


if __name__ == "__main__":
    unittest.main()
