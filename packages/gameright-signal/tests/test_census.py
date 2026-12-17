"""The lost-waits census (§3.11): a wait is lost when it exists
anywhere except the issue's own face. The fixture board carries
one of each shape."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal.census import run_census  # noqa: E402
from gameright.signal.sources import FixtureGitHub, IssueRecord  # noqa: E402
import unittest

R = "ViraXVespa/GameRight"

def board() -> FixtureGitHub:
    gh = FixtureGitHub(now=1000.0)
    # Carried: the label is on the face and the blocker is referenced.
    gh.add_issue(IssueRecord(repo=R, number=1, title="carried", state="open",
                             labels=("blocked",), body="blocked by #2"))
    gh.add_issue(IssueRecord(repo=R, number=2, title="the blocker", state="open"))
    # Lost: labeled blocked, no blocker referenced anywhere on the face.
    gh.add_issue(IssueRecord(repo=R, number=3, title="object lost", state="open",
                             labels=("blocked",), body="this is held up"))
    # Lost: the wait is declared in the body, never labeled.
    gh.add_issue(IssueRecord(repo=R, number=4, title="body only", state="open",
                             body="This waits on the art pass."))
    # Lost: the wait lives only in a comment.
    gh.add_issue(IssueRecord(repo=R, number=5, title="comment only", state="open"))
    gh.add_comment(R, 5, "a-desk", "Note: this is awaiting verdict since Tuesday.")
    # Lost: another issue's face declares this one's wait.
    gh.add_issue(IssueRecord(repo=R, number=6, title="the parent", state="open",
                             body="Step #7 is waiting on the vendor drop."))
    gh.add_issue(IssueRecord(repo=R, number=7, title="declared elsewhere", state="open"))
    # Clean: no wait anywhere.
    gh.add_issue(IssueRecord(repo=R, number=8, title="clean", state="open", body="ordinary work"))
    return gh


class CensusTests(unittest.TestCase):
    """The suite in unittest form — CI's suites run unittest
    discovery in a plain interpreter, the house's standing form."""

    def test_census_counts_each_shape(self):
        result = run_census(board(), [R])[R]
        assert result["open"] == 8
        assert result["carried"] == 1
        assert result["lost"] == 4
        assert result["lost_issues"] == [3, 4, 5, 7]
        assert "no blocker referenced" in result["lost_detail"]["3"]

    def test_census_clean_board_finds_zero(self):
        gh = FixtureGitHub(now=1000.0)
        gh.add_issue(IssueRecord(repo=R, number=1, title="carried", state="open",
                                 labels=("awaiting-verdict",), body="the verdict is the wait"))
        gh.add_issue(IssueRecord(repo=R, number=2, title="plain", state="open"))
        result = run_census(gh, [R])[R]
        assert result["lost"] == 0 and result["carried"] == 1
