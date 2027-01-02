from __future__ import annotations

"""The consumers' reads are the read layer's standing
views and the domain tables they compose — never a
journal, never a projection, never an outbound query.
A notice whose payload cannot be read in the
stated form is a dead letter: named in the
cycle's result, never silently skipped, and the wake
passes it (the anti-flattery rule the reconciler's
disposition carried into the Realizer: verdicts fire
on records, not on prose).

What stands here is the consumers and their proofs
only: no live consumer is swapped and no live database
is touched — standing the deployment's processes over
onto these forms, and standing the old layer's
consumers down, is the cutover's act (GR #1769), as is
the live subscription widening. GR #1730 stages from
here: its ingress route builds on the write side and
this consumption form, and its card carries the tie.
The draft's four open questions stand open; this build
settles none of them.
- **The board router — re-homed as
  :class:`BoardRouter`.** Its question — who a board
  event reaches — is a query over the domain tables:
  the holder join reads the issue row's claim columns
  through the read layer's standing views, the owning
  desk reads from the assignments table's relations
  otherwise. The landed derivation's two disciplines
  stand carried whole: the default (an unheld issue's
  event is addressed to the owning desk and reads as
  defaulted in its own refs — ``routed: no-holder``,
  the join ``no-holder-fallback`` — never
  indistinguishable from a held delivery) and the
  refusal (a derivation yielding an empty desk refuses
  by name and writes no row; an empty recipient is a
  defect in the pass, not a delivery). Dedupe is the
  outbox's standing read: a re-route of the same
  movement finds its row standing undelivered, keyed
  on the movement's own key in the row's refs, and
  writes no second row. Two of the landed table's
  clauses change their carrier, named here rather than
  dropped silently: a comment is not state in this
  layer and derives no routing (the write side's
  stated form), and a merge's orchestrator copy has no
  row to derive from — a desk that wants merge
  deliveries states a wiring condition, which is this
  design's answer to addressed standing interest.
  closing frees; a pull request's standing reaches its
  worker's desk on a merge and the owning desk
"""
from dataclasses import dataclass, field


@dataclass
class RouteResult:
    """One router cycle's record: the deliveries
    written (their outbox ids), the movements deduped
    against a standing row, the notices that routed
    nothing, the refusals (each named, no row written),
    and the wake's dead letters."""

    routed: list = field(default_factory=list)
    deduped: int = 0
    no_row: int = 0
    refusals: list = field(default_factory=list)
    dead_letters: list = field(default_factory=list)


@dataclass
class Correction:
    """One divergence the pass corrected: its class,
    the table and row it moved, and the ground the
    correction fired on — the record the pass's verdict
    stands on."""

    kind: str
    table: str
    row_id: int
    ground: str


@dataclass
class ReconcileResult:
    """One pass's record: every correction it made,
    named with its ground, and every standing condition
    it fired, named by its key. An empty pass corrected
    nothing, wrote nothing, and fired nothing."""

    corrections: list = field(default_factory=list)
    dead_letters: list = field(default_factory=list)
    fired: list = field(default_factory=list)


@dataclass
class CourseResult:
    """One course cycle's record (GR #1976): the
    subjects carried to a course, the refusals
    (subject and reason) that ended no-act, and the
    wake's dead letters the cycle passed."""

    cranked: list = field(default_factory=list)
    refused: list = field(default_factory=list)
    dead_letters: list = field(default_factory=list)


@dataclass
class ObservedDisposal:
    """One wake the disposal cycle ended no-act on
    its observed ground (GR #2179): the row, its
    kind, its subject, and the passed ground stated
    as its reason."""

    wake_id: int
    kind: str
    subject: str
    reason: str


@dataclass
class DisposalResult:
    """One disposal cycle's record (GR #2179): the
    wakes ended on their observed grounds, the rows
    a consuming act ended between the cycle's read
    and its write (their records stand as that act
    ended them), the rows left standing on grounds
    that have not passed, and the wake's dead
    letters."""

    disposed: list = field(default_factory=list)
    already_ended: int = 0
    standing: int = 0
    dead_letters: list = field(default_factory=list)


@dataclass
class LandingResult:
    """One landing cycle's record (GR #2188): the
    standing green grounds the act was cranked for
    (subject and the act's own answer), the cranks
    the act could not answer (subject and reason —
    unmarked, retried on the next movement), the
    standing open rows the cheap gate turned away,
    the standings the lag cure landed from the live
    record (GR #2926: subject and the state the
    record landed), the grounds deduped against this
    consumer's standing crank record, the post-merge leg's
    assignments (DD #3131: subject and the merge
    act's answer — assigned, none standing, or the
    derivation's own stand-down) and its refusals
    (subject and ground — unmarked, retried on the
    tree's next movement), and the wake's dead
    letters."""

    cranked: list = field(default_factory=list)
    refused: list = field(default_factory=list)
    not_green: int = 0
    cured: list = field(default_factory=list)
    deduped: int = 0
    assigned: list = field(default_factory=list)
    assignment_refused: list = field(default_factory=list)
    dead_letters: list = field(default_factory=list)


@dataclass
class ComposeResult:
    """One composition cycle's record (DD #3095;
    GR #2511): the standing grounds the act was
    cranked for (subject and the act's own answer),
    the cranks the act could not answer (subject and
    reason — unmarked, retried on the next movement),
    the standing open rows the cheap gate turned away
    (a repo outside the act's served scope, a draft),
    the grounds deduped against this consumer's
    standing crank record, the unarmed standings the
    arming gate turned away (GR #2884: counted where
    the head stands otherwise, and stated once per
    ground — subject and the statement — where the
    head stands settled red, the conjunction whose
    owed act is the arming), the preparation refusals
    stated on their pull requests' faces once per
    ground (in ``stated``, beside the conjunction's
    statements), the compose checkouts reaped for
    pull requests no longer standing open, and the
    wake's dead letters."""

    cranked: list = field(default_factory=list)
    refused: list = field(default_factory=list)
    gated: int = 0
    deduped: int = 0
    stated: list = field(default_factory=list)
    unarmed: int = 0
    reaped: list = field(default_factory=list)
    dead_letters: list = field(default_factory=list)


@dataclass
class RevivalResult:
    """One revival cycle's record (GR #2253): the
    revival candidates the cycle derived (their
    subjects, in the standing holds' order), the
    holds whose candidate already stood undisposed
    (the outbox's standing read deduped them), and
    the wake's dead letters."""

    derived: list = field(default_factory=list)
    deduped: int = 0
    dead_letters: list = field(default_factory=list)


@dataclass
class SweepResult:
    """One sweep cycle's record (GR #1579, slice 3):
    the pools it cranked (their names, in the pools'
    standing order), the outcomes the cranks
    recorded (passed and failed, summed over the
    cranked pools), and the wake's dead letters. A
    cycle with no pool due records nothing standing:
    both counts stand at zero and the pool list
    stands empty."""

    pools: list = field(default_factory=list)
    passed: int = 0
    failed: int = 0
    dead_letters: list = field(default_factory=list)


@dataclass
class AssignmentResult:
    """One assignment cycle's record (GR #1579,
    slice 4): the assignments landed (each its
    subject, its act, and the platform address it
    landed at), the refusals named (each leaving
    its entry unassigned for the next wake), and
    the wake's dead letters. A cycle with no
    candidate standing records nothing: both lists
    stand empty."""

    assigned: list = field(default_factory=list)
    refused: list = field(default_factory=list)
    dead_letters: list = field(default_factory=list)


@dataclass
class AreaWakeResult:
    """One area-wake cycle's record (GR #3145): the
    area the consumer stands seated on, the packets
    composed (at most one per cycle — the account
    read whole and the composed area view, with the
    burst's firings counted), the firings passed over
    named (each the area it named, or the absence it
    carried), and the wake's dead letters. A cycle
    whose wake names only other areas records no
    packet: the passed-over firings stand named and
    the packet list stands empty."""

    area: str = ""
    packets: list = field(default_factory=list)
    passed_over: list = field(default_factory=list)
    dead_letters: list = field(default_factory=list)


@dataclass
class CourseWakeResult:
    """One course-wake cycle's record (GR #3147): the
    course the consumer stands seated on, the packets
    composed (one per course the burst named as a
    subject — the course's list composed at the
    asking, with the burst's firings counted, and the
    course whose closure named it where a closure
    did), the firings passed over named (each the
    course it named, or the absence it carried), and
    the wake's dead letters. A cycle whose wake names
    only other courses records no packet: the
    passed-over firings stand named and the packet
    list stands empty."""

    course: str = ""
    packets: list = field(default_factory=list)
    passed_over: list = field(default_factory=list)
    dead_letters: list = field(default_factory=list)


@dataclass
class DocumentResult:
    """One Document worker cycle's record (GR #3032):
    the statements folded (each its statement id, its
    piece, and the section the fold stands as), the
    folds refused (each with its refusal's words —
    a statement that left the set between the read
    and the fold, named, never silently skipped),
    and the wake's dead letters. A cycle whose
    unfolded set stands empty records nothing: the
    lists stand empty."""

    folded: list = field(default_factory=list)
    refused: list = field(default_factory=list)
    dead_letters: list = field(default_factory=list)


@dataclass
class WiringResult:
    """One wiring pass's record: the conditions that
    fired (their trigger names), and the firings that
    failed (each with its error — the same error its
    trigger_fires row carries). A pass that matched
    nothing records nothing: both stand empty."""

    fired: list = field(default_factory=list)
    failures: list = field(default_factory=list)
    dead_letters: list = field(default_factory=list)


@dataclass
class ConditionRouteResult:
    """One condition-route cycle's record (GR #2893):
    the charges written (condition, key, desk, and
    the delivery's id, in the standing set's order),
    the instances deduped against a charge already
    standing under their source key, the instances
    no desk owns in the layer's naming (condition,
    key, and ground — no row written for them), and
    the wake's dead letters."""

    routed: list = field(default_factory=list)
    deduped: int = 0
    unrouted: list = field(default_factory=list)
    dead_letters: list = field(default_factory=list)


@dataclass
class DetectionResult:
    """One detection cycle's record (GR #3051): the
    detection wakes fired (the worker's key and the
    wake's id, in the standing set's order) and the
    instances deduped against a wake already standing
    for them."""

    fired: list = field(default_factory=list)
    deduped: int = 0


@dataclass
class DivergenceResult:
    """One divergence cycle's record (GR #3146): the
    divergence instances routed (each its grain, its
    key, the desk the routing derived, and the wake's
    id, in the derivation's order), the instances
    deduped against a wake already standing for them,
    and the instances no desk owns in the layer's
    naming (grain, key, and ground — no row written
    for them)."""

    routed: list = field(default_factory=list)
    deduped: int = 0
    unrouted: list = field(default_factory=list)


@dataclass
class Refilled:
    """One freed seat the loop filled: the worker whose
    finish freed it, the seat that took the refill, the
    grouping it took whole (its umbrella's ref), the
    members it stands on, and the Jobs the draw opened
    — one per member, in the record's order."""

    freed_worker: str
    seated_worker: str
    grouping_ref: str
    member_refs: tuple
    job_ids: tuple


@dataclass
class Unfilled:
    """One freed seat the loop left standing, with the
    reason named: its code and its plain words, the
    same words its outbox row carries."""

    freed_worker: str
    reason: str
    detail: str


@dataclass
class WakeDisposition:
    """One discharge wake the cycle disposed (GR
    #1890): the wake's row, the grouping it named, and
    the disposition it ended in — acted where the
    draw seated the grouping at this occasion, no-act
    with its reason where the grouping stands."""

    wake_id: int
    grouping_ref: str
    disposition: str
    reason: str


@dataclass
class RefillResult:
    """One refill cycle's record: the seats refilled,
    the seats left standing with their named reasons,
    the finishes that earned no row (each named, under
    the refusal discipline), the re-wakes deduped
    against a standing outcome, the notices that named
    no exit, the observed finishes the cycle answered
    (GR #2180), the candidates the standing-rows
    derivation ran the draw for (GR #2252), the
    discharge wakes the cycle disposed,
    and the wake's dead letters."""

    refilled: list = field(default_factory=list)
    unfilled: list = field(default_factory=list)
    refusals: list = field(default_factory=list)
    deduped: int = 0
    no_row: int = 0
    observed: int = 0
    derived: int = 0
    discharges: list = field(default_factory=list)
    dead_letters: list = field(default_factory=list)


#: The Priority field's threshold values, as the
#: field record states them: a grouping whose
#: umbrella or any member stands at either value on
#: its Priority field stands priority work, and
#: priority work alone takes the reserve seat (GR
#: #3187 — the judgment reads the field record,
#: issue_field_values, never the labels).
PRIORITY_VALUES = ("high", "critical")
