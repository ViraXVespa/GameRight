"""Roadmap label-layer tests (#465): the taxonomy labels on a
cited item's issues — desk:/state: agreement families and the
needs: resource family — deriving the item's owner, triage
state and resource markers, and the drift read's label
reports.

The area axis is not here: `lane:` retired under the adoption
ruling (2026-12-13) in favour of the derived row — those
tests were cut under #2028 (no true catch; a kept family
already invokes the same calls), and one test
here pins that lane: labels are simply not read any more.
"""

import json
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))

from roadmapkit import FakeGh, TreeCase, gh_issue






LABELS_SOURCE = """\
milestones:
  M1: Core

items:
  - id: gated-piece
    title: Gated piece
    milestone: M1
    issue: 21
    needs: gpu
    status: planned
  - id: gateless-piece
    title: Gateless piece
    milestone: M1
    issue: 29
    status: planned
  - id: flying-piece
    title: Flying piece
    milestone: M1
    issue: 22, 23
    status: planned
  - id: disputed-piece
    title: Disputed piece
    milestone: M1
    issue: 24, 25
    status: planned
  - id: standing-piece
    title: Standing piece
    milestone: M1
    issue: 26
    status: planned
  - id: buildable-piece
    title: Buildable piece
    milestone: M1
    issue: 27
    status: planned
  - id: done-piece
    title: Done piece
    milestone: M1
    issue: 28
    needs: gpu
    status: done
"""


M1 = "milestone:M1"


def labels_gh(sweep=None):
    """The board for LABELS_SOURCE. Every cited issue rides the
    milestone label read, so derivation sees states and labels
    in one universe. Issue #22 alone carries the needs:gpu
    resource label — flying-piece's marking is partial on
    purpose (a union does not care)."""
    board = [
        gh_issue(21, "OPEN", [M1, "desk:hq", "state:gated"], "Gated"),
        gh_issue(29, "OPEN", [M1, "state:gated"], "Gateless"),
        gh_issue(22, "OPEN", [M1, "state:in-flight", "needs:gpu"], "Fly A"),
        gh_issue(23, "CLOSED", [M1], "Fly B"),
        gh_issue(24, "OPEN", [M1, "desk:hq"], "Dispute A"),
        gh_issue(25, "OPEN", [M1, "desk:pool"], "Dispute B"),
        gh_issue(26, "OPEN", [M1, "state:standing", "desk:pool"], "Standing"),
        gh_issue(27, "OPEN", [M1, "state:buildable"], "Buildable"),
        gh_issue(28, "CLOSED", [M1, "state:gated"], "Done"),
    ]
    return SweepGh(labelled={M1: board}, sweep=sweep)


class SweepGh(FakeGh):
    """FakeGh that also answers the drift read's unfiltered
    taxonomy sweep (#465): a list call with no --label."""

    def __init__(self, *args, sweep=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.sweep = sweep

    def __call__(self, *args):
        if args[:2] == ("issue", "list") and "--label" not in args:
            self.calls.append(args)
            if self.fail_lists:
                return None
            return json.dumps(self.sweep or [])
        return super().__call__(*args)


def labels_gh_plain():
    """labels_gh's board on the stock FakeGh — no sweep answer."""
    board = labels_gh().labelled[M1]
    return FakeGh(labelled={M1: board})
