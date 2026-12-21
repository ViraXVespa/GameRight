"""The settled-green wake's holder judgment (ciwake,
GR #1538): the claims record's reading — who holds the
work a PR carries, judged pure over the PR's record and
its issues' comment texts."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal import ciwake


def claim(agent, row="none — door:signal", date="2026-12-20"):
    return f"/claim\nAgent: {agent}\nRow: {row}\nDate: {date}"


def release(agent, date="2026-12-20"):
    return f"/release\nAgent: {agent}\nDate: {date}"


class StandingAgentTest(unittest.TestCase):
    """One issue's texts, in board order: the claim
    grammar's standing holder."""

    def test_no_claim_stands(self):
        self.assertEqual(ciwake.standing_agent([]), "")
        self.assertEqual(ciwake.standing_agent(["a note", "another"]), "")

    def test_a_claim_stands(self):
        self.assertEqual(
            ciwake.standing_agent(["a note", claim("a seat")]), "a seat")

    def test_the_holders_own_release_ends_the_hold(self):
        texts = [claim("a seat"), "progress", release("a seat")]
        self.assertEqual(ciwake.standing_agent(texts), "")

    def test_another_agents_release_ends_nothing(self):
        texts = [claim("a seat"), release("another seat")]
        self.assertEqual(ciwake.standing_agent(texts), "a seat")

    def test_a_reclaim_after_release_stands_again(self):
        texts = [claim("a seat"), release("a seat"), claim("a seat")]
        self.assertEqual(ciwake.standing_agent(texts), "a seat")

    def test_the_earliest_standing_claim_holds_a_collision(self):
        # Two live claims are the ledger's collision; §3's
        # first claim wins, and the wake addresses it.
        texts = [claim("first seat"), claim("second seat")]
        self.assertEqual(ciwake.standing_agent(texts), "first seat")

    def test_a_released_first_claim_leaves_the_second_standing(self):
        texts = [claim("first seat"), claim("second seat"),
                 release("first seat")]
        self.assertEqual(ciwake.standing_agent(texts), "second seat")

    def test_a_claim_block_naming_no_agent_names_no_holder(self):
        self.assertEqual(
            ciwake.standing_agent(["/claim\nRow: none — door:signal"]), "")

    def test_prose_mentioning_a_claim_is_not_a_claim(self):
        self.assertEqual(
            ciwake.standing_agent(["I will /claim this later"]), "")


class ResolveHolderTest(unittest.TestCase):
    """A PR's holding: its record's candidate readings,
    each candidate's standing claim."""

    def pr(self, body="", title="A fixture PR", number=11):
        return {"number": number, "title": title, "body": body}

    def test_the_refs_lines_issue_and_its_holder(self):
        pr = self.pr(body="The work.\n\nRefs #30")
        holding = ciwake.resolve_holder(pr, {30: [claim("a seat")]})
        self.assertEqual(holding, {"holder": "a seat", "issue": 30})

    def test_an_unheld_refs_issue_resolves_no_holder(self):
        pr = self.pr(body="Refs ViraXVespa/GameRight#30")
        self.assertIsNone(ciwake.resolve_holder(pr, {30: ["a note"]}))
        self.assertIsNone(ciwake.resolve_holder(pr, {}))

    def test_the_titles_reading_where_the_record_carries_no_refs(self):
        pr = self.pr(title="The fix (GR #30)", body="No references here.")
        holding = ciwake.resolve_holder(pr, {30: [claim("a seat")]})
        self.assertEqual(holding, {"holder": "a seat", "issue": 30})

    def test_the_first_held_candidate_wins(self):
        pr = self.pr(body="Refs #30, #31")
        holding = ciwake.resolve_holder(
            pr, {30: ["a note"], 31: [claim("later seat")]})
        self.assertEqual(holding, {"holder": "later seat", "issue": 31})

    def test_a_pr_naming_no_issue_is_held_by_no_one(self):
        pr = self.pr(body="Prose about the world in general.")
        self.assertIsNone(ciwake.resolve_holder(pr, {30: [claim("a seat")]}))


if __name__ == "__main__":
    unittest.main()
