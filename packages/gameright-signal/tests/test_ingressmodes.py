"""Per-agent ingress modes (issue #1389): the declaration
as the deployment's configuration carries it, in both
standing forms, and the defaults an undeclared agent
stands under."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal.ingressmodes import (  # noqa: E402
    DECLARATION, DEFAULT_STALL_AFTER, REPORTED_ONLY, SUBSTRATE,
    load_ingress_modes, modes_from_config, reported_desks,
    stall_after_by_desk,
)


class DeclarationForms(unittest.TestCase):
    def test_the_record_form_reads_whole(self):
        modes = modes_from_config({"ingress_modes": {
            "grok": {"mode": "reported-only", "desk": "Grok",
                     "declaration": DECLARATION, "stall_after": 900},
        }})
        mode = modes["grok"]
        self.assertTrue(mode.reported_only)
        self.assertEqual(mode.desk, "Grok")
        self.assertEqual(mode.declaration, DECLARATION)
        self.assertEqual(mode.stall_after, 900.0)

    def test_the_bare_form_carries_the_declaration_and_default(self):
        modes = modes_from_config(
            {"ingress_modes": {"grok": "reported-only"}})
        mode = modes["grok"]
        self.assertTrue(mode.reported_only)
        self.assertEqual(mode.declaration, DECLARATION)
        self.assertEqual(mode.stall_after, DEFAULT_STALL_AFTER)
        # No desk named: the declaration covers no desk —
        # a desk is never guessed.
        self.assertEqual(reported_desks(modes), set())

    def test_an_absent_record_declares_nothing(self):
        self.assertEqual(modes_from_config({}), {})
        self.assertEqual(modes_from_config({"ingress_modes": {}}), {})

    def test_a_mode_outside_the_vocabulary_is_no_declaration(self):
        modes = modes_from_config(
            {"ingress_modes": {"grok": "telepathic"}})
        self.assertEqual(modes, {})

    def test_the_substrate_mode_stands_explicit(self):
        modes = modes_from_config(
            {"ingress_modes": {"gameright": "substrate"}})
        self.assertEqual(modes["gameright"].mode, SUBSTRATE)
        self.assertFalse(modes["gameright"].reported_only)
        self.assertEqual(reported_desks(modes), set())

    def test_the_desk_sets_the_comparisons_read(self):
        modes = modes_from_config({"ingress_modes": {
            "grok": {"mode": "reported-only", "desk": "Grok",
                     "stall_after": 7200},
            "gameright": "substrate",
        }})
        self.assertEqual(reported_desks(modes), {"Grok"})
        self.assertEqual(stall_after_by_desk(modes), {"Grok": 7200.0})

    def test_a_deployment_directory_reads_its_own_record(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = {"ingress_modes": {
                "grok": {"mode": "reported-only", "desk": "Grok"}}}
            (Path(tmp) / "deployment.json").write_text(
                json.dumps(config), encoding="utf-8")
            modes = load_ingress_modes(tmp)
        self.assertEqual(reported_desks(modes), {"Grok"})

    def test_a_missing_deployment_declares_nothing(self):
        self.assertEqual(load_ingress_modes("/nonexistent-dir"), {})


if __name__ == "__main__":
    unittest.main()
