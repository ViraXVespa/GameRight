from __future__ import annotations
from benchmarkpackrecordkit import *  # noqa: F401,F403
import unittest
from benchmarkpackrecordkit import MEMBERS, PR, _run_row


class CompareRows(unittest.TestCase):
    def _rows(self, pack_total=400, singles_total=100):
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
        # pack 400 against a sum of 4 x 100: additivity on tokens.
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
