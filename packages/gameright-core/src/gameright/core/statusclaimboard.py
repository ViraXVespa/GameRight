"""The claim command's board seam (issue #681): the
one issue's read, the writes, and the label machinery.

The act (``statusclaim``) and its two halves
(``statusclaimact``) stand on this seam: the issue's
body, comments, labels and state read through
`gh issue view`; the repo's open PRs read as the
ledger reads them; the ledger entry computed by
``statusclaims.issue_ledger`` itself, so the act's
guards and its verification are judged by the reader
the claim will be judged by. The writes go through
the family's own ``gh`` — a comment posted with
`gh issue comment`, the board's labels read with
`gh label list`, the claim labels created with
`gh label create` when the board lacks them and
applied or removed with `gh issue edit`. No new
network surface: every call here is a `gh` call the
family already makes in kind.

The label the act caches under is a pair (issue
#1184): ``claimed``, the claim's standing, and
``active``, its companion — the board's face for
work live now, standing where she reads the board.
Both are denominated here, created and applied by
the claim act together, removed by the release
together, and reconciled as a pair by the sweep
(``statusclaimssweep``).
"""
from __future__ import annotations

from datetime import datetime

from . import found, statusclaims
from .statuspacket import _entries, _gh_json

CLAIM_LABEL = "claimed"
LABEL_DESCRIPTION = (
    "Someone has claimed this; see the claim comment "
    "(auto-released when idle)"
)
LABEL_COLOR = "0e8a16"

ACTIVE_LABEL = "active"
ACTIVE_LABEL_DESCRIPTION = (
    "Work is live on this issue now — a claim stands; "
    "see the claim comment"
)
ACTIVE_LABEL_COLOR = "1d76db"

LABEL_SPECS = {
    CLAIM_LABEL: (LABEL_DESCRIPTION, LABEL_COLOR),
    ACTIVE_LABEL: (ACTIVE_LABEL_DESCRIPTION, ACTIVE_LABEL_COLOR),
}


def read_issue(repo: str, number: int) -> tuple[dict | None, str]:
    """(issue record, problem): the issue's body,
    comments, labels, state and assignees through
    `gh issue view`. A failed read is a problem and no
    record — the act names the unknown rather than
    acting past it."""
    record = _gh_json(
        "issue", "view", str(number), "--repo", repo,
        "--json", "body,comments,labels,state,assignees",
    )
    if not isinstance(record, dict):
        return None, (
            f"could not read {repo} #{number} through "
            "`gh` (no network, `gh` is not signed in, or "
            "the issue does not stand on that board)"
        )
    return record, ""


def read_prs(repo: str) -> tuple[list[dict] | None, str]:
    """(open PR records, problem) for the ledger's
    liveness computation, read as the ledger reads
    them."""
    records = _gh_json(
        "pr", "list", "--repo", repo, "--state", "open",
        "--limit", "1000", "--json",
        "number,title,body,createdAt,updatedAt",
    )
    if not isinstance(records, list):
        return None, (
            f"could not read open PRs from {repo} through "
            "`gh` (no network, or `gh` is not signed in)"
        )
    return _entries(records), ""


def issue_entry(
    repo: str, number: int, moment: datetime
) -> tuple[dict | None, dict | None, str]:
    """(issue record, ledger entry, problem): one read
    of the issue and the repo's open PRs, judged by the
    ledger itself."""
    record, problem = read_issue(repo, number)
    if record is None:
        return None, None, problem
    prs, problem = read_prs(repo)
    if prs is None:
        return None, None, problem
    comments = record.get("comments")
    if not isinstance(comments, list):
        comments = []
    entry = statusclaims.issue_ledger(number, comments, prs, moment)
    return record, entry, ""


def label_names(record: dict) -> list[str]:
    """The label names standing on an issue record."""
    names: list[str] = []
    labels = record.get("labels")
    if isinstance(labels, list):
        for label in labels:
            if isinstance(label, dict) and label.get("name"):
                names.append(str(label["name"]))
    return names


def assignee_logins(record: dict) -> list[str]:
    """The logins the issue's assignment field carries —
    the assignment form's held/not-held read (issue
    #1460): the field carries THAT an issue is held,
    never who holds it in the protocol's sense; the
    logins are the acting account's, and the holder's
    identity stands in the journal's claim
    derivation (GR #1729)."""
    logins: list[str] = []
    assignees = record.get("assignees")
    if isinstance(assignees, list):
        for entry in assignees:
            if isinstance(entry, dict) and entry.get("login"):
                logins.append(str(entry["login"]))
            elif isinstance(entry, str) and entry:
                logins.append(entry)
    return logins


def account_login() -> str | None:
    """The login the run's `gh` acts as — the account an
    assignment names. None when the read fails: an act
    that cannot name its own account does not assign."""
    record = _gh_json("api", "user")
    if isinstance(record, dict) and record.get("login"):
        return str(record["login"])
    return None


def edit_assignment(
    repo: str, number: int, *, add: bool, login: str
) -> bool:
    """Set or clear the issue's assignment of one login,
    through `gh issue edit` — the assignment form's
    board act (issue #1460)."""
    flag = "--add-assignee" if add else "--remove-assignee"
    return found._gh(
        "issue", "edit", str(number), "--repo", repo,
        flag, login,
    ) is not None


def post_comment(repo: str, number: int, body: str) -> str | None:
    """Post one comment through `gh issue comment`; its
    URL on success, None on any failure."""
    out = found._gh(
        "issue", "comment", str(number), "--repo", repo,
        "--body", body,
    )
    return out.strip() if out else None


def board_labels(repo: str) -> list[str] | None:
    """The board's label names through `gh label list`,
    or None when the read fails."""
    records = _gh_json(
        "label", "list", "--repo", repo, "--limit", "1000",
        "--json", "name",
    )
    if not isinstance(records, list):
        return None
    return [
        str(rec["name"])
        for rec in records
        if isinstance(rec, dict) and rec.get("name")
    ]


def create_label(repo: str, label: str = CLAIM_LABEL) -> bool:
    """Create a claim label on the board, with the
    protocol's standing description and colour for
    that label."""
    description, color = LABEL_SPECS.get(
        label, (LABEL_DESCRIPTION, LABEL_COLOR)
    )
    return found._gh(
        "label", "create", label, "--repo", repo,
        "--description", description,
        "--color", color,
    ) is not None


def edit_label(
    repo: str, number: int, *, add: bool, label: str = CLAIM_LABEL
) -> bool:
    """Apply a claim label to the issue, or remove
    it, through `gh issue edit`."""
    flag = "--add-label" if add else "--remove-label"
    return found._gh(
        "issue", "edit", str(number), "--repo", repo,
        flag, label,
    ) is not None


def ensure_label(
    repo: str,
    number: int,
    record: dict,
    lines: list[str],
    label: str = CLAIM_LABEL,
) -> str:
    """Ensure a claim label exists on the board and
    stands on the issue. Returns "" when the label
    stands (the lines say how it got there), or the
    half-act's reason when it does not."""
    if label in label_names(record):
        return ""
    board = board_labels(repo)
    if board is None:
        return (
            f"the board's labels could not be read "
            f"through `gh`, so the {label} label "
            "could not be applied"
        )
    if label not in board:
        if not create_label(repo, label):
            return (
                f"the board carries no {label} "
                "label and creating it through `gh` "
                "failed, so the label could not be applied"
            )
        lines.append(
            f"the board carried no {label} label; "
            "the act created it with the protocol's "
            "standing description, as adopting the act "
            "on a board includes its label."
        )
    if not edit_label(repo, number, add=True, label=label):
        return (
            f"applying the {label} label through "
            "`gh issue edit` failed"
        )
    return ""
