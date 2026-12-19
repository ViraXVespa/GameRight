"""The roadmap-currency check (issue #1293): each consumer
board's roadmap read against its live open set, on the board
reconciler's cycle, in the triage flags' own form.

GR #1277 cured GameRight's roadmap by hand and GR #1276 cured
the reader, but the read itself was never a carried capability
— DepthDriver's and the game tree's roadmaps each needed a
hand commission the same night (the Author's correction,
2026-12-18: "Fixing GameRight should have made those ones fix
themselves automatically."). This module is the read carried:
a pure divergence computation over the cured reader's per-item
derivation (``gameright.core.statuspacket.roadmap_item_states``
— the packet mirror's own derivation, so the check names the
divergences the packet would name, never a second opinion),
and an emission in the flags' standing form (``flagemit.py``):
one journal event per flag episode under the family's kind
``triage.flagged``, latched through the sustained-condition
primitive, routed to the board's owning desk and the
orchestrator. It flags; the owning desks re-cut, as with the
grouping flags. Nothing here posts to a face or edits a
roadmap.

The divergence classes, stated by form (the family's
hyphenated vocabulary, beside ``grouping-no-milestone`` and
its kin):

- ``roadmap-uncited`` — open work uncited: an open issue the
  board's roadmap does not cite, by the ``issue:`` field or
  an "also cites" prose clause (the reader's citation set,
  whole).
- ``roadmap-cited-done`` — an item whose cited work stands
  closed (the board derives ``done``) while the item's stored
  status stands open.
- ``roadmap-cited-stale`` — an item whose stored status the
  board's live derivation contradicts in any other direction:
  a stored ``done`` over cited work that stands open, a stored
  ``planned`` over work already partly closed, and their kin.

The ahead discipline binds the check as it binds the reader:
an item standing ahead of the board on its ``ahead:`` stated
evidence is never flagged in either cited class — the source
and the board do not disagree there; the source declares a
standing lead. And the derivation degrades whole, as the
reader's does: a board whose read is not live (no board read
behind it, or a cited issue the read cannot cover) raises no
flags at all — the caller names the board's pass refused in
the cycle record instead of flagging from stored states.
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

FORM_UNCITED = "roadmap-uncited"
FORM_CITED_DONE = "roadmap-cited-done"
FORM_CITED_STALE = "roadmap-cited-stale"

#: The check's flag forms — the staffing consumer (issue
#: #1309) subscribes to the family's kind by these forms.
ROADMAP_FORMS = (FORM_UNCITED, FORM_CITED_DONE, FORM_CITED_STALE)


@dataclass
class RoadmapFlag:
    """One roadmap divergence, judged: its board, its form,
    and the subject it stands on — an issue (the uncited
    class) or a roadmap item (the cited classes) — with the
    state it was judged from carried as its fingerprint."""

    repo: str
    form: str
    detail: str
    fingerprint: str
    issue: int | None = None
    title: str = ""
    item: str = ""
    stored: str = ""
    derived: str = ""
    citations: tuple[int, ...] = ()

    @property
    def subject(self) -> str:
        if self.issue is not None:
            return f"{self.repo}#{self.issue}"
        return f"{self.repo} item {self.item}"

    @property
    def key(self) -> str:
        """The flag episode's identity in the latch record:
        the board, the subject, and the form. The fingerprint
        is not part of the identity — a flag whose state
        fingerprint moves while its form stands on the same
        subject is the same episode, still standing (the
        flagemit discipline)."""
        if self.issue is not None:
            return f"{self.repo}#{self.issue}:{self.form}"
        return f"{self.repo}#item:{self.item}:{self.form}"


def _fingerprint(*parts: str) -> str:
    return hashlib.sha256("\n".join(parts).encode("utf-8")).hexdigest()


def roadmap_flags(
    repo: str,
    items: list[dict],
    open_issues: dict[int, str],
) -> list[RoadmapFlag]:
    """The divergences standing on one board. ``items`` is a
    LIVE per-item derivation read (``roadmap_item_states``'
    records — the caller refuses the board's pass on a read
    that is not live, and never calls this on one); ``open_issues``
    is the board's live open set, {number: title}. Pure: the
    same read always yields the same flags."""
    flags: list[RoadmapFlag] = []
    cited: set[int] = set()
    for record in items:
        cited.update(record["citations"])
    for number in sorted(open_issues):
        if number in cited:
            continue
        title = open_issues[number]
        flags.append(RoadmapFlag(
            repo=repo, form=FORM_UNCITED,
            detail="open work the board's roadmap does not cite",
            fingerprint=_fingerprint(repo, str(number), FORM_UNCITED, title),
            issue=number, title=title,
        ))
    for record in items:
        nums = record["citations"]
        if not nums or record["board"] is None or record["ahead"]:
            continue
        board = record["board"]
        stored = record["stored"]
        if board == stored:
            continue
        citations = tuple(nums)
        if board == "done":
            form = FORM_CITED_DONE
            detail = (
                f"the item's cited work stands closed — every cited "
                f"issue is closed — while its stored status stands "
                f"'{stored}'"
            )
        else:
            form = FORM_CITED_STALE
            detail = (
                f"the item's stored status '{stored}' is contradicted "
                f"by the board — its cited issues derive '{board}'"
            )
        flags.append(RoadmapFlag(
            repo=repo, form=form, detail=detail,
            fingerprint=_fingerprint(
                repo, record["id"], form, stored, board,
                ",".join(str(n) for n in nums),
            ),
            item=record["id"], title=record["title"],
            stored=stored, derived=board, citations=citations,
        ))
    return flags


@dataclass
class RoadmapEmission:
    """One cycle's emission: the events to append, the signals
    to route, and the episode movements the cycle's report
    names (flagemit's FlagEmission, in this check's terms)."""

    events: list[Event] = field(default_factory=list)
    signals: list[Signal] = field(default_factory=list)
    fired: list[str] = field(default_factory=list)
    latched: list[str] = field(default_factory=list)
    cleared: list[str] = field(default_factory=list)


def _fire(
    flag: RoadmapFlag, desk: str, since: float, fired_at: float
) -> tuple[Event, list[Signal]]:
    """One firing's form: the journal event and the router's
    signals, carrying the flag's evidence whole."""
    summary = f"Triage flag on {flag.subject} [{flag.form}] — {flag.detail}"
    evidence: dict = {
        "board": flag.repo, "flag": flag.form, "detail": flag.detail,
        "fingerprint": flag.fingerprint, "title": flag.title,
        "desk": desk, "since": since,
    }
    refs: dict = {
        "board": flag.repo, "flag": flag.form,
        "fingerprint": flag.fingerprint, "desk": desk,
    }
    if flag.issue is not None:
        evidence["issue"] = flag.issue
        refs["issue"] = flag.issue
        source_subject = f"#{flag.issue}"
    else:
        evidence["item"] = flag.item
        evidence["stored"] = flag.stored
        evidence["derived"] = flag.derived
        evidence["citations"] = list(flag.citations)
        refs["item"] = flag.item
        source_subject = f"#item:{flag.item}"
    event = make_event(
        KIND, occurred_at=fired_at, observed_at=fired_at, provenance="derived",
        source_key=f"triage-flag:{flag.repo}{source_subject}:{flag.form}:{since:.3f}",
        source_record=evidence, ingress=INGRESS, sub_contact=desk,
        repo=flag.repo, refs=refs, summary=summary,
    )
    receivers = ([desk] if desk else []) + [ORCHESTRATOR]
    signals = [
        Signal(kind=KIND, receiver=receiver, summary=summary, refs=dict(refs),
               event_type=KIND, occurred_at=fired_at, signaled_at=fired_at)
        for receiver in receivers
    ]
    return event, signals


def emit_roadmap_flags(
    flags: list[RoadmapFlag],
    state: dict,
    now: float,
    desks: dict[str, str],
) -> tuple[RoadmapEmission, dict]:
    """Fold one cycle's roadmap flags into the latch record —
    flagemit's ``emit_flags`` discipline, for this check's
    flags: a flag standing whose episode is not in the record
    fires; while it stands in later cycles it is latched and
    silent; a cycle whose flags no longer carry it closes the
    episode, and a recurrence is a new episode and fires again.
    Pure: returns the emission and the next latch record; the
    caller appends, routes, and persists. ``state`` is the
    check's own latch record (the deployment runner persists
    it beside its runner, apart from the board-state latch —
    the two records' keys share no namespace); ``desks``
    denominates each board's owning desk (a board absent from
    it routes to the orchestrator alone)."""
    emission = RoadmapEmission()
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
            event, signals = _fire(flag, desk, obs.firing.since, obs.firing.fired_at)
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
