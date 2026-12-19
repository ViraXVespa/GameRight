"""The landing-completeness check (issue #1329): the pickup
rule as a standing reconciler class, in the triage flags'
own form.

The pickup rule (the Author, 2026-12-18) makes a landing
include its pickup in the act — the seat's worktree removed,
its local branch deleted, on whichever machine the work ran —
and bounds it: nothing is deleted that is not verifiably
landed, and anything unlanded is named, never removed. As a
discipline desks remember, its misses accumulate unread and
become false state: the type failure stands on the record —
the laptop queue's orphan temp pairs once read as a live GPU
tenant by the tenancy signal. GR #1295 cured the spill's own
scraps in its completion act; this module is the standing net
behind every landing: on the reconciler's cycle, each house
clone's worktrees and local branches are judged against the
board, and the judgment is mechanical.

The judgment, per scrap (a worktree, a local branch, or a
branch standing in its worktree — one record per branch):

- ``sweep`` — its PR stands **merged** on the board, read in
  the acting cycle, and the merge stands past the landing
  grace (one cycle interval: a seat's own pickup act, which
  the rule makes part of its landing, completes inside it;
  the presumption is named in issue #1329's landing record).
  The scrap is the exact class the rule names, and the
  machinery removes it under git's own refusal discipline —
  a worktree is removed without force (a dirty or locked
  worktree refuses, and stands), a branch is deleted with
  ``-d`` (git itself refuses a branch its ancestry does not
  prove landed). A sweep the discipline refuses becomes a
  flag instead, with the refusal as its reason.
- ``flag`` — a merged PR's scrap the sweep could not take.
  One form, ``landing-merged-standing``, in the family's
  hyphenated vocabulary beside ``grouping-no-milestone`` and
  the roadmap forms: a journal event per episode under the
  family's kind ``triage.flagged``, latched through the
  sustained-condition primitive, routed to the clone's owning
  desk and the orchestrator.
- ``named`` — everything else, named in the cycle's record
  with its state and never removed: a PR standing open, a PR
  closed unmerged, no PR standing for the branch, a PR read
  refused, a merge inside the grace, a detached worktree, a
  clone's primary checkout. Landed state is proven by the
  board or the scrap is not touched — a desk's claim that it
  picked up is not the evidence; the PR's state is.

This module holds the judgment and the emission, pure: the
caller (the deployment runner) gathers the clone records and
the board's PR reads, performs the sweeps, and persists the
latch. The laptop side's queue scraps stand under GR #1295's
own pickup forms; this class's read reaches the clones
standing on the reconciler's own machine, and the caller's
cycle record names that reach rather than claiming more.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field

from .envelope import Event, make_event
from .router import ORCHESTRATOR, Signal
from .sustained import Condition, Sample, observe

#: The firing's journal event type and signal kind — the
#: triage flags' family kind, shared with flagemit: one name
#: for the family's firings, the flag's form carried in refs.
KIND = "triage.flagged"

#: The emission's ingress on the envelope: the reconciler is
#: the act that raises the flag (flagemit's denomination).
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


@dataclass
class LandingFlag:
    """One merged-standing divergence, judged: a merged PR's
    scrap the sweep could not take, with the refusal carried
    as its reason and the state it was judged from as its
    fingerprint."""

    repo: str
    form: str
    detail: str
    fingerprint: str
    pr: int | None = None
    branch: str = ""
    worktree: str = ""
    clone: str = ""
    reason: str = ""

    @property
    def subject(self) -> str:
        return f"{self.repo} branch {self.branch}"

    @property
    def key(self) -> str:
        """The flag episode's identity in the latch record:
        the board, the branch, and the form. The fingerprint
        is not part of the identity — a flag whose refusal
        reason moves while its form stands on the same branch
        is the same episode, still standing (the flagemit
        discipline)."""
        return f"{self.repo}#branch:{self.branch}:{self.form}"


def _fingerprint(*parts: str) -> str:
    return hashlib.sha256("\n".join(parts).encode("utf-8")).hexdigest()


def merged_standing_flag(
    record: ScrapRecord, reason: str
) -> LandingFlag:
    """The flag for one merged scrap the sweep refused: the
    record it stands on, and the refusal's own words as the
    reason the scrap still stands."""
    detail = (
        f"its PR #{record.pr} stands merged on the board, but "
        f"the scrap still stands: {reason}"
    )
    return LandingFlag(
        repo=record.repo, form=FORM_MERGED_STANDING,
        detail=detail,
        fingerprint=_fingerprint(
            record.repo, record.branch or "", FORM_MERGED_STANDING,
            str(record.pr), reason),
        pr=record.pr, branch=record.branch or "",
        worktree=record.worktree or "", clone=record.clone,
        reason=reason,
    )


@dataclass
class LandingEmission:
    """One cycle's emission: the events to append, the signals
    to route, and the episode movements the cycle's report
    names (flagemit's FlagEmission, in this check's terms)."""

    events: list[Event] = field(default_factory=list)
    signals: list[Signal] = field(default_factory=list)
    fired: list[str] = field(default_factory=list)
    latched: list[str] = field(default_factory=list)
    cleared: list[str] = field(default_factory=list)


def _fire(
    flag: LandingFlag, desk: str, since: float, fired_at: float
) -> tuple[Event, list[Signal]]:
    """One firing's form: the journal event and the router's
    signals, carrying the flag's evidence whole."""
    summary = f"Triage flag on {flag.subject} [{flag.form}] — {flag.detail}"
    evidence: dict = {
        "board": flag.repo, "flag": flag.form, "detail": flag.detail,
        "fingerprint": flag.fingerprint, "title": "",
        "desk": desk, "since": since,
        "pr": flag.pr, "branch": flag.branch,
        "worktree": flag.worktree, "clone": flag.clone,
        "reason": flag.reason,
    }
    refs: dict = {
        "board": flag.repo, "flag": flag.form,
        "fingerprint": flag.fingerprint, "desk": desk,
        "pr": flag.pr, "branch": flag.branch,
    }
    event = make_event(
        KIND, occurred_at=fired_at, observed_at=fired_at,
        provenance="derived",
        source_key=(f"triage-flag:{flag.repo}#branch:{flag.branch}:"
                    f"{flag.form}:{since:.3f}"),
        source_record=evidence, ingress=INGRESS, sub_contact=desk,
        repo=flag.repo, refs=refs, summary=summary,
    )
    receivers = ([desk] if desk else []) + [ORCHESTRATOR]
    signals = [
        Signal(kind=KIND, receiver=receiver, summary=summary,
               refs=dict(refs), event_type=KIND,
               occurred_at=fired_at, signaled_at=fired_at)
        for receiver in receivers
    ]
    return event, signals


def emit_landing_flags(
    flags: list[LandingFlag],
    state: dict,
    now: float,
    desks: dict[str, str],
) -> tuple[LandingEmission, dict]:
    """Fold one cycle's landing flags into the latch record —
    flagemit's ``emit_flags`` discipline, for this check's
    flags: a flag standing whose episode is not in the record
    fires; while it stands in later cycles it is latched and
    silent; a cycle whose flags no longer carry it closes the
    episode, and a recurrence is a new episode and fires again.
    Pure: returns the emission and the next latch record; the
    caller appends, routes, and persists. ``state`` is the
    check's own latch record (the deployment runner persists
    it beside its runner, apart from the board-state latch —
    the records' keys share no namespace); ``desks``
    denominates each board's owning desk (a board absent from
    it routes to the orchestrator alone)."""
    emission = LandingEmission()
    next_state: dict = {}
    standing: set[str] = set()
    for flag in flags:
        key = flag.key
        standing.add(key)
        desk = desks.get(flag.repo, "")
        obs = observe(
            Condition(name=key, kind=KIND, hold_seconds=0.0),
            state.get(key),
            Sample(standing=True, at=now, evidence={}),
        )
        if obs.firing is not None:
            event, signals = _fire(
                flag, desk, obs.firing.since, obs.firing.fired_at)
            emission.events.append(event)
            emission.signals.extend(signals)
            emission.fired.append(key)
        else:
            emission.latched.append(key)
        next_state[key] = obs.state
    for key in state:
        if key not in standing:
            emission.cleared.append(key)
    return emission, next_state
