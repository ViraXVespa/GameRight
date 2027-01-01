"""The State schema's first form (GR #3068), against a
scratch PostgreSQL the caller stands: the DSN stands in
GAMERIGHT_TEST_POSTGRES_DSN, and the whole module skips
where it does not — the PG families' standing form. Each
case drops and re-applies both schemas fresh.

The pinned behaviour: the firing population derives its
rows from a fixture record and a fixture enumeration,
executing the record's own definitions — the named sets
with their evidence carried, class (c) derived by
elimination, the outside set standing under its own
standing with no class — reconciling every derived figure
against the record's stated figures and refusing in plain
words, nothing written, where a figure disagrees or the
enumeration cannot reproduce the record's totals; the
population restating nothing on a second run. The benchmark
population crosses fixture files reconciled per file by
line count, and the row face round-trips every standing
kind whole — spine, detail, and children — refusing a kind
outside the standing set and a field the shape does not
carry.
"""
from __future__ import annotations

import json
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

from gameright.doc.designdb import statepopulate, stateschema, store

RECORD = """# Fixture firing record

**Anchor:** main at `aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa`, fixture.

**Window:** the CI runs in the window: 12 runs,
2026-12-10T00:00Z to 2026-12-12T00:00Z, of which 3 concluded failure.
2 of the 3 failed runs were mass-failure runs.

**Limits.** 4 distinct test ids fired in the window but do not stand at the anchor (9 firings).

## The classification rules, stated before application

- **Population.** The suites' loader enumeration at the anchor.
- **Firing.** A FAIL or ERROR block in a CI tests-job log in the window.
- **Mass-failure run.** A run with ≥10 distinct failing tests.
- **Class (a) — true catch.** A non-mass firing followed within 21 days by a product-code fix.
- **Class (b) — environmental only.** Every firing mass, environmental-text, or test-defect only.
- **Class (c) — never fired.** No firing in the window.
- **Unreached is not (c).** The board's runner never starts the test.

## Reconciliation

The loader at the anchor enumerates **7** test occurrences across the tree's suites (6 distinct (suite, id) keys), and the board-reached sum: the per-suite board-reached columns are stated per suite, summing to **5**.

## Record

| Suite | Standing | (a) | (b) | (c) | Unreached |
|---|---|---|---|---|---|---|
| gameright-core | 4 | 2 | 1 | 0 | 1 |
| gameright-doc | 2 | 0 | 0 | 2 | 0 |
| **All** | **6** | **2** | **1** | **2** | **1** |

## Specimens

One per class, traced.

## Hand adjudications

One test fired on a gap the window's rules could not see; the cure landed after the anchor. It is classed **(a)** on that ground, verified from the cure's file list:

- `gameright-core::test_a.Case.test_hand` — listed in the appendix in its hand-adjudicated form.

## Per-family table

| Suite | Test file | Standing | (a) | (b) | (c) | Unreached |
|---|---|---|---|---|---|---|
| gameright-core | test_a | 3 | 2 | 1 | 0 | 0 |
| gameright-core | test_b | 1 | 0 | 0 | 0 | 1 |
| gameright-doc | test_c | 2 | 0 | 0 | 2 | 0 |

## Appendix — the named evidence

### Class (a) — fired, true catch (2)

- `gameright-core::test_a.Case.test_fixed` — run 111 (2026-12-11), exception `ValueError: boom`; fix `0123456789ab` touching `pkg/mod.py`, `pkg/other.py`.
- `gameright-core::test_a.Case.test_hand` — hand-adjudicated (above): firings from run 112; cure PR #99, merged after the anchor.

### Class (b) — fired, environmental only (1)

- `gameright-core::test_a.Case.test_env` — 3 firing(s), reasons: mass, env-text; first run 113 (2026-12-10).

### Unreached (1)

- `gameright-core::test_b.Case.test_unreached`
"""

ENUMERATION = {
    "gameright-core": [
        "test_a.Case.test_fixed",
        "test_a.Case.test_hand",
        "test_a.Case.test_env",
        "test_b.Case.test_unreached",
        "test_a.Case.test_fixed",
        "test_a.Case.test_fixed",
    ],
    "gameright-doc": [
        "test_c.Case.test_quiet",
        "test_c.Case.test_quiet_two",
    ],
}

# The record above states 7 occurrences / 6 distinct; the
# fixture enumeration carries 8 occurrences (one id three
# times) — see the refusal case. ENUMERATION_OK trims the
# duplicates to the stated figure.
ENUMERATION_OK = {
    "gameright-core": [
        "test_a.Case.test_fixed",
        "test_a.Case.test_hand",
        "test_a.Case.test_env",
        "test_b.Case.test_unreached",
        "test_a.Case.test_fixed",
    ],
    "gameright-doc": [
        "test_c.Case.test_quiet",
        "test_c.Case.test_quiet_two",
    ],
}

FIRINGS = [
    {"suite": "gameright-core", "test": "test_a.Case.test_fixed"},
    {"suite": "gameright-old", "test": "test_gone.Case.test_x"},
    {"suite": "gameright-old", "test": "test_gone.Case.test_x"},
    {"suite": "gameright-old", "test": "test_gone.Case.test_y"},
    {"suite": "gameright-old", "test": "test_gone.Case.test_y"},
    {"suite": "gameright-old", "test": "test_gone.Case.test_y"},
    {"suite": "gameright-old", "test": "test_gone.Case.test_z"},
    {"suite": "gameright-old", "test": "test_gone.Case.test_z"},
    {"suite": "gameright-old", "test": "test_gone.Case.test_z"},
    {"suite": "gameright-old", "test": "test_gone.Case.test_w"},
]

ROWS = {
    "results.jsonl": [
        {"kind": "setup", "subject": "s", "tier": "simple",
         "agent_id": "a1", "model": "m", "input_tokens": 10,
         "output_tokens": 5, "total_tokens": 15, "tool_calls": 3,
         "turns": None, "duration_seconds": 30,
         "gameright_version": "0.4.0", "prompt_sha256": "ab",
         "date": "2026-12-01", "instrument": "i", "notes": ""},
        {"kind": "run", "subject": "s", "arm": "with",
         "run": 1, "prompt": "a", "agent_id": "a1", "model": "m",
         "input_tokens": 10, "output_tokens": 5,
         "total_tokens": 15, "tool_calls": 3, "turns": None,
         "duration_seconds": 12, "success": True,
         "gameright_version": "0.4.0", "env_godot": "4.8",
         "prompt_sha256": "cd", "env_cli": "present",
         "env_mcp": "verified",
         "env_mcp_mechanism": "catalog-dispatch",
         "env_mcp_evidence": {
             "server_command": "gameright doc mcp",
             "server_name": "gameright",
             "server_version": "0.1.1",
             "protocol_version": "2024-11-05",
             "catalog_count": 96, "surface_shape": "flat",
             "call_tool": "gameright_doc_changelog",
             "call_arguments": {"action": "check"},
             "call_result": "RESULT PASS",
             "call_result_sha256": "ef",
             "call_result_bytes": 11,
             "mechanism": "catalog-dispatch"},
         "drift": "none", "date": "2026-12-01",
         "instrument": "i", "notes": "n"},
    ],
    "flow.jsonl": [
        {"kind": "flow-run", "subject": "s", "task": "t",
         "arm": "A", "arm_hash": "h", "g_scenario": None,
         "pipeline": {
             "gather": {"enabled": True, "impl": "x",
                        "language": None, "version": None},
             "prove": {"enabled": False, "impl": None,
                       "language": None, "version": None}},
         "quality": {"checks": "c", "verdict": "pass"},
         "usability": "usable", "unusable_reason": None,
         "completion": "complete", "agent_id": "a1",
         "gameright_version": "0.4.0", "input_tokens": None,
         "output_tokens": None, "total_tokens": None,
         "tool_calls": 2, "reads_beyond_packet": 0, "steps": 4,
         "duration_seconds": None, "model": None,
         "date": "2026-12-02",
         "instrument": None, "provenance": "p", "notes": ""},
    ],
    "packs.jsonl": [
        {"kind": "pack-run", "pack": "p", "pack_version": 1,
         "fixture": "f", "subject": "s", "member": None,
         "configuration": "cfg",
         "arm": "with-skill", "route": None, "downstream": "d",
         "completion": "complete", "agent_id": "a1",
         "model": "m", "gameright_version": "0.4.0",
         "input_tokens": 1, "output_tokens": 2,
         "total_tokens": 3, "reads": 1, "steering": 0,
         "stops": 0, "steps": 2, "tool_calls": 1,
         "graded_scored": 2,
         "graded_of": 2, "date": "2026-12-03",
         "instrument": "i", "provenance": "p",
         "modifications": {"member1": ["did x"]},
         "interactions": [{"class": "steer", "note": "n",
                           "planted": False}],
         "notes": ""},
        {"kind": "pack-drain", "pack_version": 1,
         "probe": "pr", "subject": "s", "subject_kind": "pack",
         "configuration": "cfg",
         "arm": "with-skill", "route": None,
         "agent_id": "a1",
         "model": "m", "gameright_version": "0.4.0",
         "graded_scored": 0, "graded_of": 0,
         "input_tokens": 1, "output_tokens": 1,
         "total_tokens": 2, "steps": 1,
         "date": "2026-12-03",
         "instrument": None, "provenance": "p",
         "modifications": {}, "bleed": [], "notes": ""},
    ],
    "prove.jsonl": [
        {"kind": "prove-setup-run", "scenario": "shared",
         "task": "t", "subject": "s", "arm": "with-skills",
         "rep": 1, "completion": "complete", "agent_id": "a1",
         "model": "m", "gameright_version": "0.4.0",
         "godot_version": None, "input_tokens": None,
         "output_tokens": None, "total_tokens": None,
         "tool_calls": 1, "steps": None, "duration_seconds": 7,
         "model": None, "usability": "usable",
         "unusable_reason": "",
         "correctness": {"clean_checks": "ok",
                         "clean_verdict": "pass",
                         "mutations_caught": 2,
                         "mutations_missed": ["m1"],
                         "mutations_planted": 3},
         "coverage": {"cases": 4, "live": 2, "skipped": 1,
                      "disabled": 1, "uncovered_areas": 0,
                      "unrouted_cases": 0, "unproved_cases": 0,
                      "unreached_shot_states": 0},
         "date": "2026-12-04", "instrument": None,
         "provenance": "p", "notes": ""},
    ],
    "skills.jsonl": [
        {"kind": "skill-run", "operation": "op", "skill": None,
         "skill_version": None, "subject": "s",
         "arm": "without-skill", "route": "local",
         "completion": "complete", "agent_id": "a1",
         "model": "m", "gameright_version": "0.4.0",
         "skill_tokens": 0, "input_tokens": 1,
         "output_tokens": 1, "total_tokens": 2, "reads": 1,
         "steps": 1, "tool_calls": 1, "duration_seconds": 3,
         "date": "2026-12-05", "instrument": "i",
         "provenance": "p", "notes": ""},
    ],
    "skills-coverage.jsonl": [
        {"kind": "skill-coverage", "operation": "op",
         "skill": "sk", "state": "none", "date": "2026-12-05",
         "provenance": "p"},
    ],
}


@unittest.skipUnless(HAVE_DRIVER and DSN,
                     "needs GAMERIGHT_TEST_POSTGRES_DSN")
class StateSchemaTests(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(DSN)
        with self.conn.transaction():
            with self.conn.cursor() as cur:
                cur.execute("DROP SCHEMA IF EXISTS state CASCADE")
            stateschema.apply(self.conn)

    def tearDown(self):
        self.conn.close()

    def _parsed(self):
        return statepopulate.parse_firing_record(RECORD)

    def _firings_file(self, tmp: Path) -> Path:
        path = tmp / "firings.jsonl"
        path.write_text(
            "".join(json.dumps(f) + "\n" for f in FIRINGS),
            encoding="utf-8",
        )
        return path

    def test_firing_population_reconciles_and_reads_back(self):
        parsed = self._parsed()
        derived = statepopulate.derive_firing(parsed, ENUMERATION_OK)
        with tempfile.TemporaryDirectory() as tmp:
            outside = statepopulate.derive_outside(
                self._firings_file(Path(tmp)), parsed,
                derived["distinct"],
            )
        self.assertEqual(len(outside), 4)
        self.assertEqual(sum(r["firings"] for r in outside), 9)
        with self.conn.transaction():
            counts = statepopulate.populate_firing(
                self.conn, parsed, derived, outside, "fixture"
            )
        self.assertEqual(counts["classifications"], 6)
        back = statepopulate.read_firing_record(self.conn)
        self.assertEqual(back["distinct"], 6)
        self.assertEqual(
            back["classes"],
            {"a": 2, "b": 1, "c": 2, "unreached": 1},
        )
        self.assertEqual(back["outside"], {"ids": 4, "firings": 9})
        rows = statepopulate._rows(
            self.conn,
            "SELECT class, firings, hand_adjudicated FROM "
            "state.firing_classifications "
            "WHERE test_id = 'test_a.Case.test_env'",
        )
        self.assertEqual(rows, [("b", 3, False)])
        rows = statepopulate._rows(
            self.conn,
            "SELECT reason FROM "
            "state.firing_classification_reasons "
            "ORDER BY ordinal",
        )
        self.assertEqual([r[0] for r in rows], ["mass", "env-text"])
        rows = statepopulate._rows(
            self.conn,
            "SELECT path FROM state.firing_fix_files "
            "ORDER BY ordinal",
        )
        self.assertEqual(
            [r[0] for r in rows], ["pkg/mod.py", "pkg/other.py"]
        )
        # The outside set carries no class anywhere.
        cols = statepopulate._rows(
            self.conn,
            "SELECT column_name FROM information_schema.columns "
            "WHERE table_schema = 'state' "
            "AND table_name = 'firing_outside'",
        )
        self.assertNotIn(("class",), cols)
        # A second run restates nothing.
        with self.conn.transaction():
            again = statepopulate.populate_firing(
                self.conn, parsed, derived, outside, "fixture"
            )
        self.assertEqual(again["records"], 0)

    def test_firing_population_refuses_a_mismatched_enumeration(self):
        parsed = self._parsed()
        with self.assertRaises(store.DesignDbError):
            statepopulate.derive_firing(parsed, ENUMERATION)

    def test_firing_population_refuses_a_family_disagreement(self):
        parsed = self._parsed()
        bad = dict(ENUMERATION_OK)
        bad["gameright-doc"] = [
            "test_c.Case.test_quiet", "test_d.Case.test_moved",
        ]
        with self.assertRaises(store.DesignDbError):
            statepopulate.derive_firing(parsed, bad)

    def test_benchmark_population_and_round_trip(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            results = root / "state" / "benchmarks" / "results"
            results.mkdir(parents=True)
            for name, rows in ROWS.items():
                (results / name).write_text(
                    "".join(
                        json.dumps(r, sort_keys=True) + "\n"
                        for r in rows
                    ),
                    encoding="utf-8",
                )
            with self.conn.transaction():
                counts = statepopulate.populate_benchmarks(
                    self.conn, root
                )
            total = sum(c["lines"] for c in counts.values())
            self.assertEqual(total, 8)
            self.assertEqual(
                sum(c["written"] for c in counts.values()), 8
            )
            for name, rows in ROWS.items():
                back = statepopulate.read_result_rows(
                    self.conn, name
                )
                self.assertEqual(back, rows, name)
            # Idempotent: a second run writes nothing.
            with self.conn.transaction():
                again = statepopulate.populate_benchmarks(
                    self.conn, root
                )
            self.assertEqual(
                sum(c["written"] for c in again.values()), 0
            )

    def test_row_face_refusals(self):
        with self.conn.transaction():
            with self.assertRaises(store.DesignDbError):
                statepopulate.append_result_row(
                    self.conn,
                    {"kind": "mystery", "notes": ""},
                    "results.jsonl",
                )
            with self.assertRaises(store.DesignDbError):
                statepopulate.append_result_row(
                    self.conn,
                    {"kind": "setup", "notes": "",
                     "unheard_of": 1},
                    "results.jsonl",
                )

    def test_no_level_or_owner_columns(self):
        cols = statepopulate._rows(
            self.conn,
            "SELECT table_name, column_name FROM "
            "information_schema.columns "
            "WHERE table_schema = 'state' "
            "AND column_name IN ('level', 'owner')",
        )
        self.assertEqual(cols, [])


if __name__ == "__main__":
    unittest.main()
