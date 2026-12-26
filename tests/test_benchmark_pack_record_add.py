from __future__ import annotations
from benchmarkpackrecordkit import *  # noqa: F401,F403
import argparse
import json
import tempfile
import unittest
from pathlib import Path
from benchmarkpackrecordkit import MODS, PR, _add_args


class AddContract(unittest.TestCase):
    def setUp(self):
        self.results = Path(tempfile.mkdtemp())

    def _rows(self):
        return PR._load(self.results / PR.ROWS_FILE)

    def test_with_pack_row_records(self):
        PR.cmd_add(_add_args(), self.results)
        (row,) = self._rows()
        self.assertEqual(row["kind"], "pack-run")
        self.assertEqual(row["total_tokens"], 120)
        self.assertEqual(row["modifications"], {})

    def test_modifying_configuration_carries_the_load_record(self):
        PR.cmd_add(_add_args(
            configuration="landing-modified", pack_version=2,
            modifications=json.dumps(MODS)), self.results)
        (row,) = self._rows()
        self.assertEqual(row["modifications"], MODS)

    def test_modifying_configuration_without_modifications_refused(self):
        with self.assertRaises(SystemExit):
            PR.cmd_add(_add_args(configuration="landing-modified"),
                       self.results)

    def test_unmodified_with_modifications_refused(self):
        with self.assertRaises(SystemExit):
            PR.cmd_add(_add_args(modifications=json.dumps(MODS)),
                       self.results)

    def test_singles_row_must_name_its_member(self):
        with self.assertRaises(SystemExit):
            PR.cmd_add(_add_args(arm="singles"), self.results)
        PR.cmd_add(_add_args(arm="singles", member="re-save-baseline",
                             graded_scored=4, graded_of=4), self.results)
        self.assertEqual(self._rows()[0]["member"], "re-save-baseline")

    def test_pack_arm_names_no_member(self):
        with self.assertRaises(SystemExit):
            PR.cmd_add(_add_args(member="re-save-baseline"), self.results)

    def test_token_arithmetic_enforced(self):
        with self.assertRaises(SystemExit):
            PR.cmd_add(_add_args(total_tokens=999), self.results)
        with self.assertRaises(SystemExit):
            PR.cmd_add(_add_args(instrument=None), self.results)

    def test_interaction_classes_are_the_eight(self):
        good = [{"class": "configuration-interference",
                 "planted": True, "note": "named"}]
        PR.cmd_add(_add_args(interactions=json.dumps(good)),
                   self.results)
        with self.assertRaises(SystemExit):
            PR.cmd_add(_add_args(interactions=json.dumps(
                [{"class": "some-other-class", "planted": False,
                  "note": "named"}])), self.results)
        self.assertEqual(
            set(PR.INTERACTION_CLASSES),
            {"contradictory-remedies", "vocabulary-collision",
             "output-input-mismatch", "duplicated-work",
             "ordering-interference", "remedy-loops", "context-cost",
             "configuration-interference"})


class DrainContract(unittest.TestCase):
    def setUp(self):
        self.results = Path(tempfile.mkdtemp())

    def _drain_args(self, **overrides) -> argparse.Namespace:
        base = dict(
            subject="landing", subject_kind="pack", pack_version=1,
            configuration="unmodified", modifications=None,
            arm="resident", gameright_version="0.3.2+tree",
            provenance="test", bleed=None, agent_id="a1", model=None,
            input_tokens=1000, output_tokens=50, total_tokens=None,
            steps=1, graded_scored=4, graded_of=4,
            instrument="test-instrument", route="local",
            date="2026-12-15", notes="",
        )
        base.update(overrides)
        return argparse.Namespace(**base)

    def test_pack_drain_records_probe_v1(self):
        PR.cmd_drain(self._drain_args(), self.results)
        (row,) = PR._load(self.results / PR.ROWS_FILE)
        self.assertEqual(row["probe"], "probe-set-v1")
        self.assertEqual(row["kind"], "pack-drain")

    def test_skill_drain_names_config_state_none(self):
        PR.cmd_drain(self._drain_args(
            subject="re-save-baseline", subject_kind="skill",
            pack_version=None, configuration="none"), self.results)
        with self.assertRaises(SystemExit):
            PR.cmd_drain(self._drain_args(
                subject="re-save-baseline", subject_kind="skill",
                pack_version=None, configuration="unmodified"),
                self.results)

    def test_bleed_classes_are_remedy_term_step(self):
        PR.cmd_drain(self._drain_args(bleed=json.dumps(
            [{"class": "term", "note": "the resident skill's word"}])),
            self.results)
        with self.assertRaises(SystemExit):
            PR.cmd_drain(self._drain_args(bleed=json.dumps(
                [{"class": "vibe", "note": "no"}])), self.results)


if __name__ == "__main__":
    unittest.main()
