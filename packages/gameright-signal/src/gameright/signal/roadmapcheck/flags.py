from __future__ import annotations
import hashlib
from dataclasses import dataclass, field


#: The firing's journal event type and signal kind — the
#: triage flags' family kind, shared with flagemit: one name
#: for the family's firings, the flag's form carried in refs.
KIND = "triage.flagged"


#: The emission's ingress on the envelope: the reconciler is
#: the act that raises the flag (flagemit's naming).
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
