"""The friction scrape's pending read (issue #639):
the parses, the append-fire path, and the read's
refusals. The consume act's tests stand in
test_statusfrictionact.py."""
from __future__ import annotations

import io
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from gameright.core import definitions, mcp, statusfrictionact
from gameright.core import statusfriction as friction
from gameright.core import statusfrictionread as read
from gameright.core.contract import Reporter
from gameright.core.registry import Context, Registry

POOL = """\
# GameRight friction pool

House preamble.

---

## Entries

### 2026-12-14 · Desk A · `gameright prove x`
What happened: one.
Expected instead: two.
Evidence: fixture.

### 2026-12-14 · Video B — Backup · `gameright doc y`
What happened: three.
Addendum (same desk, later): four.

### 2026-12-14 · Video B — Backup · `gameright doc y` writer formatting
What happened: five.
"""

A = "2026-12-14 · Desk A · `gameright prove x`"
B = "2026-12-14 · Video B — Backup · `gameright doc y`"
C = "2026-12-14 · Video B — Backup · `gameright doc y` writer formatting"
D = "2026-12-15 · Desk D · `gameright look w`"

STATE = """\
# Friction scrape — consumed set

Headings of pool entries already dispositioned by a scrape run.

## 2026-12-14 scrape (06:45 CST run)

- {a} — holds up; filed as GameRight #000.

## Not consumed

- {b} — cannot-verify in this run. Left unconsumed.
""".format(a=A, b=B)


def make_files(pool=POOL, state=STATE):
    tmp = tempfile.TemporaryDirectory()
    root = Path(tmp.name)
    pool_path = root / "pool.md"
    pool_path.write_text(pool, encoding="utf-8")
    state_path = root / "state.md"
    if state is not None:
        state_path.write_text(state, encoding="utf-8")
    return tmp, pool_path, state_path


class ParseTests(unittest.TestCase):
    def test_pool_entries_in_order_addenda_belong(self):
        entries = friction.parse_pool(POOL)
        self.assertEqual([e["heading"] for e in entries], [A, B, C])
        self.assertTrue(
            any("Addendum" in line for line in entries[1]["body"])
        )

    def test_consumed_skips_the_not_consumed_section(self):
        self.assertEqual(friction.parse_consumed(STATE, [A, B, C]), {A})

    def test_a_later_run_section_supersedes_not_consumed(self):
        state = STATE + (
            "\n## 2026-12-14 scrape (14:45 CST run)\n\n"
            f"- {B} — verified-clear on the later read.\n"
        )
        self.assertEqual(friction.parse_consumed(state, [A, B, C]), {A, B})

    def test_a_desk_name_may_carry_the_separator(self):
        # The live shape: "Video B — Backup" contains
        # the very separator the note follows, so the
        # item's heading is matched against the pool,
        # never split on the first separator.
        state = (
            "# Friction scrape — consumed set\n\n"
            "## 2026-12-14 scrape (06:45 CST run)\n\n"
            f"- {B} — holds up; filed as GameRight #002.\n"
        )
        self.assertEqual(
            friction.parse_consumed(state, [A, B, C]), {B}
        )

    def test_a_prefix_sibling_is_not_consumed_by_its_prefix(self):
        # C's heading extends B's by a trailing
        # qualifier; an item naming C consumes C only.
        state = (
            "# Friction scrape — consumed set\n\n"
            "## 2026-12-14 scrape (06:45 CST run)\n\n"
            f"- {C} — holds up; filed as GameRight #003.\n"
        )
        self.assertEqual(
            friction.parse_consumed(state, [A, B, C]), {C}
        )

    def test_pending_is_pool_minus_consumed(self):
        entries = friction.parse_pool(POOL)
        pending = friction.pending_entries(entries, {A})
        self.assertEqual([e["heading"] for e in pending], [B, C])


class PendingReadTests(unittest.TestCase):
    def test_pending_names_both_unconsumed_entries(self):
        tmp, pool, state = make_files()
        self.addCleanup(tmp.cleanup)
        found, section = read.run_pending(pool, state, None)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(section["pending"][0]["heading"], B)
        self.assertEqual(
            [e["heading"] for e in section["pending"]], [B, C]
        )
        self.assertTrue(
            any(line == f"Friction pending: {C}" for line in found.lines)
        )

    def test_missing_state_reads_as_nothing_consumed(self):
        tmp, pool, state = make_files(state=None)
        self.addCleanup(tmp.cleanup)
        found, section = read.run_pending(pool, state, None)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(len(section["pending"]), 3)

    def test_missing_pool_is_unverified_never_empty(self):
        tmp, pool, state = make_files()
        self.addCleanup(tmp.cleanup)
        found, section = read.run_pending(
            pool.with_name("absent.md"), state, None
        )
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(section["state"], "unverified")

    def test_shapeless_pool_is_defective(self):
        tmp, pool, state = make_files(pool="# Pool\n\nNo entries.\n")
        self.addCleanup(tmp.cleanup)
        found, section = read.run_pending(pool, state, None)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(section["state"], "defective")

    def test_malformed_fired_file_is_unverified(self):
        tmp, pool, state = make_files()
        self.addCleanup(tmp.cleanup)
        fired = Path(tmp.name) / "fired.json"
        fired.write_text('{"not": "a list"}', encoding="utf-8")
        found, section = read.run_pending(pool, state, fired)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(section["state"], "unverified")


class AppendFireTests(unittest.TestCase):
    """The append-fire path: an appended entry is the
    fire set's only new member, and recording the
    fired set is what a dry run never does."""

    def test_append_fires_only_the_new_entry(self):
        tmp, pool, state = make_files()
        self.addCleanup(tmp.cleanup)
        fired = Path(tmp.name) / "fired.json"
        found, section = read.run_pending(
            pool, state, fired, record_fired=True
        )
        self.assertEqual(found.status, "PASS")
        self.assertEqual(
            [e["heading"] for e in section["fire"]], [B, C]
        )
        self.assertEqual(
            json.loads(fired.read_text(encoding="utf-8")), [B, C]
        )
        # The append: a new entry lands on the pool.
        pool.write_text(
            POOL + f"\n### {D}\nWhat happened: six.\n",
            encoding="utf-8",
        )
        found, section = read.run_pending(
            pool, state, fired, record_fired=True
        )
        self.assertEqual(
            [e["heading"] for e in section["pending"]], [B, C, D]
        )
        self.assertEqual([e["heading"] for e in section["fire"]], [D])
        self.assertEqual(
            json.loads(fired.read_text(encoding="utf-8")), [B, C, D]
        )

    def test_without_record_fired_the_fired_file_is_untouched(self):
        tmp, pool, state = make_files()
        self.addCleanup(tmp.cleanup)
        fired = Path(tmp.name) / "fired.json"
        fired.write_text("[]\n", encoding="utf-8")
        found, _section = read.run_pending(pool, state, fired)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(fired.read_text(encoding="utf-8"), "[]\n")


class HandlerAndMcpTests(unittest.TestCase):
    def test_handler_dispatch_and_classification(self):
        tmp, pool, state = make_files()
        self.addCleanup(tmp.cleanup)
        registry = Registry()
        definitions.register(registry)
        command = registry.get("status", "friction-scrape")
        args = SimpleNamespace(
            pool=str(pool), state=str(state), fired="",
            record_fired=False, record=None, run="",
        )
        out = Reporter(io.StringIO())
        ctx = Context(command, args, out, registry)
        status, fields = statusfrictionact.friction_scrape(ctx)
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["pending"], 2)
        self.assertFalse(mcp.command_writes(command, {}))
        self.assertTrue(
            mcp.command_writes(command, {"record": [B]})
        )
        self.assertTrue(
            mcp.command_writes(command, {"record_fired": True})
        )


if __name__ == "__main__":
    unittest.main()
