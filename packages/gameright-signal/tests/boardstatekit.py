from __future__ import annotations
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal.boardstate import (  # noqa: E402
    FLAG_BLOCKED_UNNAMED, FLAG_DEPENDENTS_UNWIRED, FLAG_FILING_NO_ACCEPTANCE,
    FLAG_FINDING_NO_DISPOSITION, FLAG_GROUPING_NO_DOOR,
    FLAG_GROUPING_NO_MILESTONE, FLAG_GROUPING_UNDECLARED_DOOR,
    FLAG_SPENT_LINK, FLAG_UNTRIAGED_FILING, FILING_FLAG_FORMS,
    GROUPING_FLAG_FORMS, JOURNAL_FLAG_FORMS, BlockerRef, BoardIssue,
    DoorReading, acceptance_head, apply_plan, declared_dependents,
    declared_disposition, flag_key, flag_record, named_bars, read_board,
    reconcile_board,
)




R = "ViraXVespa/GameRight"


NOW = 1_800_000_000.0


DAY = 86400.0


#: The standing Acceptance head the fixtures carry unless a
#: specimen states its own face: the filing axis (issue
#: #1413) judges every open filing past grace, so a fixture
#: judging another axis carries the head and the filing axis
#: stands silent on it — the filing axis's own specimens
#: state their faces whole, below.
HEADED = "\n\n## Acceptance\n\nThe fixture's stated act stands read back."


def issue(number: int, **kw) -> BoardIssue:
    kw.setdefault("repo", R)
    kw.setdefault("number", number)
    kw.setdefault("created_at", NOW - 10 * DAY)
    kw.setdefault("body", HEADED.lstrip())
    return BoardIssue(**kw)


def audit_board() -> list[BoardIssue]:
    """Tonight's audit board in miniature (see the docstring).
    Its faces carry the standing Acceptance head (HEADED):
    the fixture judges the label/link axis, and the filing
    axis — which reads every face — carries its own
    specimens in AcceptanceBirthCheckTests."""
    return [
        # The #1052 form: blocked, its only blocker (#1051)
        # closed, a face full of references and no wait declared.
        issue(1052, labels=("blocked", "priority:medium"),
              body=("## The census\n\nMeasured at origin/main. The stored formats are "
                    "named below with their readers; the signal journal stands on "
                    "GR #951's record, and the corpus keeps a single owner.") + HEADED,
              blocked_by=(BlockerRef(1051, "closed"),)),
        # The #941 form: blocker (#946) closed, but the face's
        # disposition states the bar has moved on.
        issue(941, labels=("blocked", "priority:high"),
              body="## The commission\n\nThe efficiency benchmark tuning loop." + HEADED,
              comments=("## Disposition — staged: blocked\n\nThis loop stands halted "
                        "under the Author's benchmarking stop. Its bar, in order: the "
                        "set-up programme runs clean; a release publishes; the Author's "
                        "word lifts the stop. A native blocked-by #946 stands as the "
                        "programme's current gate.",),
              blocked_by=(BlockerRef(946, "closed"),)),
        # The #1135 form at filing: blocked, no link, no bar
        # named — prose staging only.
        issue(1135, labels=("blocked",),
              body=("## The fact\n\nA distribution is missing from the index.\n\n"
                    "Staged behind the clearance programme's release step; the "
                    "release does not complete with this issue standing open "
                    "against it.") + HEADED,
              blocked_by=()),
        # The #1135 form cured: the link set, its blocker live.
        issue(1136, labels=("blocked", "priority:high"),
              body="Blocked on the release carrying its cure." + HEADED,
              blocked_by=(BlockerRef(1139, "open"),)),
        # The #941 form cured: no link, the face names its bar.
        issue(1141, labels=("blocked", "priority:high"),
              body="## The commission\n\nA halted loop." + HEADED,
              comments=("Triage cure: the spent link is removed. **The operative "
                        "bar, stated plainly: the Author's word, after the release "
                        "publishes.** The `blocked` label stands for that bar.",),
              blocked_by=()),
        # A live bar, plainly standing.
        issue(1053, labels=("blocked", "priority:medium"),
              body="The stored-format rename; staged behind its predecessor." + HEADED,
              blocked_by=(BlockerRef(1052, "open"),)),
        # A fresh filing inside the grace window, no state yet.
        issue(1200, labels=(), created_at=NOW - 3600.0, blocked_by=()),
        # A triaged filing, long standing.
        issue(1065, labels=("priority:low",), blocked_by=()),
    ]


class FixtureHand:
    def __init__(self):
        self.removed: list = []
        self.comments: list = []

    def remove_label(self, repo, number, label):
        self.removed.append((repo, number, label))

    def comment(self, repo, number, body):
        self.comments.append((repo, number, body))


def door_reading(**kw) -> DoorReading:
    kw.setdefault("record", None)
    return DoorReading(**kw)
