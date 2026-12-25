"""The board-state reconciler (issue #1140): triage labels and
links maintained by a mechanism, not by attention.

Triage state on a board decays by two deterministic paths.
**Discharge decay:** an issue closes, and nothing re-reads its
dependents — `blocked` labels outlive their bars (#1052's label
outlived #1051's closure; #1091's the same day). **Intake
decay:** a filing leaves its desk's hand without its state
whenever the filing act is the only act (#1123/#1124/#1128/
#1135 filed with no labels and no staging on their faces).
The cost is not tidiness: the pool-staffing signal (staffing.py)
reads the board's staging terms to name buildable heads, so a
stale `blocked` hides buildable work from the house's own
staffing mechanism. This module is the mechanism half of the
cure: a pure function of a board read that computes the
reconcile set and the flag set. An agent is woken only on the
flagged residue.

The board read, per open issue: its labels, its face (body and
comments), its created-at, and its native blocked-by links with
each blocker's state, read through GitHub's issue-dependencies
API. Native links on this board are same-repo; a blocker is
stated by its number in the issue's own repo. The read is
the staffing signal's board in the same terms — the wait labels
are ``conventions.WAIT_LABELS``, and a wait is carried the way
the lost-waits census (census.py) states it — so this
reconciler's notion of buildable and the staffing signal's
agree by construction.

**What counts as a bar named on the face.** A face names a bar
when its text — waits declared about *other* issues blanked
first — carries a wait declaration in the board's own forms.
The blanking is the elsewhere discipline the census
states, in this module's narrower form: only a wait
declared with another issue as its subject ("#501 is blocked
by #499") is blanked. The canonical object form — "blocked by
#N" — is the issue's own bar and is never blanked.

- an **issue bar**: ``blocked by #N`` or ``gated by #N``;
- a **non-issue bar**: ``blocked by`` / ``gated by`` not
  followed by a reference, ``blocked on``, ``waiting on/for``,
  ``waits on``, ``held for``, ``halted under``, ``stands
  halted``, ``awaiting (a) verdict``, ``needs a design
  decision``, ``the operative bar``, or a ``Bar:`` field line.

A bare ``#N`` reference in prose is not a named bar (#1052's
face references many issues and names no wait). Prose staging
("staged behind the release step") is not a wait declaration
(#1135 at filing named no bar, and the audit read it the same
way).

**The certain case** — the reconcile set. Every condition is
required; anything short of certainty falls to a flag, never
to an autocorrect. An open issue labelled `blocked`, with
`blocked` its only wait label, whose native blockers were
read, number at least one, and are all closed, and whose face
names no bar beyond those blockers themselves: its bar has
discharged and nothing else stands. The act removes the
`blocked` label and records itself on the face.

**The flag set** — judgment cases, stated by form:

- ``blocked-unnamed``: `blocked`, links read and empty, no bar
  named on the face (the #1135-at-filing form).
- ``spent-link``: blockers all closed, but the face names
  another bar — another issue, a non-issue bar, or another
  wait label standing — so the link is spent and the stated
  bar has moved on (the #941 form).
- ``untriaged-filing``: an open filing older than the grace
  window carrying no triage state — no label of any kind and
  no native link.

**The grouping axis** (issue #1181): the same decay on the
grouping half of triage state. The Author's standing rule
(2026-12-18): every body of work stands grouped — under a
milestone, its issues carrying the board's task-related
grouping — set at filing, not cured later; a family standing
bare is a triage defect of the same class as a stale blocked
label. The board read therefore also carries, per open
issue, its milestone (the title, or none standing) and its
parent (the sub-issues read, in the blocked-by read's form:
``None`` when the reading failed, an empty reading when read
and no parent stands).

**The narrowing (issue #1230).** As first built, the axis
grouped the boards by a substitute's vocabulary: labels in
the ``task:`` family (the signaling family's task groups)
and the ``row:`` family counted as an issue's grouping, and
as whole evidence that a family stood. Those names share
nothing with the map each board's repo carries —
``design/routes.yaml`` and its code-map, whose doors are
the addresses the rest of the system resolves work by.
The axis is re-pointed at that map, and narrowed to what
is truly board state. Per standing form:

- the reconcile set and the label/link flags
  (``blocked-unnamed``, ``spent-link``,
  ``untriaged-filing``) **survive unchanged** — spent
  links and unnamed blocks are board state, not
  vocabulary;
- ``grouping-no-milestone`` **survives, its evidence
  changed**: family standing is parentage alone — an open
  issue **stands in a family** when it is a sub-issue of
  an open umbrella (its parent stands open in the read)
  or is an umbrella (another open issue in the read names
  it as parent). A grouping label is no longer evidence
  of anything;
- ``grouping-no-task`` **retires**: its judgment and its
  evidence were the substitute's vocabulary entire. Its
  standing episodes in a caller's latch record simply
  never stand again, and clear as episodes do;
- the grouping rule's second half is judged in the map's
  terms by two new forms, below.

**The door read.** The board read also carries, per open
issue, the derivation of its face's record against its
board's carried map — a ``DoorReading``, or ``None`` when
the reading was not made (the board carries no map, or its
map could not be read): the axis judges no door fact on an
unread map, as it judges no link on an unread reading. The
derivation is the settled grammar's, judged the way the
status packet's door axis judges it: the face's first
derivation record — ``Row (predicted): <row>`` naming a
code-map row, joined to a door by the routes' declared
``systems:``; ``Row: none — door:<name>`` naming a door
outright; ``Row: none — <reason>`` naming an exception
class, which stands as the issue's area, never a guessed
door. A record naming a declared row the join has not
decided stands **undecided** — the map check's finding to
name, not this axis's to guess past. A record naming a
row the code-map does not declare, or a door the routes
do not declare, is a **miss**. The new flag forms:

- ``grouping-no-milestone``: an open issue standing in a
  family, by the parentage evidence above, carrying no
  milestone — the family member unmilestoned, and the
  open umbrella carrying no milestone (the occasion's own
  specimen: the signal family stood bare, the umbrella
  included, until the Author named it).
- ``grouping-no-door``: an open issue standing in a
  family or carrying its milestone, whose derivation
  resolves to no door — no record stands on its face, or
  its record names a row the board's map (carrying no
  code-map) cannot resolve — and names no exception,
  where its body of work carries the map's grouping: a
  milestone-mate (another open issue under the same
  milestone) or a sibling (another sub-issue of the same
  open umbrella) carries a record resolving to a door.
  Where no member of its body resolves to a door, the
  check reads the family's practice and does not impose
  one. A record naming an exception class, a declared
  doorless row, or an undecided row is not judged here:
  each names its area or stands as the map check's
  finding, in the derivation's own terms.
- ``grouping-undeclared-door``: the issue's record names
  a row or a door its board's map does not declare (the
  derivation's miss). No family evidence is needed: the
  record itself is the claim, and it fails against the
  map. Tree-side map defects — an unrouted doc, an
  unmapped file, an undecided row — are the map checks'
  findings, not this axis's; this form judges the
  board-side record only.

The board's own forms bound the axis: **the umbrella
itself is exempt from ``grouping-no-door``** — the
family's head is the family, as it stood exempt from the
retired form — but not from ``grouping-no-milestone``,
and no issue is exempt from
``grouping-undeclared-door``: a record naming an
undeclared door is wrong whoever carries it. An issue
draws at most one grouping flag per run, in the order
undeclared-door, no-milestone, no-door: a record that
fails against the map is the sharpest fact, a bare family
next, a grouping standing nowhere last. Parentage
membership requires the parent open in the read; a
sub-issue of a closed umbrella is judged on its own
record alone. Where the parent reading failed, parentage
evidence is not claimed: the issue is judged on its own
record, and a record showing no family draws no grouping
flag — the grouping axis never flags on a guess. The
grouping judgment shares the grace window: it judges an
absence the filing act itself completes, so a filing
inside the window is an in-flight filing, not decay. The
grouping pass judges every open issue the reconcile set
does not act on this run — an issue already flagged on
the label/link axis can carry a grouping flag beside it,
each form its own episode — and the reconciler flags, it
does not assign: which milestone or door an issue belongs
to stays the desk's judgment.

The grace window is stated at 24 hours
(``DEFAULT_GRACE_SECONDS``): a filing is staged in the filing
act or within the working day under the desk's intake
discipline; a full day with no state is decay, not an
in-flight filing. A caller may state its own window.

A blocked issue whose links could not be read is **not
judged**: it is counted among the skipped readings, never
reconciled and never flagged on a guess. A blocked issue with
any blocker still open stands. A blocked issue with no links
whose face names its bar stands — a carried wait in the
board's own terms (the #941 form after the desk's cure).

**Compute and apply are separate, stated acts.** This
module computes; the command (commands.py) reports the plan by
default and applies it only under ``--apply``: the reconcile
set's label removals and act records, and the label/link
flags posted on their faces. Each posted flag carries a
fingerprint of the state it was computed from, carried in a
marker comment on the flag itself; an apply run does not
re-post a flag whose fingerprint already stands on the face,
so a cadence can re-run without spamming faces — a changed
state yields a new fingerprint and a new flag. The wake
sources (issue-close events, a cadence) are the deployment's
concern; the core is woken, it does not watch. The apply hand
is a two-method protocol (remove a label, post a comment) so
the whole act is testable against a fixture board.

**The grouping axis's flags are journal-carried (issue
#1368).** The face posts were the grouping flags' costliest
form: a cycle's grouping flags are a pure function of current
board state, and posting them per cycle — the comment-traffic
audit counted 838 reconciler flag comments in 24 hours, 694
of them the one grouping kind — spent the house's shared
content budget on machinery talking to itself. The grouping
flags' reader is the house, and the house reads the journal:
since issue #1181 they have fired there through flagemit's
emission (`triage.flagged`, latched per episode) beside the
roadmap axis's kinds, which never posted at all. The apply
act therefore does not post a grouping flag: it reports the
flag as carried by the journal, and the journal episode —
fired once, latched while it stands, closed when it clears,
a recurrence a new episode — is its standing state. A caller
that journals nothing (a hand run of the command with no
journal named) states so, and the faces carry the grouping
flags as before: no run silently drops a flag. The face post
survives as **the named human exception**: a caller names a
grouping flag — its board, issue, and form — as one that
must reach a human, and it posts once under the fingerprint
discipline and stands, its journal episode carrying the
standing state; the exception is named per run, never a
default, and the standing deployment names none.

**The filing axis — the Acceptance birth check (issue
#1413).** The filing form (protocol/filing.md) carries one more
required piece of state, checked by this same family: a
filing's body carries a `## Acceptance` head — its done-when,
a checkable completion statement — and a filing without one
is an unfinished filing. Until this issue the check was a
stated discipline with no machinery: nothing in the family
read the head. The axis is one flag form:

- ``filing-no-acceptance``: an open filing past the grace
  window whose body carries no `## Acceptance` head, or
  whose head stands empty — the head's section (its lines
  up to the next heading of the same or a higher level)
  carries no statement. The head is read in the body alone:
  the filing act is the body's act, and a head supplied
  later in a comment is a cure recorded, not the filing
  standing whole — the flag clears on the run that reads
  the head standing in the body.

The judgment shares the family's disciplines whole: the
grace window (a filing inside it is in flight, not
unfinished), the reconcile set's acts exempt the issue this
run (the run's business is the discharge; the filing axis
judges on the next read), and a filing flag stands beside a
label/link or grouping flag on the same issue, each form its
own episode. The fingerprint is the judged state — the form
and which way the head fails (absent, or standing empty) —
so a cure that changes the failure's shape is a new
fingerprint, and the head standing clears the flag outright.

**The declarations read (issues #1517, #1564).** The
filing axis reads two more records a face can carry, in the
conventions' field grammar (``conventions.parse_fields`` —
the `key: value` lines the claim, successor, proof and
decision records already stand in):

- a **dependents declaration** (issue #1517): a
  ``Dependents:`` field naming, by reference, the work
  that depends on the filing — the dependents the filing
  act names as the block's reach. The flag form is
  ``dependents-unwired``: an open filing past the grace
  window declaring dependents, where a declared dependent
  stands open in the same read and its native blocked-by
  links — read, not guessed — do not name this filing.
  A declared dependent that does not stand open in the
  read is not judged (its wiring is history, not board
  state), and a dependent whose links were not read is
  skipped, never judged, in the family's standing
  discipline. The links standing clears the flag
  outright.
- a **disposition record** (issue #1564): a
  ``Disposition:`` field on an audit finding — a filing
  carrying the board's ``audit`` label — stating what the
  finding became: ``acted`` (with the act's address),
  ``deferred`` (with its condition), or ``dead`` (with
  the reason). *Filed* is not a disposition. The flag
  form is ``finding-no-disposition``: an open,
  audit-labelled filing past the grace window whose face
  declares no disposition, or whose declaration names
  none of the three kinds. A deferral's condition is
  prose: the machinery flags the missing or unkinded
  record, and the desk reads conditions. The disposition
  standing in a kind clears the flag outright.

The two forms share the filing axis's disciplines whole —
the grace window, the reconcile set's exemption, a flag
beside the other axes' flags, each form its own episode —
and their fingerprints are the judged state: the declared
and unwired sets for the one, the way the record fails
(absent, or naming no kind) for the other, so a cure that
changes the failure's shape is a new fingerprint.

**The filing flags are journal-carried, on the #1368
precedent.** Their reader is the house, as the grouping
flags' is; each is a pure function of current board state,
recomputed every cycle, and a face post per cycle would
spend the shared content budget on the same machinery
talking to itself that #1368 moved off the faces. They
therefore stand in the journal-carried set beside the
grouping forms, under the same terms: the named human
exception can post one once, a caller that journals nothing
states so and the faces carry them, and flagemit's emission
fires their `triage.flagged` episodes like any other flag's.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field

from .conventions import WAIT_LABELS, parse_fields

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


def _grouping_fingerprint(issue: BoardIssue, form: str) -> str:
    """A grouping flag's fingerprint: the state it was
    computed from on the grouping axis — the issue's
    milestone, its parent as read, and its door read as
    read (issue #1230: labels are no longer grouping
    evidence, so they no longer enter the basis). A changed
    grouping state yields a new fingerprint and a new flag,
    in the standing fingerprint discipline."""
    parent = ",".join(str(n) for n in (issue.parent or ())) \
        if issue.parent is not None else "unread"
    reading = issue.door_read
    if reading is None:
        door_basis = "door:unread"
    else:
        record = ":".join(reading.record) if reading.record else "none"
        miss = ":".join(reading.miss) if reading.miss else ""
        door_basis = "|".join([
            f"record:{record}",
            f"door:{reading.door}",
            f"exception:{reading.exception}",
            f"miss:{miss}",
            "undecided" if reading.undecided else "",
        ])
    basis = "|".join([
        form,
        f"milestone:{issue.milestone}",
        f"parent:{parent}",
        door_basis,
    ])
    return hashlib.sha1(basis.encode("utf-8")).hexdigest()[:12]


def _grouping_flag(issue: BoardIssue, form: str, detail: str) -> Flag:
    return Flag(issue=issue, form=form, detail=detail,
                fingerprint=_grouping_fingerprint(issue, form))


def _grouping_pass(issues: list[BoardIssue], plan: BoardPlan, now: float,
                   grace_seconds: float) -> None:
    """The grouping axis (issue #1181, narrowed by #1230;
    this module's docstring states the naming whole).
    Judges every open issue the reconcile set does not act
    on this run, on the family facts and the door facts the
    one read carries; a flagged issue leaves the standing
    set, an issue already flagged on the label/link axis
    keeps that flag and may carry a grouping flag beside
    it."""
    acted = {id(act.issue) for act in plan.reconcile}
    open_by_repo: dict[str, list[BoardIssue]] = {}
    for issue in issues:
        if issue.state == "open":
            open_by_repo.setdefault(issue.repo, []).append(issue)
    for repo_issues in open_by_repo.values():
        open_numbers = {i.number for i in repo_issues}
        umbrellas = {
            i.parent[0] for i in repo_issues if i.parent and i.parent[0] in open_numbers
        }
        # The bodies of work that carry the map's grouping:
        # a milestone or an umbrella under which some open
        # member's record resolves to a door.
        door_milestones = {
            i.milestone for i in repo_issues
            if i.milestone and i.door_read is not None and i.door_read.door
        }
        door_parents = {
            i.parent[0] for i in repo_issues
            if i.parent and i.parent[0] in open_numbers
            and i.door_read is not None and i.door_read.door
        }
        for issue in repo_issues:
            if id(issue) in acted:
                continue
            if now - issue.created_at <= grace_seconds:
                continue  # an in-flight filing, not decay (the shared grace)
            is_umbrella = issue.number in umbrellas
            parent = issue.parent[0] if issue.parent else None
            sub_of_open = parent is not None and parent in open_numbers
            in_family = is_umbrella or sub_of_open
            reading = issue.door_read
            flag: Flag | None = None
            if reading is not None and reading.miss is not None:
                kind, name = reading.miss
                flag = _grouping_flag(
                    issue, FLAG_GROUPING_UNDECLARED_DOOR,
                    f"its derivation record names the {kind} `{name}`, which "
                    "its board's carried map does not declare: the record "
                    "claims a grouping the map does not carry, and the "
                    "issue's address resolves nowhere until the record or "
                    "the map is cured")
            elif in_family and not issue.milestone:
                kin = []
                if is_umbrella:
                    kin.append("it heads a family (an open sub-issue names it as parent)")
                if sub_of_open:
                    kin.append(f"it stands under the open umbrella #{parent}")
                flag = _grouping_flag(
                    issue, FLAG_GROUPING_NO_MILESTONE,
                    "the issue stands in a family — " + "; ".join(kin) +
                    " — but carries no milestone: the family stands bare on the "
                    "milestone axis, and which milestone it belongs to stands "
                    "nowhere on the board")
            elif (not is_umbrella and reading is not None
                  and not reading.door and not reading.exception
                  and not reading.undecided
                  and (issue.milestone or sub_of_open)):
                kin = []
                if issue.milestone and issue.milestone in door_milestones:
                    kin.append(f"its milestone-mates under `{issue.milestone}` "
                               "carry records resolving to doors of the "
                               "board's carried map")
                if parent is not None and parent in door_parents:
                    kin.append(f"its siblings under the open umbrella #{parent} "
                               "carry records resolving to doors of the "
                               "board's carried map")
                if kin:
                    if reading.record is None:
                        own = ("no derivation record stands on its face, so "
                               "no door of the map resolves for it")
                    else:
                        own = (f"its record names the row `{reading.record[1]}`, "
                               "which the board's map — carrying no code-map — "
                               "cannot resolve to a door")
                    flag = _grouping_flag(
                        issue, FLAG_GROUPING_NO_DOOR,
                        "the issue stands in a body of work — " + "; ".join(kin) +
                        " — but " + own + ": its grouping stands nowhere in "
                        "the map's terms")
            if flag is not None:
                plan.flags.append(flag)
                if issue in plan.standing:
                    plan.standing.remove(issue)


#: The Acceptance head's own line: a level-2 heading naming
#: it, in the filing form's stated shape (protocol/filing.md).
_ACCEPTANCE_HEAD_RE = re.compile(r"(?i)^\s{0,3}##\s+Acceptance\s*#*\s*$")

#: A heading of the same or a higher level ends the head's
#: section.
_SECTION_END_RE = re.compile(r"^#{1,2}\s")


def acceptance_head(body: str) -> str | None:
    """The filing's Acceptance head as read in its body
    (issue #1413): None when no `## Acceptance` head stands,
    otherwise the head's section — the lines after the head
    up to the next heading of the same or a higher level —
    joined and stripped, which is empty when the head stands
    empty. The body alone is read: the filing act is the
    body's act."""
    lines = body.splitlines()
    for idx, line in enumerate(lines):
        if _ACCEPTANCE_HEAD_RE.match(line):
            section: list[str] = []
            for following in lines[idx + 1:]:
                if _SECTION_END_RE.match(following):
                    break
                section.append(following)
            return "\n".join(section).strip()
    return None


def _filing_fingerprint(issue: BoardIssue, form: str, head_state: str) -> str:
    """A filing flag's fingerprint: the judged state — the
    form and which way the head fails (absent, or standing
    empty). The head standing clears the flag outright, so
    no third state stands."""
    basis = "|".join([form, f"acceptance:{head_state}"])
    return hashlib.sha1(basis.encode("utf-8")).hexdigest()[:12]


def _filing_pass(issues: list[BoardIssue], plan: BoardPlan, now: float,
                 grace_seconds: float) -> None:
    """The filing axis — the Acceptance birth check (issue
    #1413; this module's docstring states the form whole).
    Judges every open issue the reconcile set does not act
    on this run, on the one fact its body carries; a flagged
    issue leaves the standing set, and a filing flag may
    stand beside the other axes' flags on the same issue."""
    acted = {id(act.issue) for act in plan.reconcile}
    for issue in issues:
        if issue.state != "open":
            continue
        if id(issue) in acted:
            continue
        if now - issue.created_at <= grace_seconds:
            continue  # an in-flight filing, not an unfinished one
        head = acceptance_head(issue.body)
        if head is None:
            state, detail = "absent", (
                f"filed {_age_words(now - issue.created_at)} ago carrying no "
                "`## Acceptance` head in its body — the filing's done-when "
                "stands nowhere on its face, and the filing stands unfinished "
                "until the head stands")
        elif not head:
            state, detail = "empty", (
                "its `## Acceptance` head stands in its body but carries no "
                "statement — a head that states nothing checks nothing, and "
                "the filing stands unfinished until the head states its "
                "done-when")
        else:
            continue
        plan.flags.append(Flag(
            issue=issue, form=FLAG_FILING_NO_ACCEPTANCE, detail=detail,
            fingerprint=_filing_fingerprint(issue, FLAG_FILING_NO_ACCEPTANCE,
                                            state)))
        if issue in plan.standing:
            plan.standing.remove(issue)


#: The references a dependents declaration names, in the
#: declaration's own order.
_DEPENDENT_REF_RE = re.compile(r"#(\d+)")

#: The disposition kinds (issue #1564): what a finding
#: became, in the record's first word.
DISPOSITION_KINDS = ("acted", "deferred", "dead")


def declared_dependents(issue: BoardIssue) -> tuple[int, ...] | None:
    """The dependents the filing's face declares (issue
    #1517): the numbers its `Dependents:` field names, in
    the field's order — None when no such field stands on
    the face, an empty tuple when the field stands and
    names none. The field is read on the face (body and
    comments), where the conventions' records live."""
    raw = parse_fields(issue.face_text()).get("dependents")
    if raw is None:
        return None
    numbers: list[int] = []
    for match in _DEPENDENT_REF_RE.finditer(raw):
        number = int(match.group(1))
        if number != issue.number and number not in numbers:
            numbers.append(number)
    return tuple(numbers)


def declared_disposition(issue: BoardIssue) -> str | None:
    """The disposition the finding's face declares (issue
    #1564): the kind its `Disposition:` field names —
    one of DISPOSITION_KINDS — or None when no such field
    stands on the face, or an empty string when the field
    stands and names none of the kinds (a record present
    but incomplete is a finding, in the conventions'
    terms)."""
    raw = parse_fields(issue.face_text()).get("disposition")
    if raw is None:
        return None
    match = re.match(r"[A-Za-z]+", raw.strip())
    kind = match.group(0).lower() if match else ""
    return kind if kind in DISPOSITION_KINDS else ""


def _declarations_fingerprint(issue: BoardIssue, form: str, basis: str) -> str:
    """A declarations flag's fingerprint: the judged state —
    the form and the failure's shape as the pass states it
    in its basis (the declared and unwired sets, or the way
    the disposition record fails). A changed state yields a
    new fingerprint and a new flag."""
    return hashlib.sha1("|".join([form, basis]).encode("utf-8")).hexdigest()[:12]


def _declarations_pass(issues: list[BoardIssue], plan: BoardPlan, now: float,
                       grace_seconds: float) -> None:
    """The declarations read — the filing axis's second
    judgment (issues #1517, #1564; this module's docstring
    states the forms whole). Judges every open issue the
    reconcile set does not act on this run, on the two
    declared records its face can carry; a flagged issue
    leaves the standing set, and a declarations flag may
    stand beside the other axes' flags on the same issue."""
    acted = {id(act.issue) for act in plan.reconcile}
    open_by_number: dict[tuple[str, int], BoardIssue] = {}
    for issue in issues:
        if issue.state == "open":
            open_by_number[(issue.repo, issue.number)] = issue
    for issue in issues:
        if issue.state != "open":
            continue
        if id(issue) in acted:
            continue
        if now - issue.created_at <= grace_seconds:
            continue  # an in-flight filing, not decay (the shared grace)
        flags: list[Flag] = []
        declared = declared_dependents(issue)
        if declared:
            unwired: list[int] = []
            for number in declared:
                dependent = open_by_number.get((issue.repo, number))
                if dependent is None:
                    continue  # not standing open in the read: not judged
                if dependent.blocked_by is None:
                    continue  # links unread: skipped, never judged
                if issue.number not in {b.number for b in dependent.blocked_by}:
                    unwired.append(number)
            if unwired:
                named = ", ".join(f"#{n}" for n in unwired)
                flags.append(Flag(
                    issue=issue, form=FLAG_DEPENDENTS_UNWIRED,
                    detail=(
                        f"the filing declares dependents ({named}) whose native "
                        "blocked-by links — read on this run — do not name this "
                        "issue: the block the filing act names stands nowhere as "
                        "data, and the dependents stand unwired until the links "
                        "stand or the declaration is cured"),
                    fingerprint=_declarations_fingerprint(
                        issue, FLAG_DEPENDENTS_UNWIRED,
                        "declared=" + ",".join(str(n) for n in declared)
                        + ";unwired=" + ",".join(str(n) for n in unwired))))
        if "audit" in issue.labels:
            disposition = declared_disposition(issue)
            if disposition is None:
                state, detail = "absent", (
                    f"an audit finding filed {_age_words(now - issue.created_at)} "
                    "ago carrying no disposition on its face — filed is not a "
                    "disposition: what the finding became (acted, with the act's "
                    "address; deferred, with its condition; dead, with the "
                    "reason) stands nowhere, and its lifecycle stands unrecorded "
                    "until one does")
            elif not disposition:
                state, detail = "unkinded", (
                    "its face carries a disposition field whose statement names "
                    "none of the disposition kinds — acted, deferred, or dead "
                    "stands nowhere in it, and the finding's lifecycle stands "
                    "unrecorded until the record names its kind")
            else:
                state, detail = "", ""
            if state:
                flags.append(Flag(
                    issue=issue, form=FLAG_FINDING_NO_DISPOSITION, detail=detail,
                    fingerprint=_declarations_fingerprint(
                        issue, FLAG_FINDING_NO_DISPOSITION,
                        f"disposition:{state}")))
        for flag in flags:
            plan.flags.append(flag)
        if flags and issue in plan.standing:
            plan.standing.remove(issue)


def _age_words(seconds: float) -> str:
    if seconds < 48 * 3600:
        return f"{seconds / 3600:.0f} hours"
    return f"{seconds / 86400:.0f} days"


def reconcile_board(issues: list[BoardIssue], now: float,
                    grace_seconds: float = DEFAULT_GRACE_SECONDS) -> BoardPlan:
    """Judge one board read. Pure: the same read and clock give
    the same plan. Open issues only are judged; a closed record
    in the read is not the reconciler's business."""
    plan = BoardPlan()
    known_by_repo: dict[str, set[int]] = {}
    for issue in issues:
        known_by_repo.setdefault(issue.repo, set()).add(issue.number)
    for issue in issues:
        if issue.state != "open":
            continue
        labels = set(issue.labels)
        if "blocked" in labels:
            if issue.blocked_by is None:
                plan.skipped.append(issue)
                continue
            blockers = issue.blocked_by
            issue_bars, other_bar = named_bars(issue, known_by_repo[issue.repo])
            other_labels = sorted(labels & (set(WAIT_LABELS) - {"blocked"}))
            if not blockers:
                if other_bar or issue_bars or other_labels:
                    plan.standing.append(issue)  # a carried wait: the face names its bar
                else:
                    plan.flags.append(_flag(
                        issue, FLAG_BLOCKED_UNNAMED,
                        "the `blocked` label stands with no native blocker and no bar "
                        "named on its face — the wait's object stands nowhere on the board",
                        issue_bars, other_bar))
                continue
            if any(b.state != "closed" for b in blockers):
                plan.standing.append(issue)  # a live bar stands
                continue
            extra = sorted(issue_bars - {b.number for b in blockers})
            if not extra and not other_bar and not other_labels:
                plan.reconcile.append(ReconcileAct(issue=issue, blockers=blockers))
                continue
            beyond = []
            if extra:
                beyond.append("the face names " + ", ".join(f"#{n}" for n in extra) + " as a bar")
            if other_bar:
                beyond.append("the face names a bar that is not an issue")
            if other_labels:
                beyond.append("the wait label(s) " + ", ".join(f"`{lbl}`" for lbl in other_labels) + " also stand")
            closed = ", ".join(f"#{b.number}" for b in blockers)
            plan.flags.append(_flag(
                issue, FLAG_SPENT_LINK,
                f"every native blocker is closed ({closed}), so the link is spent, but "
                + "; ".join(beyond) + " — the stated bar has moved on from the link",
                issue_bars, other_bar))
            continue
        if not labels:
            if issue.blocked_by is None:
                plan.skipped.append(issue)
                continue
            if not issue.blocked_by and now - issue.created_at > grace_seconds:
                plan.flags.append(_flag(
                    issue, FLAG_UNTRIAGED_FILING,
                    f"filed {_age_words(now - issue.created_at)} ago carrying no label "
                    "and no native link — no triage state stands on its face past the "
                    "grace window",
                    set(), False))
                continue
        plan.standing.append(issue)
    _grouping_pass(issues, plan, now, grace_seconds)
    _filing_pass(issues, plan, now, grace_seconds)
    _declarations_pass(issues, plan, now, grace_seconds)
    return plan


def reconcile_record(act: ReconcileAct) -> str:
    """The act's record, posted on the issue's face when the
    reconcile set is applied."""
    closed = ", ".join(f"#{b.number}" for b in act.blockers)
    return (
        "Board-state reconciler: the `blocked` label stood after its bar discharged — "
        f"every native blocker is closed ({closed}) and this face names no other bar. "
        "The label is removed; the issue stands buildable in the board's own terms. "
        "If another bar stands that this face does not name, restate it on the face "
        "and re-apply the label."
    )


def flag_marker(flag: Flag) -> str:
    return f"board-state-flag:{flag.form}:{flag.fingerprint}"


def flag_record(flag: Flag) -> str:
    """A flag's text, posted on the issue's face when the plan
    is applied. The marker comment carries the fingerprint the
    next apply run reads to leave a standing flag unrepeated."""
    return (
        f"Board-state reconciler — flag `{flag.form}`: {flag.detail}.\n\n"
        "Flagged for the desk's cure; the reconciler changes nothing here.\n"
        f"<!-- {flag_marker(flag)} -->"
    )


def flag_standing(issue: BoardIssue, flag: Flag) -> bool:
    """Whether this flag (same form, same fingerprint) already
    stands on the issue's face."""
    marker = flag_marker(flag)
    return any(marker in body for body in issue.comments)


def board_issue(record, blockers: tuple[BlockerRef, ...] | None,
                parents: tuple[int, ...] | None = None,
                door_read: DoorReading | None = None) -> BoardIssue:
    """Assemble one BoardIssue from a sources.IssueRecord, its
    blocked-by read (None when the read failed), its
    parent read (None when the read was not made or failed —
    the grouping axis then claims no parentage evidence),
    and its door read (None when the read was not made —
    the grouping axis then judges no door fact)."""
    return BoardIssue(
        repo=record.repo, number=record.number, title=record.title,
        state=record.state, labels=tuple(record.labels), body=record.body or "",
        comments=tuple(c.body for c in record.comments),
        created_at=record.created_at, blocked_by=blockers,
        milestone=getattr(record, "milestone", "") or "",
        parent=parents,
        door_read=door_read,
    )


def read_board(github, blocked_by_of, repos: list[str], parent_of=None,
               door_of=None) -> list[BoardIssue]:
    """Assemble the board read: the open set from the GitHub
    source, each issue's native links from ``blocked_by_of``
    (a callable (repo, number) -> tuple[BlockerRef, ...], or
    None when that issue's links could not be read), and —
    when ``parent_of`` is given — each issue's parent from it
    (a callable (repo, number) -> tuple[int, ...], or None
    when that issue's parent could not be read). Without a
    parent read the grouping axis judges parentage nowhere.
    When ``door_of`` is given — a callable (repo, record) ->
    DoorReading, or None when that issue's door read could
    not be made — each issue carries its door read; without
    one the grouping axis judges door facts nowhere."""
    issues: list[BoardIssue] = []
    for repo in repos:
        for record in github.issues(repo):
            if record.state != "open":
                continue
            parents = parent_of(repo, record.number) if parent_of is not None else None
            door_read = door_of(repo, record) if door_of is not None else None
            issues.append(board_issue(
                record, blocked_by_of(repo, record.number), parents, door_read))
    return issues


def plan_lines(plan: BoardPlan) -> list[str]:
    """The plan in the house's report form: one line per act or
    flag, the standing and skipped readings counted."""
    lines: list[str] = []
    for act in plan.reconcile:
        closed = ", ".join(f"#{b.number}" for b in act.blockers)
        lines.append(
            f"RECONCILE {act.issue.ref} — the `blocked` label stands after its bar "
            f"discharged (blockers closed: {closed}; no other bar named on its face)")
    for flag in plan.flags:
        lines.append(f"FLAG {flag.issue.ref} [{flag.form}] — {flag.detail}")
    lines.append(
        f"{len(plan.standing)} standing, {len(plan.skipped)} skipped (links unread)")
    return lines


def apply_plan(plan: BoardPlan, hand, *,
               journal_forms: frozenset = JOURNAL_FLAG_FORMS,
               face_exceptions: frozenset = frozenset()) -> list[str]:
    """Apply a plan through a board hand — an object with
    ``remove_label(repo, number, label)`` and ``comment(repo,
    number, body)``. The reconcile set is acted; flags are
    posted unless their fingerprint already stands on the
    face. A flag whose form stands in ``journal_forms`` is
    not posted: the journal carries it (issue #1368 — the
    grouping forms, and issue #1413's filing form, by
    default), and the act reports it as carried. A
    journal-carried flag named in
    ``face_exceptions`` (flag keys, in flag_key's form) is
    the human exception: it posts once under the fingerprint
    discipline and stands. A caller that journals nothing
    passes an empty ``journal_forms`` and the faces carry
    every flag, as they did before the move. Returns the
    acts' report lines."""
    lines: list[str] = []
    for act in plan.reconcile:
        hand.remove_label(act.issue.repo, act.issue.number, "blocked")
        hand.comment(act.issue.repo, act.issue.number, reconcile_record(act))
        lines.append(f"applied: {act.issue.ref} — `blocked` removed, the act recorded on its face")
    for flag in plan.flags:
        if flag.form in journal_forms and flag_key(flag) not in face_exceptions:
            lines.append(f"flag carried by the journal: {flag.issue.ref} "
                         f"[{flag.form}] — its episode stands in the "
                         "journal, not on this face")
            continue
        if flag_standing(flag.issue, flag):
            lines.append(f"flag already standing: {flag.issue.ref} [{flag.form}]")
            continue
        hand.comment(flag.issue.repo, flag.issue.number, flag_record(flag))
        if flag.form in journal_forms:
            lines.append(f"flag posted (the human exception): "
                         f"{flag.issue.ref} [{flag.form}]")
        else:
            lines.append(f"flag posted: {flag.issue.ref} [{flag.form}]")
    return lines
