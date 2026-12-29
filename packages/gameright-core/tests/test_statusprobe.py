import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.core.statusprobe import judge, records
from gameright.core.statusprobe.run import probe as probe_handler


P1 = records.probe_by_id("P1")
P2 = records.probe_by_id("P2")
P3 = records.probe_by_id("P3")
P4 = records.probe_by_id("P4")
P5 = records.probe_by_id("P5")
AT = "2026-12-28T23:00:00Z"
DD = "ViraXVespa/DepthDriver"
GR = "ViraXVespa/GameRight"


def claims_section(entry):
    repos = [] if entry is None else [
        {"repo": DD, "verdict": "read", "issues": [entry]}
    ]
    return {"state": "clean", "repos": repos, "counts": {}}


class SetAndLedgerTests(unittest.TestCase):
    def test_the_set_stands_named_in_the_five_part_form(self):
        ids = [probe["id"] for probe in records.PROBES]
        self.assertEqual(ids, ["P1", "P2", "P3", "P4", "P5", "P5b"])
        for probe in records.PROBES:
            for part in (
                "injection", "known_answer", "readbacks",
                "tolerance", "cleanup",
            ):
                self.assertTrue(probe[part], (probe["id"], part))
        runnable = [p["id"] for p in records.PROBES if p["runnable"]]
        self.assertEqual(runnable, ["P1", "P2", "P3", "P4", "P5"])
        self.assertTrue(records.probe_by_id("P5b")["remainder"])

    def test_ledger_round_trip_and_foreign_refusal(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "ledger.json"
            ledger, problem = records.load_ledger(path)
            self.assertEqual(problem, "")
            self.assertTrue(ledger["probes"])
            self.assertEqual(records.save_ledger(path, ledger), "")
            again, problem = records.load_ledger(path)
            self.assertEqual(problem, "")
            self.assertEqual(again["runs"], [])
            path.write_text('{"kind": "other"}', encoding="utf-8")
            ledger, problem = records.load_ledger(path)
            self.assertIsNone(ledger)
            self.assertIn("not a", problem)

    def test_ledger_act_writes_records_before_any_injection(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "ledger.json"
            ctx = SimpleNamespace(
                args=SimpleNamespace(ledger=str(path), run=False),
                out=[],
            )
            status, fields = probe_handler(ctx)
            self.assertEqual(status, "PASS")
            self.assertEqual(fields["probes"], 6)
            written = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(written["runs"], [])
            self.assertEqual(written["divergences"], [])
            self.assertTrue(
                any(
                    "P5b" in line and "remainder" in line
                    for line in ctx.out
                )
            )


class JudgeTests(unittest.TestCase):
    def test_claim_live_and_released_reads(self):
        live = {
            "issue": 7, "verdict": "held", "malformed": [],
            "claims": [{"agent": "probe-963", "state": "standing"}],
        }
        state, div = judge.judge_claim_live(
            P1, claims_section(live), DD, 7, "probe-963", AT
        )
        self.assertEqual(state, "pass")
        self.assertIsNone(div)
        state, div = judge.judge_claim_released(
            P1, claims_section(live), DD, 7, "probe-963", AT
        )
        self.assertEqual(state, "divergence")
        self.assertEqual(div["hop"], "C1a")
        released = {
            "issue": 7, "verdict": "released", "malformed": [],
            "claims": [{"agent": "probe-963", "state": "released"}],
        }
        state, _div = judge.judge_claim_released(
            P1, claims_section(released), DD, 7, "probe-963", AT
        )
        self.assertEqual(state, "pass")
        state, _ = judge.judge_claim_live(P1, None, DD, 7, "probe-963", AT)
        self.assertEqual(state, "invalid")

    def test_domain_claims_read(self):
        claims = [
            {"repo": "GameRight", "issue": 9, "agent": "gr-963-probe",
             "desk": "GameRight"},
            {"repo": "GameRight", "issue": 10, "agent": "other",
             "desk": "GameRight"},
        ]
        span = {"standing_claims": 2}
        state, _ = judge.judge_domain_claims(
            P2, claims, span, GR, 9, "gr-963-probe", True, AT
        )
        self.assertEqual(state, "pass")
        state, div = judge.judge_domain_claims(
            P2, claims, span, GR, 9, "gr-963-probe", False, AT
        )
        self.assertEqual(state, "divergence")
        self.assertEqual(div["probe"], "P2")
        state, _ = judge.judge_domain_claims(
            P2, None, None, GR, 9, "gr-963-probe", True, AT
        )
        self.assertEqual(state, "invalid")

    def test_packet_issue_read(self):
        section = {
            "read": "ok",
            "issues": {
                "new": [{"number": 9}], "new_count": 1,
                "closed_count": 0, "remaining_open": 41,
            },
        }
        state, _div, remaining = judge.judge_packet_issue(
            P3, section, GR, 9, 40, AT
        )
        self.assertEqual(state, "pass")
        self.assertEqual(remaining, 41)
        state, div, _ = judge.judge_packet_issue(P3, section, GR, 12, 40, AT)
        self.assertEqual(state, "divergence")
        self.assertEqual(div["hop"], "C2")
        state, _, _ = judge.judge_packet_issue(P3, None, GR, 9, 40, AT)
        self.assertEqual(state, "invalid")

    def test_report_composition_exact_and_the_2587_shape(self):
        packet = {"repos": [{
            "repo": DD,
            "issues": {
                "new_count": 1, "closed_count": 0, "remaining_open": 182,
            },
            "prs": {"merged_count": 0},
        }]}
        display = {DD: "DepthDriver"}
        good = (
            "-- DepthDriver --\nNew Issue - 1\nIssues Closed - 0\n"
            "Remaining Issues - 182\nPRs Merged - 0\n"
        )
        state, _ = judge.judge_report(P4, packet, good, display, AT)
        self.assertEqual(state, "pass")
        # DD #2587's shape: the packet's new figure lost in composition.
        bad = good.replace("New Issue - 1", "New Issue - 0")
        state, div = judge.judge_report(P4, packet, bad, display, AT)
        self.assertEqual(state, "divergence")
        self.assertEqual(div["hop"], "C3")
        self.assertIn("'new': 1", div["injected"])
        self.assertIn("'new': 0", div["actual"])

    def test_verify_agreement_and_refusal(self):
        state, _ = judge.judge_verify(
            P5, {"state": "green"}, {"state": "green"}, AT
        )
        self.assertEqual(state, "pass")
        state, div = judge.judge_verify(
            P5, {"state": "green"}, {"state": "red"}, AT
        )
        self.assertEqual(state, "divergence")
        self.assertEqual(div["hop"], "C4")
        state, _ = judge.judge_verify(
            P5, {"state": "refused"}, {"state": "green"}, AT
        )
        self.assertEqual(state, "invalid")
        # The merged head's two vocabularies: the serve
        # form's green with its merged flag, the file
        # form's landing verdict — one truth, agreed.
        state, _ = judge.judge_verify(
            P5, {"state": "green", "merged": "True"},
            {"state": "landed"}, AT,
        )
        self.assertEqual(state, "pass")
        state, div = judge.judge_verify(
            P5, {"state": "red", "merged": "False"},
            {"state": "landed"}, AT,
        )
        self.assertEqual(state, "divergence")


if __name__ == "__main__":
    unittest.main()
