from __future__ import annotations
from emitcommandkit import *  # noqa: F401,F403
import json
import tempfile
import unittest
from pathlib import Path
from emitcommandkit import CarriageFixture, _run


class FlagActTests(CarriageFixture, unittest.TestCase):
    """The wrapper's flag acts (issue #1693): the stop and
    its clearance, emitted in the act by the surface that
    sees them — the record carries the species, the act
    blocked and the tree, and no field of it can carry the
    notice's text. The wrapper derives the two events in
    the act and publishes them through the serve route
    (GR #2820); the specimen serve's capture is the
    derivation's output, read here."""

    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self._tmpdir.name)
        self.logs = self.tmp_path / "logs"
        self.stand_carriage(self.tmp_path)

    def tearDown(self):
        self.drop_carriage()
        self._tmpdir.cleanup()

    def emit(self, *args: str) -> tuple[int, str]:
        return _run(["signal", "emit", *args], self.logs)

    def test_the_flag_acts_publish_their_form_through_the_carriage(self):
        code, out = self.emit(
            "flag-stopped", "--worker", "w-9", "--issue", "GameRight#1693",
            "--desk", "GameRight desk",
            "--line", "Seat stopped on a review checkpoint",
            "--species", "review-checkpoint",
            "--act-blocked", "the opening reads",
            "--tree", "seat-1693-flag-signal")
        self.assertEqual(code, 0, out)
        code, out = self.emit(
            "flag-cleared", "--worker", "w-9", "--issue", "GameRight#1693",
            "--desk", "GameRight desk",
            "--line", "Cleared on the review pass",
            "--clearance", "review-pass")
        self.assertEqual(code, 0, out)

        self.assertEqual(len(self.captured), 2)
        stop, cleared = self.captured
        self.assertEqual(
            [stop["type"], cleared["type"]],
            ["worker.flag_stopped", "worker.flag_cleared"])
        self.assertEqual(stop["worker"], "w-9")
        self.assertEqual(stop["refs"]["species"], "review-checkpoint")
        self.assertEqual(stop["refs"]["act_blocked"], "the opening reads")
        self.assertEqual(stop["refs"]["tree"], "seat-1693-flag-signal")
        self.assertEqual(stop["refs"]["issue_ref"], "GameRight#1693")
        self.assertEqual(cleared["refs"]["clearance"], "review-pass")

    def test_a_stop_without_its_species_is_refused_and_writes_nothing(self):
        code, out = self.emit(
            "flag-stopped", "--worker", "w-9", "--issue", "GameRight#1693",
            "--line", "Seat stopped on a flag",
            "--act-blocked", "the opening reads", "--tree", "tree-1")
        self.assertNotEqual(code, 0)
        self.assertIn("species", out)
        self.assertEqual(self.captured, [])

    def test_a_stop_with_a_species_outside_the_pair_is_refused(self):
        code, out = self.emit(
            "flag-stopped", "--worker", "w-9", "--issue", "GameRight#1693",
            "--line", "Seat stopped on a flag", "--species", "mystery",
            "--act-blocked", "the opening reads", "--tree", "tree-1")
        self.assertNotEqual(code, 0)
        self.assertIn("review-checkpoint, approval", out)
        self.assertEqual(self.captured, [])

    def test_a_stop_without_the_act_or_the_tree_is_refused(self):
        for missing in ("--act-blocked", "--tree"):
            args = [
                "flag-stopped", "--worker", "w-9",
                "--issue", "GameRight#1693",
                "--line", "Seat stopped on a flag",
                "--species", "approval",
                "--act-blocked", "the opening reads",
                "--tree", "tree-1"]
            idx = args.index(missing)
            del args[idx:idx + 2]
            code, out = self.emit(*args)
            self.assertNotEqual(code, 0, missing)
            self.assertEqual(self.captured, [], missing)

    def test_a_clearance_outside_the_forms_is_refused(self):
        code, out = self.emit(
            "flag-cleared", "--worker", "w-9", "--issue", "GameRight#1693",
            "--line", "Cleared somehow", "--clearance", "because")
        self.assertNotEqual(code, 0)
        self.assertIn("re-seat, review-pass", out)
        self.assertEqual(self.captured, [])

    def test_a_clearance_carries_the_given_word_record(self):
        # GR #2277: where the owner's word was given,
        # the clearance records it beside its form —
        # the authority it answers to, not a form.
        code, out = self.emit(
            "flag-cleared", "--worker", "w-9", "--issue", "GameRight#1693",
            "--desk", "GameRight desk",
            "--line", "Cleared on the owner's word, re-seated",
            "--clearance", "re-seat", "--owner-word", "given")
        self.assertEqual(code, 0, out)
        self.assertEqual(len(self.captured), 1)
        self.assertEqual(self.captured[0]["refs"]["clearance"], "re-seat")
        self.assertEqual(self.captured[0]["refs"]["owner_word"], "given")

    def test_a_word_record_beyond_the_given_fact_is_refused(self):
        code, out = self.emit(
            "flag-cleared", "--worker", "w-9", "--issue", "GameRight#1693",
            "--line", "Cleared somehow", "--clearance", "re-seat",
            "--owner-word", "the word itself")
        self.assertNotEqual(code, 0)
        self.assertEqual(self.captured, [])


if __name__ == "__main__":
    unittest.main()
