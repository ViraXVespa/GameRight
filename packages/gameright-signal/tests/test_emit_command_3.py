from __future__ import annotations
from emitcommandkit import *  # noqa: F401,F403
import json
import tempfile
import unittest
from pathlib import Path
from gameright.signal.runtimeadapter import RuntimeAdapter  # noqa: E402
from emitcommandkit import _run


class FlagActTests(unittest.TestCase):
    """The wrapper's flag acts (issue #1693): the stop and
    its clearance, emitted in the act by the surface that
    sees them — the record carries the species, the act
    blocked and the tree, and no field of it can carry the
    notice's text. The adapter's intake derives the two
    events from what the command wrote."""

    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self._tmpdir.name)
        self.logs = self.tmp_path / "logs"
        self.emissions = self.tmp_path / "emissions.jsonl"

    def tearDown(self):
        self._tmpdir.cleanup()

    def emit(self, *args: str) -> tuple[int, str]:
        return _run(["signal", "emit", *args], self.logs)

    def test_the_flag_acts_write_their_form_and_the_adapter_derives_them(self):
        adapter = RuntimeAdapter(emissions_path=str(self.emissions))
        adapter.poll(now=100.0)  # baseline: the file does not stand yet
        code, out = self.emit(
            "flag-stopped", "--worker", "w-9", "--issue", "GameRight#1693",
            "--desk", "GameRight desk",
            "--line", "Seat stopped on a review checkpoint",
            "--species", "review-checkpoint",
            "--act-blocked", "the opening reads",
            "--tree", "seat-1693-flag-signal",
            "--file", str(self.emissions))
        self.assertEqual(code, 0, out)
        code, out = self.emit(
            "flag-cleared", "--worker", "w-9", "--issue", "GameRight#1693",
            "--desk", "GameRight desk",
            "--line", "Cleared on the review pass",
            "--clearance", "review-pass",
            "--file", str(self.emissions))
        self.assertEqual(code, 0, out)

        lines = self.emissions.read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(lines), 2)
        stop = json.loads(lines[0])
        self.assertEqual(stop["act"], "flag-stopped")
        self.assertEqual(stop["flag"], {
            "species": "review-checkpoint",
            "act_blocked": "the opening reads",
            "tree": "seat-1693-flag-signal"})
        self.assertIn("at", stop)
        cleared = json.loads(lines[1])
        self.assertEqual(cleared["act"], "flag-cleared")
        self.assertEqual(cleared["flag"], {"clearance": "review-pass"})

        events = adapter.poll(now=300.0)
        self.assertEqual(
            [e.type for e in events],
            ["worker.flag_stopped", "worker.flag_cleared"])
        self.assertEqual(events[0].worker, "w-9")
        self.assertEqual(events[0].refs["species"], "review-checkpoint")
        self.assertEqual(events[0].refs["act_blocked"], "the opening reads")
        self.assertEqual(events[0].refs["tree"], "seat-1693-flag-signal")
        self.assertEqual(events[0].refs["issue_ref"], "GameRight#1693")
        self.assertEqual(events[1].refs["clearance"], "review-pass")
        self.assertEqual(adapter.intake_errors, 0)

    def test_a_stop_without_its_species_is_refused_and_writes_nothing(self):
        code, out = self.emit(
            "flag-stopped", "--worker", "w-9", "--issue", "GameRight#1693",
            "--line", "Seat stopped on a flag",
            "--act-blocked", "the opening reads", "--tree", "tree-1",
            "--file", str(self.emissions))
        self.assertNotEqual(code, 0)
        self.assertIn("species", out)
        self.assertFalse(self.emissions.exists())

    def test_a_stop_with_a_species_outside_the_pair_is_refused(self):
        code, out = self.emit(
            "flag-stopped", "--worker", "w-9", "--issue", "GameRight#1693",
            "--line", "Seat stopped on a flag", "--species", "mystery",
            "--act-blocked", "the opening reads", "--tree", "tree-1",
            "--file", str(self.emissions))
        self.assertNotEqual(code, 0)
        self.assertIn("review-checkpoint, approval", out)
        self.assertFalse(self.emissions.exists())

    def test_a_stop_without_the_act_or_the_tree_is_refused(self):
        for missing in ("--act-blocked", "--tree"):
            args = [
                "flag-stopped", "--worker", "w-9",
                "--issue", "GameRight#1693",
                "--line", "Seat stopped on a flag",
                "--species", "approval",
                "--act-blocked", "the opening reads",
                "--tree", "tree-1",
                "--file", str(self.emissions)]
            idx = args.index(missing)
            del args[idx:idx + 2]
            code, out = self.emit(*args)
            self.assertNotEqual(code, 0, missing)
            self.assertFalse(self.emissions.exists(), missing)

    def test_a_clearance_outside_the_forms_is_refused(self):
        code, out = self.emit(
            "flag-cleared", "--worker", "w-9", "--issue", "GameRight#1693",
            "--line", "Cleared somehow", "--clearance", "because",
            "--file", str(self.emissions))
        self.assertNotEqual(code, 0)
        self.assertIn("re-seat, review-pass", out)
        self.assertFalse(self.emissions.exists())

    def test_a_clearance_carries_the_given_word_record(self):
        # GR #2277: where the owner's word was given,
        # the clearance records it beside its form —
        # the authority it answers to, not a form.
        code, out = self.emit(
            "flag-cleared", "--worker", "w-9", "--issue", "GameRight#1693",
            "--desk", "GameRight desk",
            "--line", "Cleared on the owner's word, re-seated",
            "--clearance", "re-seat", "--owner-word", "given",
            "--file", str(self.emissions))
        self.assertEqual(code, 0, out)
        cleared = json.loads(
            self.emissions.read_text(encoding="utf-8").splitlines()[0])
        self.assertEqual(cleared["flag"], {
            "clearance": "re-seat", "owner_word": "given"})

    def test_a_word_record_beyond_the_given_fact_is_refused(self):
        code, out = self.emit(
            "flag-cleared", "--worker", "w-9", "--issue", "GameRight#1693",
            "--line", "Cleared somehow", "--clearance", "re-seat",
            "--owner-word", "the word itself",
            "--file", str(self.emissions))
        self.assertNotEqual(code, 0)
        self.assertFalse(self.emissions.exists())


if __name__ == "__main__":
    unittest.main()
