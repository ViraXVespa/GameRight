from statusgateskit import *  # noqa: F401,F403
import tempfile
import unittest
from pathlib import Path
from gameright.core import definitions, mcp, statusgates
from gameright.core.statusgates import (
    compute_section,
    parse_registry,
    run_gates_check,
)
from statusgateskit import NOW, RELEASED_CITED, RELEASED_CITED_URL, RELEASED_DATE_ONLY, RELEASED_UNCITED, SOUND, write_registry


class ParseRegistryTests(unittest.TestCase):
    def test_the_sound_registry_parses_every_gate(self):
        entries = parse_registry(SOUND)
        self.assertEqual([e["id"] for e in entries], ["G-1", "G-2", "G-3"])
        self.assertEqual(entries[0]["state_word"], "WAITING")
        self.assertEqual(entries[2]["state_word"], "PARKED")
        for entry in entries:
            self.assertEqual(entry["defects"], [])
            self.assertTrue(entry["held_work"])
            self.assertTrue(entry["gate"])

    def test_the_gates_label_with_parts_is_a_gate_field(self):
        entries = parse_registry(SOUND)
        self.assertIn("STRENGTH", entries[1]["gate"])

    def test_a_missing_state_field_is_a_shape_defect(self):
        entries = parse_registry(
            "## G-1 · Thing\n"
            "- **Held work:** the thing.\n"
            "- **Gate:** her word.\n"
        )
        self.assertEqual(len(entries), 1)
        self.assertTrue(
            any("State" in defect for defect in entries[0]["defects"])
        )

    def test_a_missing_held_work_field_is_a_shape_defect(self):
        entries = parse_registry(
            "## G-1 · Thing\n"
            "- **Gate:** her word.\n"
            "- **State:** WAITING.\n"
        )
        self.assertTrue(
            any("Held work" in defect for defect in entries[0]["defects"])
        )

    def test_a_missing_gate_field_is_a_shape_defect(self):
        entries = parse_registry(
            "## G-1 · Thing\n"
            "- **Held work:** the thing.\n"
            "- **State:** WAITING.\n"
        )
        self.assertTrue(
            any("Gate" in defect for defect in entries[0]["defects"])
        )

    def test_a_duplicate_gate_id_is_a_shape_defect(self):
        entries = parse_registry(SOUND + "\n" + SOUND.split("---", 1)[1])
        dupes = [e for e in entries if e["defects"]]
        self.assertEqual(len(dupes), 3)
        self.assertTrue(
            all("two entries" in d for e in dupes for d in e["defects"])
        )

    def test_a_released_gate_with_a_citation_is_cited(self):
        for text in (RELEASED_CITED, RELEASED_CITED_URL):
            entries = parse_registry(text)
            self.assertTrue(entries[0]["cited"], text)

    def test_a_released_gate_without_a_citation_is_not_cited(self):
        for text in (RELEASED_UNCITED, RELEASED_DATE_ONLY):
            entries = parse_registry(text)
            self.assertFalse(entries[0]["cited"], text)


class VerdictTests(unittest.TestCase):
    def section(self, text):
        return compute_section(parse_registry(text), "gates.md", NOW)

    def test_a_sound_registry_passes_with_the_board_printed(self):
        section = self.section(SOUND)
        self.assertEqual(section["state"], "sound")
        self.assertEqual(section["counts"]["waiting"], 2)
        self.assertEqual(section["counts"]["parked"], 1)
        self.assertEqual(section["counts"]["defects"], 0)
        lines = statusgates.section_lines(section)
        for gate_id in ("G-1", "G-2", "G-3"):
            self.assertTrue(
                any(gate_id in line for line in lines), gate_id
            )

    def test_a_cited_release_passes(self):
        section = self.section(RELEASED_CITED)
        self.assertEqual(section["state"], "sound")
        self.assertEqual(section["counts"]["released"], 1)

    def test_an_uncited_release_is_a_named_defect(self):
        section = self.section(RELEASED_UNCITED)
        self.assertEqual(section["state"], "defective")
        kinds = [
            defect["kind"]
            for gate in section["gates"]
            for defect in gate["defects"]
        ]
        self.assertEqual(kinds, ["uncited-release"])
        lines = statusgates.section_lines(section)
        self.assertTrue(any("cites no releasing event" in line
                            for line in lines))

    def test_a_malformed_entry_is_a_named_defect(self):
        section = self.section(
            "## G-1 · Thing\n- **Held work:** the thing.\n"
        )
        self.assertEqual(section["state"], "defective")
        kinds = {
            defect["kind"]
            for gate in section["gates"]
            for defect in gate["defects"]
        }
        self.assertEqual(kinds, {"malformed"})

    def test_an_unknown_state_word_is_a_named_defect(self):
        section = self.section(
            "## G-1 · Thing\n"
            "- **Held work:** the thing.\n"
            "- **Gate:** her word.\n"
            "- **State:** PENDING — soon, surely.\n"
        )
        self.assertEqual(section["state"], "defective")
        defect = section["gates"][0]["defects"][0]
        self.assertEqual(defect["kind"], "unknown-state")
        self.assertIn("PENDING", defect["detail"])

    def test_a_registry_with_no_entries_is_defective(self):
        section = self.section("# Some other file\n\nProse only.\n")
        self.assertEqual(section["state"], "defective")
        self.assertEqual(section["counts"]["gates"], 0)
        lines = statusgates.section_lines(section)
        self.assertTrue(any("no gate entries" in line for line in lines))

    def test_a_cited_override_stands_on_a_waiting_gate(self):
        # The Author's word recorded on the entry (issue
        # #526): the gate still stands WAITING — the
        # registry is sound, the override is cited, and
        # the board's line says both.
        section = self.section(
            "## G-1 · The trailer shoot\n"
            "- **Held work:** the reveal trailer's shoot.\n"
            "- **Gate:** the Author's certification.\n"
            "- **State:** WAITING.\n"
            "- **Override:** her word, 2026-12-13, on #526 —\n"
            "  shoot this once despite the gate.\n"
        )
        self.assertEqual(section["state"], "sound")
        gate = section["gates"][0]
        self.assertTrue(gate["override"])
        self.assertTrue(gate["override_cited"])
        lines = statusgates.section_lines(section)
        self.assertTrue(any("an override stands" in line for line in lines))

    def test_an_uncited_override_is_a_named_defect(self):
        section = self.section(
            "## G-1 · The trailer shoot\n"
            "- **Held work:** the reveal trailer's shoot.\n"
            "- **Gate:** the Author's certification.\n"
            "- **State:** WAITING.\n"
            "- **Override:** she said go, trust me.\n"
        )
        self.assertEqual(section["state"], "defective")
        kinds = [
            defect["kind"]
            for gate in section["gates"]
            for defect in gate["defects"]
        ]
        self.assertEqual(kinds, ["uncited-override"])


class RunTests(unittest.TestCase):
    def test_an_unreadable_registry_is_unverified_never_a_pass(self):
        with tempfile.TemporaryDirectory() as tmp:
            missing = Path(tmp) / "gates.md"
            found, section = run_gates_check(missing, now=NOW)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(section["state"], "unverified")
        self.assertTrue(
            any("unverified" in line for line in found.lines)
        )

    def test_a_sound_registry_file_passes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = write_registry(Path(tmp), SOUND)
            found, section = run_gates_check(path, now=NOW)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(section["state"], "sound")
        self.assertEqual(found.fields["gates"], 3)
        self.assertIn(str(path), section["provenance"])
