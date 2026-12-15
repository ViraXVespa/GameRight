"""The pack recorder's contract (benchmarks/runner/packrecord.py).

The pack programme's rows denominate their configuration from
the product's load record, name the member a singles-arm row
measures, and carry the widened schema's graded truth,
steering, stops and interaction classes. These tests pin the
accept/refuse matrix of `add` and `drain`, the conjunction
denomination `compare` prints (medians at n>=3, the sum over
the pack's members, a missing member named rather than a
relation stated), the render, and the fixed probe set v1 —
its ground truth derived from its own CSV. The recorder is
driven as a module with its results path redirected to a temp
directory; the real results record is never touched.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACKRECORD_PY = ROOT / "benchmarks" / "runner" / "packrecord.py"


def _load_module():
    spec = importlib.util.spec_from_file_location(
        "benchmark_packrecord", PACKRECORD_PY)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


PR = _load_module()
MEMBERS = ["write-changelog-entry", "re-save-baseline",
           "read-roadmap-staleness", "run-landing-check",
           "verify-and-merge"]
MODS = {"write-changelog-entry": ["step 4 replaced"],
        "re-save-baseline": ["step 6 disabled"]}


def _add_args(**overrides) -> argparse.Namespace:
    base = dict(
        pack="landing", pack_version=1, fixture="landing-composite",
        arm="with-pack", member=None, configuration="unmodified",
        modifications=None, completion="complete",
        gameright_version="0.3.2+tree", provenance="test",
        tool_calls=10, reads=1, steering=0, stops=0,
        downstream=None, interactions=None, agent_id="a1",
        model=None, input_tokens=100, output_tokens=20,
        total_tokens=None, steps=5, graded_scored=18, graded_of=18,
        instrument="test-instrument", route="local", date="2026-12-15",
        notes="",
    )
    base.update(overrides)
    return argparse.Namespace(**base)


def _run_row(member=None, arm="singles", total=100, steps=5,
             scored=3, of=3, stops=0, configuration="unmodified",
             mods=None):
    return {
        "kind": "pack-run", "pack": "landing", "pack_version": 1,
        "fixture": "landing-composite", "arm": arm, "member": member,
        "configuration": configuration,
        "modifications": mods or {},
        "input_tokens": total - 10, "output_tokens": 10,
        "total_tokens": total, "steps": steps,
        "completion": "complete", "graded_scored": scored,
        "graded_of": of, "stops": stops, "steering": 0,
    }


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


class CompareDenomination(unittest.TestCase):
    def _rows(self, pack_total=500, singles_total=100):
        rows = []
        for _ in range(3):
            rows.append(_run_row(arm="with-pack", total=pack_total,
                                 scored=18, of=18))
            rows.append(_run_row(arm="without-pack", total=900,
                                 scored=15, of=18))
            for member in MEMBERS:
                of = 4 if member == "re-save-baseline" else 3
                rows.append(_run_row(member=member,
                                     total=singles_total, scored=of,
                                     of=of))
        return rows

    def test_sum_and_relation_per_dimension(self):
        text = PR.compare_rows(self._rows(), "landing",
                               "landing-composite", "unmodified",
                               MEMBERS)
        # pack 500 against a sum of 5 x 100: additivity on tokens.
        self.assertIn("additivity", text)
        self.assertIn("sum of singles", text)

    def test_interference_named_when_pack_is_worse(self):
        text = PR.compare_rows(self._rows(pack_total=800), "landing",
                               "landing-composite", "unmodified",
                               MEMBERS)
        self.assertIn("interference (worse than the sum)", text)

    def test_missing_member_makes_the_sum_incomplete(self):
        rows = [r for r in self._rows()
                if r.get("member") != "verify-and-merge"]
        text = PR.compare_rows(rows, "landing", "landing-composite",
                               "unmodified", MEMBERS)
        self.assertIn("incomplete", text)
        self.assertIn("verify-and-merge", text)
        self.assertNotIn("interference", text)

    def test_below_n3_states_no_figure(self):
        rows = self._rows()[:4]
        text = PR.compare_rows(rows, "landing", "landing-composite",
                               "unmodified", MEMBERS)
        self.assertIn("below n=3", text)


class RenderAndProbe(unittest.TestCase):
    def test_render_lists_the_pack(self):
        rows = [_run_row(arm="with-pack", total=500, scored=18, of=18)]
        text = PR.render_summary(rows)
        self.assertIn("## Pack: landing", text)
        self.assertIn("Do not edit by hand", text)

    def test_probe_ground_truth_derives_from_its_csv(self):
        self.assertEqual(
            PR.probe_ground_truth(PR.PROBE_SET_V1["csv"]),
            PR.PROBE_SET_V1["ground_truth"])
        self.assertEqual(PR.PROBE_SET_V1["ground_truth"],
                         ["5", "2045", "Grebe 610", "6"])
        lines = PR.PROBE_SET_V1["csv"].strip().splitlines()
        self.assertEqual(len(lines), 15)  # header + 14 rows


if __name__ == "__main__":
    unittest.main()
