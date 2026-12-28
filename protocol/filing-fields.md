# Filing — board fields (families, waits, grouping, posture, severity)

Part of [filing.md](filing.md).

## Families stand as sub-issue membership

A body of work with parts is a family, and a family stands
as **sub-issue membership under its parent** — the native
sub-issues relation, never a list of numbers in a body. The
platform computes the parent's completion rollup from the
membership; a parent named only in prose shows no progress
because its children are mentions, not members.

What earns a sub-issue: a piece of the parent's job that
can land or be verdicted separately, be claimed by a
different seat, or block the parent's completion on its own
schedule. What stays a task-list item in the parent's body:
steps inside one seat's one session — no labels, no claims,
no dependencies of their own. A task item that acquires a
done-when someone must verify separately, a wait, a
different owner, or a life past its session is promoted to
a sub-issue (or an issue) in the act, as a conversion, not
as a new filing beside the old item.

## Waits stand as blocked-by links

A wait stands as a **native blocked-by link** to the issue
waited on — the platform's dependency relation, readable as
data. The `blocked` label may stand beside the link; it
never stands instead of it. A wait on a non-issue bar (a
verdict owed, a design decision, an external condition) is
named on the face in the board's own bar forms and carries
the board's wait label for its kind (`blocked`,
`needs-design-decision`, `awaiting-verdict`,
`waiting-external`).

Dependencies attach only at issue grain: a blocked task
item cannot say so in data, so a step that gains a wait is
promoted in the act (above). When the last blocker closes,
the wait has discharged; the reconciler removes the spent
`blocked` label itself in the certain case, and the desk
cures the rest on the flags below.

## Grouping stands in the milestone field

Every body of work stands under a **milestone, in the
native milestone field**, with its roadmap lines standing
where the status flow reads them and its task grouping set
at filing. A milestone carried as a label, with the field
empty, is not carried: machines read fields, and a grouping
in the wrong field is a grouping that does not exist. The
board's task labels and the derivation record's door are
the grouping's other half, in the map's terms — the door a
door in the repo's routes, the unit carrying jobs.

## Posture stands as a label

A second label family names not a wait but the worker's
posture toward the work — commissioned-form work, whose
seat is commissioned by its own act and never drawn from
a pool. The derivations read the family as its own state:
a posture-labelled issue is never build work awaiting a
seat, and no pool's draw seats it. The family:

- **`audit`** — worked read-only under the investigation
  protocol by Audit workers (no slot drawn); ends at a
  filing. An Audit worker's hold is the read-only form:
  no worktree, no build resources, no seat against any
  pool's order.
- **`blind`** — the input-quarantined run: worker input
  is the minimal brief only; the face is output until
  the run ends. A blind commission's brief carries the
  task in the Author's terms, the verifiable anchor
  facts, the standard to test against by path, and the
  method rulings that bind the method without naming
  the findings — and nothing else. The issue's face is
  the house's record and the run's output surface; it
  is never the worker's input, and a brief that points
  the worker at the issue is not a blind brief — the
  brief's author checks it against that rule before
  dispatch. While the run is live, no chair posts
  framing commentary to the face, and the run's
  standing is read from its seat, not from face
  movement: a quiet face is the protocol working, not
  a stall.

## Verification stands as a label

A third label family names not a wait and not a posture
but the method that will verify the work's landing — the
sort the verification state (GR #1579) reads into its
pools. The family:

- **`verify:human`** — a person verifies the landing, by
  their own read of the landed work.
- **`verify:agent`** — an agent verifies the landing: a
  seat's read, standing on the record.
- **`verify:programmatic`** — a program verifies the
  landing: a check or sweep whose result is read off the
  record.

The labels are set at issue creation/update under triage,
as the other families are. Membership is a relation, not
an attribute: an issue carrying two method labels stands
in both pools, and no precedence is invented. An issue
carrying none stands unsorted in the derivation — the
absence pictured, never defaulted into a method its
labels did not name. A method label standing where the
named method did not in fact verify is a triage mistake,
and the triage-mistake record — the pools' calibration
input — is where it stands corrected.

## Severity and priority are weighed separately

Two questions stand behind every triage, and they are not
the same question (the Author's ruling, 2026-12-26):

- **Severity is "how bad is this?"** — the defect's own
  impact: what it breaks, what it costs while it stands,
  what it silently loses. Severity is a property of the
  defect, read off the defect.
- **Priority is "how badly does this need to be fixed?"**
  — the fix's urgency among everything else standing:
  what waits behind it, what it unblocks, what compounds
  while it waits. Priority is a property of the fix's
  place in the whole board's work.

A filing states both, each on its own evidence. A severe
defect whose fix unblocks nothing may rightly wait behind
a mild one whose fix unblocks a lane; a defect of small
impact whose cost compounds daily may rightly outrank a
dramatic one that costs nothing while it stands. Collapsing
the two into one label loses exactly the information the
weighing runs on.

Two classes stand filed `priority:high` as classes, on
the class's own evidence rather than a per-filing
weighing: **work-efficiency defects** — defects in how
the work itself moves (a hand standing in a mechanical
path, a wait with no derivation behind it, proof bought
twice) — and **lost signal** — a stop, a movement, or a
state the chain should carry and does not, whose
standing signature is that it surfaces by a human
asking, not by the record. The class carries the
priority; the filing states its specimen.

The execution order is a third thing again: it derives
from staging the work around its bottlenecks, informed by
both severity and priority and identical to neither. A
priority list is a list of considerations — what triage
must weigh — never a sequence to execute in the order
written. The desks derive the order themselves, for
maximum efficiency around the bottlenecks, and re-derive
it as the board moves: triage is a standing act, not a
sorting performed once.

## The emergency mark is a tenancy, not a priority

The priority family's top label, `priority:critical`, is
not the scale's next step, and it is never a filing
judgment: priority work is filed `priority:high`, and
severity is weighed on its own evidence, apart from both.
The mark is the **emergency lane's tenancy** — it stands
on a card only where an actual emergency stands, one
holding up everything the Author is actively working on,
designated as such in the act (her standard, 2026-12-26:
"It shouldn't be that hard to identify a literal dumpster
fire holding up everything I'm trying to actively work
on...").

The tenancy is counted, never assumed: wherever the mark
is applied, moved, or reported, its occupants stand named
and its count stated. And nothing piles onto the lane's
bottleneck build — no freebies riding it, no side cures
sequenced through it, no new dispatches into its lane; it
travels alone until it lands (her form, 2026-12-26: "This
is why we don't pile things on top of it."). A mark
applied as emphasis, or left standing after its emergency
clears, is a filing defect.

What the mark obliges — the reserve seating and the extra
supervision, and the marked PR's landing — stands in
[worker.md](worker.md) and [guip.md](guip.md).
