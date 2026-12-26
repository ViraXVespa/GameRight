from __future__ import annotations
import hashlib
import re
from dataclasses import dataclass, field
from ..conventions import WAIT_LABELS, parse_fields


#: The grace window's stated form (this module's docstring).
DEFAULT_GRACE_SECONDS = 24 * 3600.0


FLAG_BLOCKED_UNNAMED = "blocked-unnamed"


FLAG_SPENT_LINK = "spent-link"


FLAG_UNTRIAGED_FILING = "untriaged-filing"


FLAG_GROUPING_NO_MILESTONE = "grouping-no-milestone"


FLAG_GROUPING_NO_DOOR = "grouping-no-door"


FLAG_GROUPING_UNDECLARED_DOOR = "grouping-undeclared-door"


FLAG_FILING_NO_ACCEPTANCE = "filing-no-acceptance"


FLAG_DEPENDENTS_UNWIRED = "dependents-unwired"


FLAG_FINDING_NO_DISPOSITION = "finding-no-disposition"


#: The grouping axis's flag forms — journal-carried since
#: issue #1368 (this module's docstring states the move).
#: The label/link forms are not in it: their posts stand.
GROUPING_FLAG_FORMS = frozenset({
    FLAG_GROUPING_NO_MILESTONE,
    FLAG_GROUPING_NO_DOOR,
    FLAG_GROUPING_UNDECLARED_DOOR,
})


#: The filing axis's flag forms (issue #1413; the
#: declarations forms, issues #1517 and #1564) — journal-
#: carried on the #1368 precedent, stated in the docstring.
FILING_FLAG_FORMS = frozenset({
    FLAG_FILING_NO_ACCEPTANCE,
    FLAG_DEPENDENTS_UNWIRED,
    FLAG_FINDING_NO_DISPOSITION,
})


#: Every flag form the journal carries when a journal is
#: named: the grouping forms and the filing form. The
#: label/link forms are not in it: their posts stand.
JOURNAL_FLAG_FORMS = GROUPING_FLAG_FORMS | FILING_FLAG_FORMS


def flag_key(flag: "Flag") -> str:
    """One flag's identity in the journal latch's form — the
    board, the issue, and the form (flagemit.py's key, shared:
    the episode the latch carries and the exception a caller
    names are the same flag)."""
    return f"{flag.issue.repo}#{flag.issue.number}:{flag.form}"


@dataclass
class DoorReading:
    """One issue's door read (issue #1230; this module's
    docstring states the derivation whole): its face's
    first derivation record as read — a (kind, value) pair,
    ``("row", slug)`` or ``("none", reason)``, or None when
    no record stands on the face — judged against its
    board's carried map. ``door`` is the door the record
    resolves to, or an empty string when none resolves;
    ``exception`` is the exception class the record names
    (a declared doorless row's class among them), or an
    empty string; ``miss`` is the (kind, name) the record
    names that the map does not declare, or None;
    ``undecided`` marks a record naming a declared row the
    join has not decided. A BoardIssue's door read itself
    is None when the reading was not made — the board
    carries no map, or its map could not be read — a
    different fact from a reading that resolves nowhere."""

    record: tuple[str, str] | None
    door: str = ""
    exception: str = ""
    miss: tuple[str, str] | None = None
    undecided: bool = False


#: A wait declared with another issue as its subject — the
#: elsewhere form the bar reading blanks (this module's
#: docstring states the boundary).
_ELSEWHERE_RE = re.compile(
    r"(?i)#(\d+)\b[^.\n]{0,80}?\b(blocked\s+by|waiting\s+(?:on|for)|waits\s+on|held\s+for|gated\s+by)\b")


_ISSUE_BAR_RES = (
    re.compile(r"(?i)\bblocked[\s-]by\s+#(\d+)"),
    re.compile(r"(?i)\bgated\s+by\s+#(\d+)"),
)


_OTHER_BAR_RES = (
    re.compile(r"(?i)\bblocked\s+by\s+(?!#)"),
    re.compile(r"(?i)\bgated\s+by\s+(?!#)"),
    re.compile(r"(?i)\bblocked\s+on\b"),
    re.compile(r"(?i)\bwaiting\s+(on|for)\b"),
    re.compile(r"(?i)\bwaits\s+on\b"),
    re.compile(r"(?i)\bheld\s+for\b"),
    re.compile(r"(?i)\bhalted\s+under\b"),
    re.compile(r"(?i)\bstands\s+halted\b"),
    re.compile(r"(?i)\bawaiting\s+(a\s+)?verdict\b"),
    re.compile(r"(?i)\bneeds\s+a\s+design\s+decision\b"),
    re.compile(r"(?i)\bdesign\s+decision\s+(is\s+)?(owed|needed|pending)\b"),
    re.compile(r"(?i)\boperative\s+bar\b"),
)


@dataclass
class BlockerRef:
    """One native blocked-by link: the blocker's number in the
    issue's own repo, and its state as read."""

    number: int
    state: str  # open | closed


@dataclass
class BoardIssue:
    """One open issue as the reconciler reads it. ``blocked_by``
    is None when the issue's links were not read — a different
    fact from an empty tuple (read, and none stand). The
    grouping axis (issue #1181) reads two more facts the same
    way: ``milestone`` is the milestone's title, or an empty
    string when none stands; ``parent`` is the sub-issues
    read — None when it was not read, an empty tuple when
    read and no parent stands, a one-tuple carrying the
    parent's number in the issue's own repo. The narrowed
    axis (issue #1230) reads one more: ``door_read`` is the
    issue's DoorReading against its board's carried map —
    None when that reading was not made."""

    repo: str
    number: int
    title: str = ""
    state: str = "open"
    labels: tuple[str, ...] = ()
    body: str = ""
    comments: tuple[str, ...] = ()
    created_at: float = 0.0
    blocked_by: tuple[BlockerRef, ...] | None = None
    milestone: str = ""
    parent: tuple[int, ...] | None = None
    door_read: DoorReading | None = None

    @property
    def ref(self) -> str:
        return f"{self.repo}#{self.number}"

    def face_text(self) -> str:
        return "\n".join([self.body, *self.comments])


@dataclass
class ReconcileAct:
    issue: BoardIssue
    blockers: tuple[BlockerRef, ...]


@dataclass
class Flag:
    issue: BoardIssue
    form: str
    detail: str
    fingerprint: str


@dataclass
class BoardPlan:
    reconcile: list[ReconcileAct] = field(default_factory=list)
    flags: list[Flag] = field(default_factory=list)
    standing: list[BoardIssue] = field(default_factory=list)
    skipped: list[BoardIssue] = field(default_factory=list)


def named_bars(issue: BoardIssue, known: set[int]) -> tuple[set[int], bool]:
    """The bars the issue's face names, in the stated form of
    this module's docstring: the set of issue numbers declared
    as its bars, and whether a non-issue bar stands. Waits the
    face declares about other issues are blanked first (the
    elsewhere discipline this module states)."""
    text = issue.face_text()
    chars = list(text)
    for match in _ELSEWHERE_RE.finditer(text):
        if int(match.group(1)) != issue.number and int(match.group(1)) in known:
            for idx in range(match.start(), match.end()):
                if chars[idx] != "\n":
                    chars[idx] = " "
    text = "".join(chars)
    issue_bars: set[int] = set()
    for pattern in _ISSUE_BAR_RES:
        issue_bars.update(int(m.group(1)) for m in pattern.finditer(text))
    issue_bars.discard(issue.number)
    other = any(pattern.search(text) for pattern in _OTHER_BAR_RES)
    if not other:
        fields = parse_fields(text)
        other = bool(fields.get("bar") or fields.get("operative bar"))
    return issue_bars, other


def _fingerprint(issue: BoardIssue, form: str, issue_bars: set[int], other_bar: bool) -> str:
    blockers = ",".join(
        f"{b.number}:{b.state}" for b in sorted(issue.blocked_by or (), key=lambda b: b.number)
    )
    basis = "|".join([
        form,
        ",".join(sorted(issue.labels)),
        blockers,
        ",".join(str(n) for n in sorted(issue_bars)),
        "other-bar" if other_bar else "",
    ])
    return hashlib.sha1(basis.encode("utf-8")).hexdigest()[:12]


def _flag(issue: BoardIssue, form: str, detail: str, issue_bars: set[int], other_bar: bool) -> Flag:
    return Flag(issue=issue, form=form, detail=detail,
                fingerprint=_fingerprint(issue, form, issue_bars, other_bar))


def _age_words(seconds: float) -> str:
    if seconds < 48 * 3600:
        return f"{seconds / 3600:.0f} hours"
    return f"{seconds / 86400:.0f} days"
