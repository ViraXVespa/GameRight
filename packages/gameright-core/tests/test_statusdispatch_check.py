from statusdispatchkit import *  # noqa: F401,F403
import tempfile
import unittest
from pathlib import Path
from unittest import mock
from gameright.core import definitions, statusdispatch
from gameright.core.statusdispatch import (
    parse_citation,
    parse_entry,
    resolve_entry,
    run_dispatch_check,
    run_dispatch_render,
)
from statusdispatchkit import NOW, SOUND_GH, entry_text, write_registry, write_store


class CheckTests(unittest.TestCase):
    def run_check(self, root, gh=SOUND_GH):
        store = root / "dispatch.d"
        registry = root / "gates.md"
        with mock.patch.object(statusdispatch.resolve, "_gh_json", gh):
            return run_dispatch_check(store, registry, root, now=NOW)

    def test_a_sound_store_passes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_store(root, {"the-build": entry_text(gates="G-1 WAITING")})
            write_registry(root)
            found, section = self.run_check(root)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(section["state"], "sound")
        self.assertEqual(found.fields["resolved"], 1)

    def test_a_claimed_release_the_registry_denies_is_a_defect(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_store(
                root, {"the-build": entry_text(gates="G-1 RELEASED")}
            )
            write_registry(root)
            found, section = self.run_check(root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(section["state"], "defective")
        kinds = [
            d["kind"]
            for e in section["entries"]
            for d in e["defects"]
        ]
        self.assertIn("gate-state-conflict", kinds)

    def test_a_gate_released_since_dispatch_is_a_note_not_a_defect(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_store(
                root, {"the-build": entry_text(gates="G-2 WAITING")}
            )
            write_registry(root)
            found, section = self.run_check(root)
        self.assertEqual(found.status, "PASS")
        notes = [
            n["kind"]
            for e in section["entries"]
            for n in e.get("notes", [])
        ]
        self.assertIn("gate-released-since", notes)

    def test_an_unknown_gate_is_a_defect(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_store(
                root, {"the-build": entry_text(gates="G-9 WAITING")}
            )
            write_registry(root)
            found, section = self.run_check(root)
        self.assertEqual(section["state"], "defective")
        kinds = [
            d["kind"]
            for e in section["entries"]
            for d in e["defects"]
        ]
        self.assertIn("gate-unknown", kinds)

    def test_a_missing_store_is_unverified_never_a_pass(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            found, section = run_dispatch_check(
                root / "dispatch.d", root / "gates.md", root, now=NOW
            )
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(section["state"], "unverified")

    def test_an_unreadable_registry_leaves_the_gates_half_unverified(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_store(root, {"the-build": entry_text()})
            found, section = self.run_check(root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(section["state"], "unverified")
        self.assertIsNotNone(section["registry_problem"])

    def test_a_declared_empty_store_is_sound_at_zero_and_says_so(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_store(root, {})
            write_registry(root)
            found, section = self.run_check(root)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(section["counts"]["entries"], 0)
        self.assertTrue(section["declared_empty"])
        self.assertTrue(
            any("no entries yet" in line for line in found.lines)
        )

    def test_an_undeclared_empty_store_is_drift_not_a_pass(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_store(root, {}, readme=False)
            write_registry(root)
            found, section = self.run_check(root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(section["state"], "defective")


class ScopeTests(unittest.TestCase):
    """The verdict's scope call (design §8.3, settled):
    records cover direction-carrying dispatches only.
    The check therefore demands a quote only where an
    entry claims one — an own-direction record passes
    on its label, and nothing in the check reaches for
    records of dispatches outside the store."""

    def test_an_own_direction_record_passes_on_its_label(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_store(
                root,
                {
                    "own": entry_text(
                        authority="none — main's own direction",
                        quote=None,
                    )
                },
            )
            write_registry(root)
            with mock.patch.object(statusdispatch.resolve, "_gh_json", SOUND_GH):
                found, section = run_dispatch_check(
                    root / "dispatch.d", root / "gates.md", root, now=NOW
                )
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["own_direction"], 1)
        self.assertTrue(
            any("main's own direction" in line for line in found.lines)
        )

    def test_no_quote_is_demanded_where_none_is_claimed(self):
        # The own-direction entry above carries no
        # blockquote and no citation; a missing-quote
        # defect against it would be the check demanding
        # a record's quote outside the record's scope.
        entry = parse_entry(
            "own",
            entry_text(authority="none — main's own direction", quote=None),
        )
        with mock.patch.object(statusdispatch.resolve, "_gh_json", SOUND_GH):
            resolve_entry(entry, Path("/nonexistent-tree"))
        kinds = [d["kind"] for d in entry["defects"]]
        self.assertNotIn("missing-quote", kinds)
        self.assertNotIn("unresolved-quote", kinds)
