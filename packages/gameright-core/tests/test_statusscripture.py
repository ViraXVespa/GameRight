"""The scripture check (issue #675): the ruling
records' quoted spans verified against the sources
they cite — the parse (each surface's record
grammar, the span/citation pairing), the verdicts
(a span verified, a span not found at its source, a
span standing as only part of its source's sentence
with the source's continuation or dropped opening
printed, a record carrying no cited span, a record
declaring itself gloss-only on its face, a cited
source that cannot be read, an unread surface), and
the handler over named surfaces.

The fixtures are built from the 2026-12-14
scripture repair's documented cases, in the
surfaces' own shapes: the register's cut quote
("Ignore it." for her full sentence), the memory
file's dropped opening ("Yeah, I want it edited so
it works properly."), the register's recovered
clean entry, a pre-repair gloss-only gate. Fixture
trees are temporary; no test touches the live
registers, the live memory files, or the live hub
state."""
import io
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from gameright.core import definitions, mcp, statusscripture
from gameright.core.contract import Reporter
from gameright.core.registry import Context, Registry
from gameright.core.statusscripture import run_scripture_check

NOW = datetime(2026, 12, 15, 8, 0, 0, tzinfo=timezone.utc)

NOTE_1209 = """\
# 2026-12-09

- 04:41 CST — the seven rulings, main chat. On stale
  guidance she said: "Ignore it. It may be stale by
  this point in time, anyway." On the plan she said:
  "I approve the plan."
"""

NOTE_1210 = """\
# 2026-12-10

- 09:12 CST — on branch protection she said: "Not
  until it's ready for it, that's for damn sure."
"""

NOTE_1208 = """\
# 2026-12-08

- 21:03 CST — the studio call, main chat: "Switch to
  a hard delete — old UI removed wholesale, rebuild
  as one cutover" — recorded at the time.
"""

NOTE_1213 = """\
# 2026-12-13

- 06:35 CST — #1886, on the artefact wording: "Yeah,
  I want it edited so it works properly. My words
  were never meant to be locked. They were just a
  suggestion for you to use as a baseline."
"""

DECISIONS_TRUNCATED = """\
# Open decisions — the house's register

## Decided 2026-12-09 04:41 (Vira, main chat — all seven presented items)

- **Stale guidance (DD #201):** on the stale
  instructions standing in an old note, her word
  was "Ignore it." — recorded at the time.
"""

DECISIONS_CLEAN = """\
# Open decisions — the house's register

## Decided 2026-12-08 (Vira, main chat)

1. **Studio rebuild (DD #139):** "Switch to a hard
   delete — old UI removed wholesale, rebuild as
   one cutover" (recorded in
   file:memory/2026-12-08.md).
"""

GATES_MIXED = """\
# Approval Gates — the live registry

## G-2 · The gift PR
- **Held work:** preparing and sending the adopted
  tree upstream.
- **Gate:** her word at send time (Vira,
  2026-12-10).
- **State:** WAITING.

## G-4 · Branch protection
- **Held work:** turning on branch protection.
- **Her word:** "Not until it's ready for it,
  that's for damn sure." (Vira, 2026-12-10)
- **State:** WAITING.

## G-6 · The public push
- **Held work:** the public push.
- *Record form: house gloss only — no verbatim of
  the underlying ruling is preserved in this
  record.*
- **State:** WAITING.

## G-9 · A struck gate
- **Held work:** nothing; the gate is spent.
- **Her word:** "Ship it on Friday." (Vira,
  2026-12-09)
- **State:** RELEASED.
"""

GATES_REMOVED = """\
# Approval Gates — the live registry

## Removed gates

**G-9 — removed 2026-12-09 05:32 CST (no gate on the republication).**
- Her ruling (main chat, 2026-12-09 05:32 CST,
  verbatim): "I approve the plan."
- The republication is **not gated**: this record
  stands only as the removal record.
"""

MEMORY_DROPPED_HEAD = """\
# MEMORY.md

## Her rulings that bind everything
- **Her words are a baseline, never a lock:**
  "My words were never meant to be locked. They
  were just a suggestion for you to use as a
  baseline." (Vira, 2026-12-13 06:35 CST)
"""


def _tree(case: unittest.TestCase) -> Path:
    tmp = tempfile.TemporaryDirectory()
    case.addCleanup(tmp.cleanup)
    root = Path(tmp.name)
    (root / "memory").mkdir()
    return root


def _write(root: Path, rel: str, text: str) -> Path:
    path = root / rel
    path.write_text(text, encoding="utf-8")
    return path


class TruncationTests(unittest.TestCase):
    def test_a_cut_quote_is_a_truncation_candidate(self):
        root = _tree(self)
        _write(root, "memory/2026-12-09.md", NOTE_1209)
        surface = _write(
            root, "open-decisions.md", DECISIONS_TRUNCATED
        )
        found, section = run_scripture_check([surface], now=NOW)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(section["state"], "defective")
        (candidate,) = section["surfaces"][0]["candidates"]
        self.assertEqual(candidate["kind"], "truncated")
        self.assertEqual(candidate["detail"], "after")
        self.assertIn("It may be stale", candidate["extra"])
        text = "\n".join(found.lines)
        self.assertIn("candidate truncation", text)
        self.assertIn("It may be stale", text)

    def test_a_dropped_opening_is_a_truncation_candidate(self):
        root = _tree(self)
        _write(root, "memory/2026-12-13.md", NOTE_1213)
        surface = _write(root, "MEMORY.md", MEMORY_DROPPED_HEAD)
        found, section = run_scripture_check([surface], now=NOW)
        self.assertEqual(found.status, "FAIL")
        (candidate,) = section["surfaces"][0]["candidates"]
        self.assertEqual(candidate["kind"], "truncated")
        self.assertEqual(candidate["detail"], "before")
        self.assertIn(
            "Yeah, I want it edited", candidate["extra"]
        )


class CleanAndCandidateTests(unittest.TestCase):
    def test_a_faithful_record_passes(self):
        root = _tree(self)
        _write(root, "memory/2026-12-08.md", NOTE_1208)
        surface = _write(
            root, "open-decisions.md", DECISIONS_CLEAN
        )
        found, section = run_scripture_check([surface], now=NOW)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(section["state"], "sound")
        self.assertEqual(section["counts"]["verified"], 1)
        self.assertEqual(section["counts"]["candidates"], 0)

    def test_the_gates_fixture_names_each_class(self):
        root = _tree(self)
        _write(root, "memory/2026-12-09.md", NOTE_1209)
        _write(root, "memory/2026-12-10.md", NOTE_1210)
        surface = _write(root, "gates.md", GATES_MIXED)
        found, section = run_scripture_check([surface], now=NOW)
        self.assertEqual(found.status, "FAIL")
        surface_section = section["surfaces"][0]
        kinds = {
            c["record"]: c["kind"]
            for c in surface_section["candidates"]
        }
        # G-2 carries no quoted span at all.
        self.assertEqual(kinds["G-2 · The gift PR"], "gloss-only")
        # G-9's quote does not stand in its source.
        self.assertEqual(kinds["G-9 · A struck gate"], "not-found")
        # G-4's quote stands verbatim; G-6 declares itself.
        self.assertEqual(surface_section["verified"], 1)
        self.assertEqual(
            surface_section["declared"], ["G-6 · The public push"]
        )
        text = "\n".join(found.lines)
        self.assertIn("declared gloss-only on its face", text)
        self.assertIn("stay agentic judgements", text)

    def test_a_removed_gate_entry_is_a_record(self):
        root = _tree(self)
        _write(root, "memory/2026-12-09.md", NOTE_1209)
        surface = _write(root, "gates.md", GATES_REMOVED)
        found, section = run_scripture_check([surface], now=NOW)
        self.assertEqual(found.status, "PASS")
        surface_section = section["surfaces"][0]
        self.assertEqual(surface_section["records"], 1)
        self.assertEqual(surface_section["verified"], 1)

    def test_a_missing_cited_source_is_named(self):
        root = _tree(self)
        surface = _write(
            root,
            "gates.md",
            "# Approval Gates\n\n"
            "## G-1 · The dated gate\n"
            '- **Her word:** "A sentence she said." '
            "(Vira, 2026-12-25)\n"
            "- **State:** WAITING.\n",
        )
        found, section = run_scripture_check([surface], now=NOW)
        self.assertEqual(found.status, "FAIL")
        (candidate,) = section["surfaces"][0]["candidates"]
        self.assertEqual(candidate["kind"], "unresolved-source")
        self.assertIn("2026-12-25", candidate["detail"])

    def test_an_unread_surface_is_unverified_never_a_pass(self):
        root = _tree(self)
        missing = root / "gates.md"
        found, section = run_scripture_check([missing], now=NOW)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(section["state"], "unverified")
        self.assertIn(
            "could not be read", "\n".join(found.lines)
        )


class AnchorTests(unittest.TestCase):
    def test_a_span_far_from_its_cited_line_is_named(self):
        root = _tree(self)
        filler = "\n\n".join(
            f"- filler entry {n}, nothing quoted."
            for n in range(60)
        )
        note = (
            "# 2026-12-09\n\n"
            + filler
            + '\n\n- late entry: "Ignore it. It may be '
            "stale by this point in time, anyway.\"\n"
        )
        _write(root, "memory/2026-12-09.md", note)
        surface = _write(
            root,
            "open-decisions.md",
            "# Open decisions\n\n"
            "## Decided 2026-12-09 (Vira, main chat)\n\n"
            '- **Stale guidance:** "Ignore it." '
            "(memory/2026-12-09.md#L3).\n",
        )
        found, section = run_scripture_check([surface], now=NOW)
        self.assertEqual(found.status, "FAIL")
        (candidate,) = section["surfaces"][0]["candidates"]
        self.assertEqual(candidate["kind"], "not-found")
        self.assertIn("not at the cited line 3", candidate["detail"])


class HandlerTests(unittest.TestCase):
    def _ctx(self, args) -> Context:
        registry = Registry()
        definitions.register(registry)
        command = registry.get("status", "scripture-check")
        out = Reporter(io.StringIO())
        return Context(command, args, out, registry)

    def test_the_handler_runs_over_named_surfaces(self):
        root = _tree(self)
        _write(root, "memory/2026-12-08.md", NOTE_1208)
        surface = _write(
            root, "open-decisions.md", DECISIONS_CLEAN
        )
        ctx = self._ctx(
            SimpleNamespace(
                surface=[str(surface)], sources=[], requester=""
            )
        )
        status, fields = statusscripture.scripture_check(ctx)
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["state"], "sound")
        self.assertEqual(fields["verified"], 1)

    def test_the_command_is_registered_and_read_classified(self):
        registry = Registry()
        definitions.register(registry)
        command = registry.get("status", "scripture-check")
        self.assertEqual(
            command.handler,
            "gameright.core.statusscripture:scripture_check",
        )
        self.assertEqual(
            mcp.ACCESS["status scripture-check"], "read"
        )

    def test_the_about_output_still_fits_its_budget(self):
        registry = Registry()
        definitions.register(registry)
        command = registry.get("status", "about")
        out = Reporter(io.StringIO())
        ctx = Context(command, SimpleNamespace(), out, registry)
        definitions.about(ctx)
        # The contract budget's line number, copied as a literal:
        # The contract budget's line number, copied as a literal:
        # 42 since record-append's entry raised it on the
        # tree merged with gate-check (issues #1049 and
        # #1043); 41 since gate-check's entry raised it on the
        # combined tree (issue #1043); 40 since source-check's
        # and landing-receipt's entries raised it (issues
        # #1042 and #1041); 38 since the Status Update flow's
        # entries raised it (issue #961); 36 since figures-check's entry
        # raised it (issue #1046; the board-organization actors'
        # entries raised it before, issue #841; the raises are
        # recorded in the about_lines ledger in statuspacket.py).
        # 44 since the seat-span pair's entries raised it
        # (issue #1480).
        self.assertLessEqual(len(out.buffered), 44)
        self.assertTrue(
            any("scripture-check" in line for line in out.buffered)
        )


if __name__ == "__main__":
    unittest.main()
