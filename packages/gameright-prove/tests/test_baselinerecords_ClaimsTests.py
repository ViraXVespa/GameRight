import json
import tempfile
import unittest
from pathlib import Path
from gameright.prove import baselinerecords
from test_baselinerecords_FoldTests import CAP, bank, record, write


def claim(root, rel, kind, entry, key):
    """Write one claim — the decision with no "after" —
    under its own filename; returns the claim dict."""
    rec = {"baseline": rel, "kind": kind, "key": key, "entry": entry}
    record(root, rel, rec)
    return rec


def raised_entry(to, frm=100):
    return {
        "path": "src/a.py",
        "bytes": to,
        "raises": [{"from": frm, "to": to, "reason": "g", "issue": "#1"}],
    }


class ClaimsTests(unittest.TestCase):
    """Issue #2027's claim form: a save in-branch carries
    the bank's decisions unchained, and the landing act
    chains them. The grammar, the identity, the fold's
    application, and the chaining act, each at the
    records level."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name) / "tree"
        self.root.mkdir()
        self.first = bank(
            self.root, CAP,
            {"path": "src/a.py", "bytes": 100},
            {"path": "src/a.py"},
        )
        self.head = baselinerecords.record_digest(self.first)

    def _folder_files(self):
        folder = self.root / baselinerecords.records_dir_rel(CAP, self.root)
        return sorted(path.name for path in folder.glob("*.json"))

    def test_a_claim_applies_over_the_chain_and_names_no_head(self):
        claim(
            self.root, CAP, "raise", raised_entry(150), {"path": "src/a.py"}
        )
        payload, heads, problem = baselinerecords.fold_baseline(
            self.root, CAP
        )
        self.assertEqual(problem, "")
        self.assertEqual(payload[0]["bytes"], 150)
        # The head is still the chain's bank: a claim is
        # not a link, and no read chains it.
        self.assertEqual(heads[("path", "src/a.py")], self.head)

    def test_the_greatest_claim_stands_when_two_claims_stand(self):
        claim(
            self.root, CAP, "raise", raised_entry(150), {"path": "src/a.py"}
        )
        claim(
            self.root, CAP, "raise", raised_entry(170), {"path": "src/a.py"}
        )
        payload, _heads, problem = baselinerecords.fold_baseline(
            self.root, CAP
        )
        self.assertEqual(problem, "")
        self.assertEqual(payload[0]["bytes"], 170)

    def test_a_discharge_claim_removes_the_entry(self):
        claim(self.root, CAP, "remove", None, {"path": "src/a.py"})
        payload, _heads, problem = baselinerecords.fold_baseline(
            self.root, CAP
        )
        self.assertEqual(problem, "")
        self.assertEqual(payload, [])

    def test_a_discharge_against_a_standing_claim_refuses(self):
        claim(
            self.root, CAP, "raise", raised_entry(150), {"path": "src/a.py"}
        )
        claim(self.root, CAP, "remove", None, {"path": "src/a.py"})
        payload, _heads, problem = baselinerecords.fold_baseline(
            self.root, CAP
        )
        self.assertIsNone(payload)
        self.assertIn("genuine conflict", problem)

    def test_a_resolve_cannot_stand_as_a_claim(self):
        claim(
            self.root, CAP, "resolve", raised_entry(150), {"path": "src/a.py"}
        )
        _payload, _heads, problem = baselinerecords.fold_baseline(
            self.root, CAP
        )
        self.assertIn("resolve", problem)
        self.assertIn("claim", problem)

    def test_append_claims_writes_unchained_decisions_once(self):
        payload = [raised_entry(150), {"path": "src/b.py", "bytes": 40}]
        written, problem = baselinerecords.append_claims(
            self.root, CAP, payload
        )
        self.assertEqual(problem, "")
        self.assertEqual(len(written), 2)
        claims, problem = baselinerecords.claims_standing(self.root, CAP)
        self.assertEqual(problem, "")
        self.assertEqual(len(claims), 2)
        for _filename, standing in claims:
            self.assertNotIn("after", standing)
        # The same payload claimed again records nothing:
        # the claims standing are the branch's decisions.
        written, problem = baselinerecords.append_claims(
            self.root, CAP, payload
        )
        self.assertEqual((written, problem), ([], ""))

    def test_the_same_decision_claimed_twice_is_the_same_file(self):
        rec = {
            "baseline": CAP,
            "kind": "raise",
            "key": {"path": "src/a.py"},
            "entry": raised_entry(150),
        }
        self.assertEqual(
            baselinerecords.record_filename(rec),
            baselinerecords.record_filename(dict(rec)),
        )
        self.assertTrue(baselinerecords.is_claim(rec))
        self.assertFalse(baselinerecords.is_claim({**rec, "after": []}))

    def test_chain_claims_chains_serially_and_removes_the_claims(self):
        claim(
            self.root, CAP, "raise", raised_entry(150), {"path": "src/a.py"}
        )
        claim(
            self.root, CAP, "raise", raised_entry(170), {"path": "src/a.py"}
        )
        written, problem = baselinerecords.chain_claims(self.root, CAP)
        self.assertEqual(problem, "")
        self.assertEqual(len(written), 2)
        claims, problem = baselinerecords.claims_standing(self.root, CAP)
        self.assertEqual((claims, problem), ([], ""))
        payload, heads, problem = baselinerecords.fold_baseline(
            self.root, CAP
        )
        self.assertEqual(problem, "")
        self.assertEqual(payload[0]["bytes"], 170)
        folder = self.root / baselinerecords.records_dir_rel(CAP, self.root)
        chained = {
            baselinerecords.record_digest(
                json.loads(path.read_text(encoding="utf-8"))
            ): json.loads(path.read_text(encoding="utf-8"))
            for path in folder.glob("*.json")
        }
        top = chained[heads[("path", "src/a.py")]]
        self.assertEqual(top["entry"]["bytes"], 170)
        below = chained[top["after"][0]]
        self.assertEqual(below["entry"]["bytes"], 150)
        self.assertEqual(below["after"], [self.head])

    def test_chain_claims_refuses_a_conflict_and_writes_nothing(self):
        claim(
            self.root, CAP, "raise", raised_entry(150), {"path": "src/a.py"}
        )
        claim(self.root, CAP, "remove", None, {"path": "src/a.py"})
        before = self._folder_files()
        written, problem = baselinerecords.chain_claims(self.root, CAP)
        self.assertEqual(written, [])
        self.assertIn("genuine conflict", problem)
        self.assertEqual(self._folder_files(), before)

    def test_chain_claims_over_a_forked_chain_leaves_the_claims(self):
        # A chain earlier forms forked: the cure is the
        # derivation's, and the chaining act leaves the
        # entry's claims standing for it, chaining nothing.
        for to in (150, 170):
            record(
                self.root,
                CAP,
                {
                    "baseline": CAP,
                    "kind": "raise",
                    "key": {"path": "src/a.py"},
                    "after": [self.head],
                    "entry": raised_entry(to),
                },
            )
        claim(
            self.root, CAP, "raise", raised_entry(190), {"path": "src/a.py"}
        )
        written, problem = baselinerecords.chain_claims(self.root, CAP)
        self.assertEqual((written, problem), ([], ""))
        claims, problem = baselinerecords.claims_standing(self.root, CAP)
        self.assertEqual(problem, "")
        self.assertEqual(len(claims), 1)


if __name__ == "__main__":
    unittest.main()
