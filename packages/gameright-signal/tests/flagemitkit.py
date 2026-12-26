from __future__ import annotations
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal.boardstate import BoardIssue, reconcile_board  # noqa: E402




R = "ViraXVespa/GameRight"


DD = "ViraXVespa/DepthDriver"


NOW = 1_800_000_000.0


DAY = 86400.0


DESKS = {R: "GameRight"}


def unnamed(number: int, repo: str = R) -> BoardIssue:
    """The blocked-unnamed form: a `blocked` label, links read
    and empty, no bar named on the face."""
    return BoardIssue(
        repo=repo, number=number, title=f"Specimen {number}",
        labels=("blocked",), body="A specimen face naming no bar.\n\n## Acceptance\n\nThe specimen's stated act stands read back.",
        created_at=NOW - 10 * DAY, blocked_by=(),
    )


def plan_for(*issues: BoardIssue):
    return reconcile_board(list(issues), NOW)


def umbrella(number: int, repo: str = R, **kw) -> BoardIssue:
    """A family's head, standing whole: it carries its
    milestone, so it draws no flag of its own."""
    kw.setdefault("title", f"Umbrella {number}")
    kw.setdefault("labels", ("priority:high",))
    kw.setdefault("body", "The family's umbrella.\n\n## Acceptance\n\nThe specimen's stated act stands read back.")
    kw.setdefault("created_at", NOW - 10 * DAY)
    kw.setdefault("blocked_by", ())
    kw.setdefault("parent", ())
    kw.setdefault("milestone", "M6")
    return BoardIssue(repo=repo, number=number, **kw)


def bare_family(number: int, repo: str = R, **kw) -> BoardIssue:
    """The grouping specimen (issue #1181): a filing standing
    in a family by parentage — a sub-issue of the open
    umbrella #900 — and carrying no milestone: the family
    standing bare on the milestone axis."""
    kw.setdefault("title", f"Specimen {number}")
    kw.setdefault("labels", ("priority:high",))
    kw.setdefault("body", "A specimen face, filed under its umbrella.\n\n## Acceptance\n\nThe specimen's stated act stands read back.")
    kw.setdefault("created_at", NOW - 10 * DAY)
    kw.setdefault("blocked_by", ())
    kw.setdefault("parent", (900,))
    return BoardIssue(repo=repo, number=number, **kw)


def family_plan(member: BoardIssue, head: int = 900):
    return plan_for(umbrella(head), member)
