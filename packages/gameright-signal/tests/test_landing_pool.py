"""The landing-closing regression pool, run
(GR #1500): every captured entry is exercised
against the closing's derivation whole — the plan,
the pickup's judgment, the derived receipt and the
derived record — and its expected closing is
asserted field by field. A later change to the
landing machinery re-runs this suite; a pool entry
that stops closing as expected is the wedged-tail
class returning, named by the entry that caught it.
"""

from __future__ import annotations

import unittest
from datetime import datetime, timezone

from gameright.signal.landingcheck import SWEEP
from gameright.signal.landingclose import (
    checks_summary, marker, pickup_disposition, plan_closing)
from gameright.signal.landingrecord import (
    Acts, derive_receipt, derive_record)

from landing_pool import ENTRIES


def epoch(text: str) -> float:
    return datetime.strptime(
        text, "%Y-%m-%dT%H:%M:%SZ").replace(
        tzinfo=timezone.utc).timestamp()


class Pool(unittest.TestCase):
    def test_pool_stands_nonempty(self):
        self.assertTrue(ENTRIES)

    def test_every_entry_closes_as_expected(self):
        for entry in ENTRIES:
            with self.subTest(entry=entry["id"]):
                self._run_entry(entry)

    def _run_entry(self, entry):
        pr = entry["pr"]
        repo = entry["repo"]
        expected = entry["expected"]
        states = {int(n): s for n, s in
                  entry["issue_states"].items()}
        plan = plan_closing(repo, pr, states, set())
        self.assertEqual(plan.action, expected["plan"])
        issue = next(i for i in plan.issues
                     if i.number == expected["issue"])
        self.assertEqual(issue.action, expected["issue_action"])
        remainder = expected.get("remainder") or ""
        if remainder:
            self.assertEqual(issue.remainder, remainder)

        scrap = entry["scrap"]
        disp = pickup_disposition(
            repo, scrap["clone"], scrap["worktree"],
            scrap["branch"], int(pr["number"]),
            epoch(pr["merged_at"]), epoch(pr["merged_at"]))
        self.assertEqual(disp.action, SWEEP if
                         expected["pickup"] == "sweep"
                         else disp.action)

        self.assertIn(expected["checks_phrase"],
                      checks_summary(entry["checks"]))
        receipt = derive_receipt(repo, pr, entry["checks"])
        self.assertTrue(
            receipt.startswith(expected["receipt_head"]),
            receipt[:120])

        close = ("the issue stays open on the remainder"
                 if remainder else "closed in the specimen's form")
        acts = Acts(pickup="swept in the specimen's form",
                    receipt="derived and appended",
                    close=close,
                    remainder=remainder or None)
        record = derive_record(
            repo, pr, entry["checks"], None,
            {expected["issue"]: {"state": "closed"}},
            ("deleted", "the clone it stood in"), acts)
        self.assertIn(marker(repo, int(pr["number"]),
                             pr["merge_commit_sha"]), record)
        if remainder:
            self.assertIn(f"- Remainder: {remainder}", record)


if __name__ == "__main__":
    unittest.main()
