"""The friction scrape's consume act (issue #639):
validation, idempotence, and the dedupe against
the cadence run — an entry either path consumes
is invisible to the other, and a second recording
is a named no-op. Fixtures mirror
test_statusfriction.py's."""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from gameright.core import statusfriction as friction
from gameright.core import statusfrictionact as act
from gameright.core import statusfrictionread as read

from test_statusfriction import A, B, C, POOL, STATE, make_files

TRIGGER_RUN = "2026-12-15 scrape (append trigger)"
CADENCE_RUN = "2026-12-15 scrape (04:45 CST run)"


class ConsumeTests(unittest.TestCase):
    def test_consume_records_in_the_files_own_form(self):
        tmp, pool, state = make_files()
        self.addCleanup(tmp.cleanup)
        found, report = act.run_consume(
            pool, state, [f"{B} — holds up; filed as #001."],
            TRIGGER_RUN,
        )
        self.assertEqual(found.status, "PASS")
        self.assertEqual(report["recorded"], [B])
        text = state.read_text(encoding="utf-8")
        self.assertIn(f"## {TRIGGER_RUN}", text)
        self.assertIn(f"- {B} — holds up; filed as #001.", text)
        self.assertEqual(friction.parse_consumed(text, [A, B, C]), {A, B})

    def test_consume_creates_an_absent_state_file(self):
        tmp, pool, state = make_files(state=None)
        self.addCleanup(tmp.cleanup)
        found, _report = act.run_consume(
            pool, state, [A], TRIGGER_RUN
        )
        self.assertEqual(found.status, "PASS")
        text = state.read_text(encoding="utf-8")
        self.assertTrue(
            text.startswith("# Friction scrape — consumed set")
        )
        self.assertEqual(friction.parse_consumed(text, [A, B, C]), {A})

    def test_bare_heading_records_without_a_separator(self):
        tmp, pool, state = make_files()
        self.addCleanup(tmp.cleanup)
        found, _report = act.run_consume(pool, state, [C], TRIGGER_RUN)
        self.assertEqual(found.status, "PASS")
        text = state.read_text(encoding="utf-8")
        self.assertIn(f"\n- {C}\n", text)

    def test_unknown_heading_refuses_and_writes_nothing(self):
        tmp, pool, state = make_files()
        self.addCleanup(tmp.cleanup)
        before = state.read_bytes()
        found, report = act.run_consume(
            pool, state, ["2026-12-15 · Desk Z · `nope`"], TRIGGER_RUN
        )
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(report["refused"], ["2026-12-15 · Desk Z · `nope`"])
        self.assertEqual(state.read_bytes(), before)

    def test_missing_run_label_refuses(self):
        tmp, pool, state = make_files()
        self.addCleanup(tmp.cleanup)
        before = state.read_bytes()
        found, _report = act.run_consume(pool, state, [B], "")
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(state.read_bytes(), before)

    def test_in_call_duplicate_is_already_on_the_second(self):
        tmp, pool, state = make_files()
        self.addCleanup(tmp.cleanup)
        found, report = act.run_consume(
            pool, state, [B, f"{B} — again."], TRIGGER_RUN
        )
        self.assertEqual(found.status, "PASS")
        self.assertEqual(report["recorded"], [B])
        self.assertEqual(report["already"], [B])
        text = state.read_text(encoding="utf-8")
        self.assertEqual(text.splitlines().count(f"- {B}"), 1)


class DedupeAgainstTheCadenceTests(unittest.TestCase):
    """The acceptance, both orders: both paths fire
    over the same pool; the entry is converted
    exactly once."""

    def test_trigger_consumes_first_cadence_sees_nothing(self):
        tmp, pool, state = make_files()
        self.addCleanup(tmp.cleanup)
        fired = Path(tmp.name) / "fired.json"
        # The trigger fires on the appended set...
        _found, section = read.run_pending(
            pool, state, fired, record_fired=True
        )
        self.assertEqual(
            [e["heading"] for e in section["fire"]], [B, C]
        )
        # ...its scrape consumes B...
        found, _report = act.run_consume(
            pool, state, [f"{B} — holds up; filed as #001."],
            TRIGGER_RUN,
        )
        self.assertEqual(found.status, "PASS")
        # ...and the cadence run's pending read offers
        # C only; its own recording of B is a no-op.
        _found, section = read.run_pending(pool, state, None)
        self.assertEqual(
            [e["heading"] for e in section["pending"]], [C]
        )
        before = state.read_bytes()
        found, report = act.run_consume(
            pool, state, [f"{B} — holds up; filed as #001."],
            CADENCE_RUN,
        )
        self.assertEqual(found.status, "PASS")
        self.assertEqual(report["already"], [B])
        self.assertEqual(state.read_bytes(), before)

    def test_cadence_consumes_first_trigger_never_fires_it(self):
        tmp, pool, state = make_files()
        self.addCleanup(tmp.cleanup)
        fired = Path(tmp.name) / "fired.json"
        found, _report = act.run_consume(
            pool, state, [f"{C} — verified-clear."], CADENCE_RUN
        )
        self.assertEqual(found.status, "PASS")
        _found, section = read.run_pending(
            pool, state, fired, record_fired=True
        )
        self.assertEqual(
            [e["heading"] for e in section["pending"]], [B]
        )
        self.assertEqual([e["heading"] for e in section["fire"]], [B])


if __name__ == "__main__":
    unittest.main()
