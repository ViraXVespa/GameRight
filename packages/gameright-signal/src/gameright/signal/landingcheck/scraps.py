from __future__ import annotations
from dataclasses import dataclass, field


#: The firing's journal event type and signal kind — the
#: triage flags' family kind, shared with flagemit: one name
#: for the family's firings, the flag's form carried in refs.
KIND = "triage.flagged"


#: The emission's ingress on the envelope: the reconciler is
#: the act that raises the flag (flagemit's naming).
INGRESS = "reconciler"


FORM_MERGED_STANDING = "landing-merged-standing"


#: The check's flag forms — the family's vocabulary, stated
#: for any consumer subscribing by form.
LANDING_FORMS = (FORM_MERGED_STANDING,)


#: A scrap's PR states, as the board read gives them: the
#: pull request stands merged; stands open; stands closed
#: unmerged; no pull request stands for the branch; the read
#: was refused (its state is unproven, never guessed).
MERGED = "merged"


OPEN = "open"


CLOSED = "closed"


NONE = "none"


UNREADABLE = "unreadable"


#: The dispositions judge_scraps returns.
SWEEP = "sweep"


NAMED = "named"


@dataclass
class ScrapRecord:
    """One scrap candidate, judged from a board read taken in
    the acting cycle: the clone it stands in, the worktree
    and branch that carry it, and the pull request read for
    its branch. ``worktree`` is None for a branch standing
    alone; ``branch`` is None for a detached worktree;
    ``primary`` marks the clone's own checkout (its standing
    worktree and the branch it stands on), which is never a
    scrap. ``merged_at`` is the merged PR's merge time, in
    epoch seconds, when the read carries it."""

    repo: str
    clone: str
    worktree: str | None
    branch: str | None
    pr: int | None
    pr_state: str
    merged_at: float | None = None
    primary: bool = False

    @property
    def subject(self) -> str:
        if self.branch is not None:
            return f"{self.repo} branch {self.branch}"
        return f"{self.repo} worktree {self.worktree}"


@dataclass
class Disposition:
    """One scrap's judgment: its record, the action the cycle
    takes on it (``sweep`` or ``named`` — a sweep refused by
    git's discipline becomes a flag at the caller's hand, from
    the same record), and the reason, stated in the cycle's
    record either way."""

    record: ScrapRecord
    action: str
    reason: str


def judge_scraps(
    records: list[ScrapRecord],
    now: float,
    grace_seconds: float,
) -> list[Disposition]:
    """Judge one cycle's scrap records. Pure: the same read
    always yields the same dispositions. Only a board-read
    merged PR, past the landing grace, sweeps; every other
    state is named and untouched — the pickup rule's boundary
    is the judgment's whole shape."""
    dispositions: list[Disposition] = []
    for record in records:
        if record.primary:
            dispositions.append(Disposition(
                record, NAMED,
                "the clone's primary checkout — never a scrap"))
            continue
        if record.branch is None:
            dispositions.append(Disposition(
                record, NAMED,
                "a detached worktree — no branch stands for it, "
                "so no PR read can prove it landed"))
            continue
        if record.pr_state == MERGED:
            if record.merged_at is None:
                dispositions.append(Disposition(
                    record, NAMED,
                    "its PR reads merged but the read carries no "
                    "merge time — landed state unproven to the "
                    "grace, so it stands"))
            elif now - record.merged_at >= grace_seconds:
                dispositions.append(Disposition(
                    record, SWEEP,
                    f"its PR #{record.pr} stands merged on the "
                    "board, read this cycle, past the landing "
                    "grace — a scrap by the pickup rule"))
            else:
                dispositions.append(Disposition(
                    record, NAMED,
                    f"its PR #{record.pr} stands merged inside "
                    "the landing grace — the seat's own pickup "
                    "may still be in flight"))
            continue
        if record.pr_state == OPEN:
            reason = (f"its PR #{record.pr} stands open — the "
                      "work is not landed")
        elif record.pr_state == CLOSED:
            reason = (f"its PR #{record.pr} stands closed "
                      "unmerged — the work is not landed")
        elif record.pr_state == NONE:
            reason = ("no PR stands for its branch — landed "
                      "state unproven")
        else:
            reason = ("its PR read was refused — landed state "
                      "unproven, never guessed")
        dispositions.append(Disposition(record, NAMED, reason))
    return dispositions
