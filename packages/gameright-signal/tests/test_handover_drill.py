"""Item 9 — the compaction drill, mechanical form (§9): a handover
brief generated from records alone carries each scripted seat's
position and next action. (The drill's live form — a fresh seat
answering from the brief alone — runs as its own act and is
reported on the issue.)"""

from __future__ import annotations

from gameright.signal.finish import generate_handover
from gameright.signal.sources import GateRecord, IssueRecord, PRRecord
from suitekit import R, T0, World
import unittest
import tempfile
from pathlib import Path

CLAIM_A = """## Claim record (§4.1)
- **Claimant:** Desk A
- **Claimed at:** 2026-12-17 06:00 CST
- **Expected next movement:** PR opened for the journal fix
- **By when:** 2026-12-17 09:00 CST
- **GUIP step:** Implement
"""

CLAIM_B = """## Claim record (§4.1)
- **Claimant:** Desk B
- **Claimed at:** 2026-12-17 06:00 CST
- **Expected next movement:** CI green on the adapter PR
- **By when:** 2026-12-17 10:00 CST
- **GUIP step:** Prove
"""

# The HQ seat's claim carries no successor declaration; its
# expected movement mentions a successor in prose only — the
# shape that rendered the dangling "successor:  ()" line in the
# live drill (#971).
CLAIM_HQ = """## Claim record (§4.1)
- **Claimant:** HQ seat
- **Claimed at:** 2026-12-17 06:00 CST
- **Expected next movement:** the successor seat's staging readied for the handover
- **By when:** 2026-12-17 11:00 CST
- **GUIP step:** Gather
"""

QUESTION = """## Decision packet
- **Question:** Which store backs the journal?
- **Options:** SQLite; JSONL
- **Recommendation:** SQLite
- **Default:** SQLite
- **Deadline:** 2026-12-17 07:00 CST
"""


class HandoverDrillTests(unittest.TestCase):
    """The suite in unittest form — CI's suites run unittest
    discovery in a plain interpreter, the house's standing form."""

    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self._tmpdir.name)

    def tearDown(self):
        self._tmpdir.cleanup()

    def test_brief_carries_each_seats_position_and_next_action(self):
        world = World(self.tmp_path)
        world.gh.add_issue(IssueRecord(repo=R, number=101, title="journal fix", state="open",
                                       labels=("claimed",)))
        world.gh.add_comment(R, 101, "desk-a", CLAIM_A)
        world.gh.add_issue(IssueRecord(repo=R, number=102, title="adapter work", state="open",
                                       labels=("claimed",)))
        world.gh.add_comment(R, 102, "desk-b", CLAIM_B)
        world.gh.add_issue(IssueRecord(repo=R, number=104, title="staging read", state="open",
                                       labels=("claimed",)))
        world.gh.add_comment(R, 104, "hq", CLAIM_HQ)
        world.gh.add_issue(IssueRecord(repo=R, number=103, title="the store question", state="open"))
        world.gh.add_comment(R, 103, "desk-a", QUESTION)
        world.gh.add_pr(PRRecord(repo=R, number=120, title="the adapter PR", state="open",
                                 checks="pending", mergeable=None))
        gates = [GateRecord(gate_id="G-4", title="the held release", state="held",
                            held_work="the release act")]

        brief = generate_handover(world.gh, [R], journal_events=[], gates=gates,
                                  sub_contact="GameRight desk", worker="w-dead", now=T0)
        # Seat A: its claim, its claimant, and its declared next movement.
        assert "#101" in brief and "PR opened for the journal fix" in brief
        assert "claimed by Desk A" in brief  # the seat attribution (the live drill's find)
        # Seat B: its claim and its declared next movement.
        assert "#102" in brief and "CI green on the adapter PR" in brief
        assert "claimed by Desk B" in brief
        # The HQ seat: its claim, its holder, its next movement —
        # and no successor line: its face declares none, a prose
        # mention is not a declaration (#971).
        assert "#104" in brief and "the successor seat's staging readied" in brief
        assert "claimed by HQ seat" in brief
        assert "  - successor:" not in brief and "successor:  ()" not in brief
        # The in-flight PR, the held gate, the pending question — all
        # positions a fresh seat must start from, from records alone.
        assert "#120" in brief and "the adapter PR" in brief
        assert "G-4" in brief and "the release act" in brief
        assert "Which store backs the journal?" in brief
        world.close()
