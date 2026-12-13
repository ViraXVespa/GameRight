"""The approval-gates check (issue #518): the registry
parse (the entry grammar, the state vocabulary, the
release citation), the verdicts (sound, defective with
its named classes, unverified over an unread registry),
the path resolution (the --registry override, the
config's gates: setting, the root default), and the
handler's plain-words refusals.

Fixture registries are written in the registry's own
shape, modelled on the live gates.md. No test touches
the live registry or the live hub state; the handler
tests run over temporary trees."""
import io
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from gameright.core import definitions, mcp, statusgates
from gameright.core.contract import Reporter
from gameright.core.registry import Context, Registry
from gameright.core.statusgates import (
    compute_section,
    parse_registry,
    run_gates_check,
)

NOW = datetime(2026, 12, 13, 22, 0, 0, tzinfo=timezone.utc)

SOUND = """\
# Approval Gates — the live registry

State vocabulary: WAITING (gate in force, work undone) ·
RELEASED (releasing event on record, with citation) ·
PARKED (held by her word until she calls the moment).

---

## G-1 · The trailer shoot
- **Held work:** the reveal trailer's shoot.
- **Gate:** the Author's certification of the live build.
- **Releases on:** her certification of the live build.
- **State:** WAITING.

## G-2 · The gift PR
- **Held work:** preparing and sending the adopted tree upstream.
- **Gates (two, both required):** (a) STRENGTH — the results
  show a decisive advantage; (b) SAY-SO — her explicit word
  at send time.
- **State:** WAITING — neither gate has released.

## G-3 · The parked scrub
- **Held work:** the history rewrite itself.
- **Gate:** her call of a good moment.
- **State:** PARKED. Local record only.
"""

RELEASED_CITED = """\
## G-1 · The finished thing
- **Held work:** the finished thing's send.
- **Gate:** the Author's word.
- **State:** RELEASED — her ruling, 2026-12-13, on #518.
"""

RELEASED_CITED_URL = """\
## G-1 · The finished thing
- **Held work:** the finished thing's send.
- **Gate:** the Author's word.
- **State:** RELEASED — recorded 2026-12-13 at
  https://example.invalid/record.
"""

RELEASED_UNCITED = """\
## G-1 · The finished thing
- **Held work:** the finished thing's send.
- **Gate:** the Author's word.
- **State:** RELEASED — a desk reported it complete.
"""

RELEASED_DATE_ONLY = """\
## G-1 · The finished thing
- **Held work:** the finished thing's send.
- **Gate:** the Author's word.
- **State:** RELEASED — on 2026-12-13, per the desk.
"""


def write_registry(root: Path, text: str, name: str = "gates.md") -> Path:
    path = root / name
    path.write_text(text, encoding="utf-8")
    return path


def write_config(root: Path, text: str) -> None:
    design = root / "design"
    design.mkdir(parents=True, exist_ok=True)
    (design / "status.yaml").write_text(text, encoding="utf-8")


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


class HandlerTests(unittest.TestCase):
    def dispatch(self, args):
        registry = Registry()
        definitions.register(registry)
        command = registry.get("status", "gates-check")
        stream = io.StringIO()
        out = Reporter(stream)
        ctx = Context(command, args, out, registry)
        status, fields = statusgates.gates_check(ctx)
        return status, fields, out.buffered

    def base_args(self, **overrides):
        args = SimpleNamespace(root="", requester="", registry="")
        for key, value in overrides.items():
            setattr(args, key, value)
        return args

    def test_the_registry_override_runs_without_a_config(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = write_registry(Path(tmp), SOUND)
            status, fields, _lines = self.dispatch(
                self.base_args(registry=str(path))
            )
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["state"], "sound")

    def test_the_default_is_gates_md_at_the_root(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_registry(root, SOUND)
            status, fields, _lines = self.dispatch(
                self.base_args(root=str(root))
            )
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["gates"], 3)

    def test_the_configured_gates_path_is_read(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_registry(root, SOUND, name="approval-gates.md")
            write_config(root, "gates: approval-gates.md\n")
            status, fields, _lines = self.dispatch(
                self.base_args(root=str(root))
            )
        self.assertEqual(status, "PASS")
        self.assertTrue(
            fields["registry"].endswith("approval-gates.md")
        )

    def test_a_profile_gates_path_wins_over_the_top_level(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_registry(root, SOUND, name="hub-gates.md")
            write_registry(root, RELEASED_UNCITED, name="top-gates.md")
            write_config(
                root,
                "gates: top-gates.md\n"
                "requesters:\n"
                "  hub:\n"
                "    gates: hub-gates.md\n",
            )
            status, fields, _lines = self.dispatch(
                self.base_args(root=str(root), requester="hub")
            )
        self.assertEqual(status, "PASS")
        self.assertTrue(fields["registry"].endswith("hub-gates.md"))

    def test_a_missing_registry_is_unverified_not_a_refusal(self):
        with tempfile.TemporaryDirectory() as tmp:
            status, fields, lines = self.dispatch(
                self.base_args(root=str(Path(tmp)))
            )
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["state"], "unverified")
        self.assertTrue(any("unverified" in line for line in lines))

    def test_a_bad_config_refuses_in_plain_words(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_config(root, "nonsense: [unclosed\n")
            status, fields, lines = self.dispatch(
                self.base_args(root=str(root))
            )
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["error"], "bad-config")
        self.assertTrue(any("did not run" in line for line in lines))

    def test_the_run_writes_nothing_and_moves_no_watermark(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_registry(root, SOUND)
            status, _fields, _lines = self.dispatch(
                self.base_args(root=str(root))
            )
            self.assertEqual(status, "PASS")
            self.assertEqual(
                sorted(p.name for p in root.iterdir()), ["gates.md"]
            )
            self.assertFalse(
                (root / "design" / "status-watermarks.json").exists()
            )

    def test_the_command_is_registered_and_read_classified(self):
        registry = Registry()
        definitions.register(registry)
        command = registry.get("status", "gates-check")
        self.assertFalse(mcp.command_writes(command, {}))


if __name__ == "__main__":
    unittest.main()
