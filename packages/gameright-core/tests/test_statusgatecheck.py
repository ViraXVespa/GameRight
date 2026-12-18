"""The dispatch-time approval-gate check (issue #1043):
the Scope field the registry grammar gains, the
verdicts (blocked over a covering gate, clear, residue
with its named candidates, unverified over an unread
registry), the term matching (exact over normalized
terms), the registry re-read (a gate added to the
registry is caught on the next check), and the
handler's plain-words refusals.

Fixture registries are written in the registry's own
shape with synthetic gates. No test touches the live
registry or the live hub state; the handler tests run
over temporary trees.
"""
import io
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from gameright.core import definitions, statusgatecheck, statusgates
from gameright.core.contract import Reporter
from gameright.core.registry import Context, Registry
from gameright.core.statusgatecheck import run_gate_check

NOW = datetime(2026, 12, 17, 12, 0, 0, tzinfo=timezone.utc)

SCOPED = """\
# Approval Gates — a synthetic registry

## G-1 · The harbour festival poster
- **Held work:** printing the festival poster.
- **Gate:** the harbour committee's approval of the final proof.
- **Releases on:** the committee's recorded approval of the proof.
- **Scope:** print, poster
- **State:** WAITING.

## G-2 · The lighthouse tour
- **Held work:** opening the lighthouse to tours.
- **Gate:** the keeper's inspection.
- **Releases on:** the keeper's signed inspection note.
- **Scope:** tours, lighthouse
- **State:** WAITING.
"""

UNSCOPED = """\
# Approval Gates — a synthetic registry

## G-1 · The harbour festival poster
- **Held work:** printing the festival poster.
- **Gate:** the harbour committee's approval of the final proof.
- **State:** WAITING.
"""

RELEASED = """\
# Approval Gates — a synthetic registry

## G-1 · The harbour festival poster
- **Held work:** printing the festival poster.
- **Gate:** the harbour committee's approval of the final proof.
- **Scope:** print, poster
- **State:** RELEASED — the committee approved the proof
  on 2026-12-10 (recorded in the harbour log, #12).
"""

RELEASED_UNCITED = """\
# Approval Gates — a synthetic registry

## G-1 · The harbour festival poster
- **Held work:** printing the festival poster.
- **Gate:** the harbour committee's approval of the final proof.
- **Scope:** print, poster
- **State:** RELEASED — the committee approved it, someone said.
"""

OVERRIDDEN = """\
# Approval Gates — a synthetic registry

## G-1 · The harbour festival poster
- **Held work:** printing the festival poster.
- **Gate:** the harbour committee's approval of the final proof.
- **Scope:** print, poster
- **State:** WAITING.
- **Override:** the chair's word of 2026-12-11 (harbour log
  entry #9) releases this gate for the winter-market signal.
"""

OVERRIDE_UNCITED = """\
# Approval Gates — a synthetic registry

## G-1 · The harbour festival poster
- **Held work:** printing the festival poster.
- **Gate:** the harbour committee's approval of the final proof.
- **Scope:** print, poster
- **State:** WAITING.
- **Override:** the chair said this one could go.
"""

ODD_STATE = """\
# Approval Gates — a synthetic registry

## G-1 · The harbour festival poster
- **Held work:** printing the festival poster.
- **Gate:** the harbour committee's approval of the final proof.
- **Scope:** print, poster
- **State:** PENDING, probably.
"""


def write_registry(root: Path, text: str, name: str = "gates.md") -> Path:
    path = root / name
    path.write_text(text, encoding="utf-8")
    return path


class ScopeParseTests(unittest.TestCase):
    def test_the_scope_field_is_captured(self):
        entries = statusgates.parse_registry(SCOPED)
        self.assertEqual(entries[0]["scope"], "print, poster")
        self.assertEqual(
            statusgatecheck.scope_terms(entries[0]),
            ["print", "poster"],
        )

    def test_no_scope_field_denominates_none(self):
        entries = statusgates.parse_registry(UNSCOPED)
        self.assertIsNone(entries[0]["scope"])
        self.assertIsNone(statusgatecheck.scope_terms(entries[0]))

    def test_terms_normalize_case_and_whitespace(self):
        self.assertEqual(
            statusgatecheck.act_terms(["  Print ", "HARBOUR   Day", "print"]),
            ["print", "harbour day"],
        )


class VerdictTests(unittest.TestCase):
    def run_over(self, text, terms):
        with tempfile.TemporaryDirectory() as tmp:
            path = write_registry(Path(tmp), text)
            return run_gate_check(path, terms, now=NOW)

    def test_a_covering_gate_blocks_and_names_its_release(self):
        found, verdict = self.run_over(SCOPED, ["print"])
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(verdict["state"], "blocked")
        self.assertEqual(found.fields["covering"], 1)
        joined = "\n".join(found.lines)
        self.assertIn("G-1 · The harbour festival poster", joined)
        self.assertIn("committee's recorded approval of the proof", joined)
        self.assertIn("BLOCKED", joined)

    def test_a_parked_gate_covers_too(self):
        found, verdict = self.run_over(
            SCOPED.replace("WAITING.", "PARKED.", 1), ["poster"]
        )
        self.assertEqual(verdict["state"], "blocked")
        self.assertEqual(found.status, "FAIL")

    def test_disjoint_terms_clear(self):
        found, verdict = self.run_over(SCOPED, ["ferry", "schedule"])
        self.assertEqual(found.status, "PASS")
        self.assertEqual(verdict["state"], "clear")
        self.assertIn("proceeds", "\n".join(found.lines))

    def test_matching_is_over_normalized_terms(self):
        _found, verdict = self.run_over(SCOPED, ["  PRINT "])
        self.assertEqual(verdict["state"], "blocked")

    def test_an_unscoped_standing_gate_is_residue(self):
        found, verdict = self.run_over(UNSCOPED, ["print"])
        self.assertEqual(found.status, "INFO")
        self.assertEqual(verdict["state"], "residue")
        self.assertEqual(found.fields["residue"], 1)
        self.assertIn("denominates no scope", "\n".join(found.lines))

    def test_a_cited_override_over_a_covering_gate_is_residue(self):
        found, verdict = self.run_over(OVERRIDDEN, ["print"])
        self.assertEqual(found.status, "INFO")
        self.assertEqual(verdict["state"], "residue")
        self.assertIn("Override", "\n".join(found.lines))

    def test_an_uncited_override_does_not_unblock(self):
        found, verdict = self.run_over(OVERRIDE_UNCITED, ["print"])
        self.assertEqual(verdict["state"], "blocked")
        self.assertIn("does not stand", "\n".join(found.lines))

    def test_a_released_covering_gate_is_a_fact_not_a_block(self):
        found, verdict = self.run_over(RELEASED, ["print"])
        self.assertEqual(found.status, "PASS")
        self.assertEqual(verdict["state"], "clear")
        self.assertEqual(found.fields["released"], 1)
        self.assertIn("does not block", "\n".join(found.lines))

    def test_an_uncited_release_does_not_clear(self):
        found, verdict = self.run_over(RELEASED_UNCITED, ["print"])
        self.assertEqual(found.status, "INFO")
        self.assertEqual(verdict["state"], "residue")
        self.assertIn("cites no releasing event", "\n".join(found.lines))

    def test_an_unreadable_state_is_residue(self):
        _found, verdict = self.run_over(ODD_STATE, ["print"])
        self.assertEqual(verdict["state"], "residue")

    def test_an_unscoped_released_gate_is_moot(self):
        text = UNSCOPED.replace(
            "- **State:** WAITING.",
            "- **State:** RELEASED — approved on 2026-12-10 (log #3).",
        )
        found, verdict = self.run_over(text, ["print"])
        self.assertEqual(verdict["state"], "clear")
        self.assertEqual(found.status, "PASS")

    def test_a_missing_registry_is_unverified(self):
        with tempfile.TemporaryDirectory() as tmp:
            missing = Path(tmp) / "gates.md"
            found, verdict = run_gate_check(missing, ["print"], now=NOW)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(verdict["state"], "unverified")

    def test_a_registry_with_no_entries_is_unverified(self):
        found, verdict = self.run_over("# Nothing here\n", ["print"])
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(verdict["state"], "unverified")

    def test_a_gate_added_to_the_registry_is_caught_on_the_reread(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = write_registry(Path(tmp), UNSCOPED)
            _found, first = run_gate_check(path, ["tours"], now=NOW)
            self.assertEqual(first["state"], "residue")
            write_registry(Path(tmp), SCOPED)
            _found, second = run_gate_check(path, ["tours"], now=NOW)
        self.assertEqual(second["state"], "blocked")
        self.assertEqual(second["covering"][0]["name"].split(" ")[0], "G-2")


class HandlerTests(unittest.TestCase):
    def dispatch(self, args):
        registry = Registry()
        definitions.register(registry)
        command = registry.get("status", "gate-check")
        stream = io.StringIO()
        out = Reporter(stream)
        ctx = Context(command, args, out, registry)
        status, fields = statusgatecheck.gate_check(ctx)
        return status, fields, out.buffered

    def base_args(self, **overrides):
        args = SimpleNamespace(
            root="", requester="", registry="", act="", term=[]
        )
        for key, value in overrides.items():
            setattr(args, key, value)
        return args

    def test_the_registry_override_runs_without_a_config(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = write_registry(Path(tmp), SCOPED)
            status, fields, _lines = self.dispatch(
                self.base_args(registry=str(path), term=["print"])
            )
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["state"], "blocked")

    def test_an_act_stating_no_terms_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = write_registry(Path(tmp), SCOPED)
            status, fields, lines = self.dispatch(
                self.base_args(registry=str(path), term=[])
            )
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["error"], "no-terms")
        self.assertIn("states no scope terms", "\n".join(lines))

    def test_the_default_is_gates_md_at_the_root(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_registry(root, SCOPED)
            status, fields, _lines = self.dispatch(
                self.base_args(root=str(root), term=["ferry"])
            )
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["state"], "clear")
        self.assertEqual(fields["gates"], 2)


if __name__ == "__main__":
    unittest.main()
