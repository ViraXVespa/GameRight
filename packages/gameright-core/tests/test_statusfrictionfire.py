"""The friction read's fire-line contract (issue
#775): a ``Friction fire:`` line names exactly one
fired entry's heading, and nothing else may carry
that prefix.

The append hook greps the entry prefix for its
wake payload. The fired-set record line the
``--record-fired`` write leaves once wore that
prefix, and the hook woke the desk on the
sentence — "the fired set … now carries 0
heading(s)" — fifty times in an afternoon, while
the check inside the same invocation read
fire=0. The record now rides its own
``Friction fired set:`` line at every fire count,
and these tests pin the shape at zero, at a
positive count, and on a failed read."""
from __future__ import annotations

import json
import unittest
from pathlib import Path

from gameright.core import statusfrictionread as read

from test_statusfriction import A, B, C, make_files


class FireLineContractTests(unittest.TestCase):
    def test_record_fired_at_zero_fire_emits_no_entry_line(self):
        all_consumed = (
            "# Friction scrape — consumed set\n\n"
            "## 2026-12-14 scrape (06:45 CST run)\n\n"
            f"- {A} — filed.\n- {B} — filed.\n- {C} — filed.\n"
        )
        tmp, pool, state = make_files(state=all_consumed)
        self.addCleanup(tmp.cleanup)
        fired = Path(tmp.name) / "fired.json"
        found, section = read.run_pending(
            pool, state, fired, record_fired=True
        )
        self.assertEqual(found.status, "PASS")
        self.assertEqual(section["fire"], [])
        self.assertFalse(
            any(
                line.startswith("Friction fire: ")
                for line in found.lines
            )
        )
        self.assertTrue(
            any(
                line.startswith("Friction fired set: ")
                and "now carries 0 heading(s)" in line
                for line in found.lines
            )
        )
        self.assertEqual(
            json.loads(fired.read_text(encoding="utf-8")), []
        )

    def test_every_fire_line_names_a_fire_heading(self):
        tmp, pool, state = make_files()
        self.addCleanup(tmp.cleanup)
        fired = Path(tmp.name) / "fired.json"
        found, _section = read.run_pending(
            pool, state, fired, record_fired=True
        )
        self.assertEqual(found.status, "PASS")
        entry_lines = [
            line[len("Friction fire: "):]
            for line in found.lines
            if line.startswith("Friction fire: ")
        ]
        self.assertEqual(entry_lines, [B, C])
        self.assertTrue(
            any(
                line.startswith("Friction fired set: ")
                for line in found.lines
            )
        )

    def test_failed_read_record_line_is_not_an_entry_line(self):
        # A read that did not stand must not present
        # an entry-shaped line for the hook to wake
        # on, and writes no fired set.
        tmp, pool, state = make_files()
        self.addCleanup(tmp.cleanup)
        fired = Path(tmp.name) / "fired.json"
        found, _section = read.run_pending(
            pool.with_name("absent.md"), state, fired,
            record_fired=True,
        )
        self.assertEqual(found.status, "FAIL")
        self.assertFalse(
            any(
                line.startswith("Friction fire: ")
                for line in found.lines
            )
        )
        self.assertTrue(
            any(
                line.startswith("Friction fired set: ")
                and "was not touched" in line
                for line in found.lines
            )
        )
        self.assertFalse(fired.exists())


if __name__ == "__main__":
    unittest.main()
