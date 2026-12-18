"""The release act over the fixture board (issue #681).

The claim act's other half, on the harness
test_statusclaim builds: the release posts the block
the ledger parses, ends only its own agent's hold, and
removes the labels only when no live claim remains.
"""
from __future__ import annotations

import unittest

from test_statusclaim import (
    ME,
    OTHER,
    ROW_BODY,
    ClaimCase,
    claim_comment,
)


class ReleaseAct(ClaimCase):
    def test_the_happy_path_releases_and_unlabels(self):
        self.board.add_issue(14, body=ROW_BODY,
                             comments=[claim_comment(ME)],
                             labels=["claimed", "active"])
        run = self.act(14, release=True)
        self.assertEqual(run.status, "PASS")
        self.assertNotIn("claimed", self.labels(14))
        self.assertNotIn("active", self.labels(14))
        self.assertEqual(self.entry(14)["verdict"], "released")

    def test_a_release_naming_another_agent_refuses(self):
        self.board.add_issue(15, body=ROW_BODY,
                             comments=[claim_comment(OTHER)],
                             labels=["claimed"])
        run = self.act(15, release=True)
        self.assertEqual(run.fields["error"], "not-the-holder")
        self.assertEqual(len(self.comments(15)), 1)

    def test_an_already_released_hold_completes(self):
        released = {"body": f"/release\nAgent: {ME}\n"
                            "Date: 2026-01-16\n",
                    "createdAt": "2026-01-16T11:00:00Z"}
        self.board.add_issue(16, body=ROW_BODY,
                             comments=[claim_comment(ME), released],
                             labels=["claimed", "active"])
        run = self.act(16, release=True)
        self.assertEqual(run.status, "PASS")
        self.assertEqual(len(self.comments(16)), 2)
        self.assertNotIn("claimed", self.labels(16))
        self.assertNotIn("active", self.labels(16))

    def test_a_lapsed_claim_refuses_as_nothing_to_release(self):
        old = claim_comment(ME, at="2026-01-10T10:00:00Z",
                            date="2026-01-10")
        self.board.add_issue(17, body=ROW_BODY, comments=[old])
        run = self.act(17, release=True)
        self.assertEqual(run.fields["error"], "already-lapsed")

    def test_the_label_stays_while_another_holder_stands(self):
        alpha = claim_comment("alpha-desk",
                              at="2026-01-16T09:00:00Z")
        beta = claim_comment(ME, at="2026-01-16T10:00:00Z")
        self.board.add_issue(18, body=ROW_BODY,
                             comments=[alpha, beta],
                             labels=["claimed", "active"])
        run = self.act(18, release=True)
        self.assertEqual(run.status, "PASS")
        self.assertIn("claimed", self.labels(18))
        self.assertIn("active", self.labels(18))
        self.assertTrue(any("stays" in line for line in run.lines))


if __name__ == "__main__":
    unittest.main()
