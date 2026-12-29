from statusscripturekit import *  # noqa: F401,F403
import unittest
from gameright.core.statusscripture import run_scripture_check
from statusscripturekit import DECISIONS_CLEAN, DECISIONS_TRUNCATED, GATES_MIXED, GATES_REMOVED, MEMORY_DROPPED_HEAD, NOTE_1208, NOTE_1209, NOTE_1210, NOTE_1213, NOW, _tree, _write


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
        # The cited date predates the house's memory (its
        # earliest standing note is 2026-12-15), so its
        # daily note stands at no leg of the resolution —
        # not in this tree, in no root, and not in the
        # home the memory files live in: the cited source
        # stands missing on every machine.
        surface = _write(
            root,
            "gates.md",
            "# Approval Gates\n\n"
            "## G-1 · The dated gate\n"
            '- **Her word:** "A sentence she said." '
            "(Vira, 2026-12-05)\n"
            "- **State:** WAITING.\n",
        )
        found, section = run_scripture_check([surface], now=NOW)
        self.assertEqual(found.status, "FAIL")
        (candidate,) = section["surfaces"][0]["candidates"]
        self.assertEqual(candidate["kind"], "unresolved-source")
        self.assertIn("2026-12-05", candidate["detail"])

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
