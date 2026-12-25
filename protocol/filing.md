# Filing — the board's filing form

An issue is the board's task interface: present state,
done-when, pointers. It is never the information store —
substance lives in the design documentation, and the issue
points at it. This manual states the form a filing takes so
that a machine can read the board's state from the entries
themselves: the card states the present, the signal journal
appends the past, and comments are neither — discussion and
witness, never state. The native-fields discipline (plan
step 80) and the Acceptance head at birth (step 81) complete
against this document; the desks adopt the form on their
boards as it lands. The claim grammar the filing later
moves under stands in [status.md](../docs/status.md); the
reconciler that judges the form stands in
[signal.md](../docs/signal.md).

## The filing act

A filing leaves its desk's hand with its board state set in
the same act — nothing about its state is cured later:

- a **priority label**, from the board's standing set;
- its **grouping**, in the native fields below (milestone,
  family, waits);
- its **staging stated on the face** — where it stands in
  its body's order, and what it waits on, in the forms
  below;
- its **declared dependents**, where work stands that
  depends on it: a `Dependents:` field on the face, in
  the conventions field grammar
  (`Dependents: #1461, #1514`) — the declaration the
  reconciler reads against the native blocked-by
  links, whose `dependents-unwired` flag (GR #1517)
  stands in [signal.md](../docs/signal.md) beside the
  reconciler's other flags;
- a **`## Acceptance` head** in the body (its own section
  below);
- the body's **derivation record** naming its door in the
  carried map's terms — the record the claim gate and the
  status door's axis read (`Row (predicted): <row>`, or
  `Row: none — door:<name>`, or `Row: none — <reason>` for
  an exception class). A record naming a door the routes do
  not declare is a miss, whoever carries it.

## Investigating before a filing

A filing's facts are not always in hand when the
need for it is. When a thing needs immediate
investigation so an issue can be filed accurately,
the investigation runs under the **read-only
protocol** (the Author's word, 2026-12-19) — this
form's investigation clause, a filing requirement
beside the form's standing clauses:

- **Read-only.** During the protocol nothing is
  written, edited, fixed, or commented; the
  investigation ends at the filing, or at the
  finding that no issue stands.
- **Primary records only.** The reads are the live
  board read, the actual file or code, the served
  state, the original conversation record — never
  a summary, a relay, a desk's report, or memory.
- **The filing carries the reads.** Every fact the
  filing asserts carries its evidence: verbatim
  quotes and live-read times, with exact addresses
  (issue numbers, paths, journal seqs). Anything
  not read is marked unread in the filing, never
  smoothed over.

A filing whose evidence is a summary's or a
relay's wording is defective on its face, of the
same class as a Gather that weighs: an issue
filed from a gloss files the gloss.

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

## The prose substitutes, and what flags them

A state stated in prose where a field or a link carries it
is a defect, and the board-state reconciler
(`gameright signal board-reconcile`, GR #1140's machinery)
flags it by form. The reconciler flags; it does not assign
— which milestone, family, or door an issue belongs to
stays the desk's judgment. Its judgment shares the filing
grace window (24 hours by default): a filing inside the
window is in flight, not decay.

The label/link flags, posted on the issue's face for the
desk's cure:

- **`blocked-unnamed`** — a `blocked` label standing, the
  native links read and empty, and no bar named on the
  face: the label asserts a wait no machine can follow.
- **`spent-link`** — the native blockers all closed, but
  the face names another bar (another issue, a non-issue
  bar, another wait label): the link is spent and the
  stated bar has moved on.
- **`untriaged-filing`** — an open filing past the grace
  window carrying no triage state at all: no label of any
  kind and no native link.

The grouping flags (GR #1181's axis, narrowed to the map's
terms by #1230), carried in the signal journal as
`triage.flagged` events since GR #1368 — a cycle posts
nothing for them; a flag a caller names as one that must
reach a human posts once on its face, as the named
exception, and stands:

- **`grouping-no-milestone`** — an issue standing in a
  family (a sub-issue of an open umbrella, or an umbrella
  itself) carrying no milestone. Family standing is
  parentage alone; a grouping label is no evidence of it.
- **`grouping-no-door`** — a family or milestone member
  whose derivation record resolves to no door of the
  board's carried map, where its body of work resolves
  doors. The umbrella itself is exempt — it is the family.
- **`grouping-undeclared-door`** — a record naming a row
  or a door the board's map does not declare. No family
  evidence is needed; the record itself fails against the
  map, and no issue is exempt.

The filing flag (GR #1413), journal-carried on the
grouping forms' precedent — a cycle posts nothing for it;
the named human exception posts it once, as theirs:

- **`filing-no-acceptance`** — an open filing past the
  grace window whose body carries no `## Acceptance`
  head, or whose head stands empty. It clears on the run
  that reads the head standing in the body; the head is
  read in the body alone, the filing act being the body's
  act. The section below states the head it checks.

An issue draws at most one grouping flag per run, in the
order undeclared-door, no-milestone, no-door. The retired
form **`grouping-no-task`** stands named here so its
absence is a decision, not a gap: its evidence was the
label vocabulary the #1230 narrowing retired.

The three substitutes the discipline names first are the
specimens of the forms above: a `blocked` label with an
empty blocked-by list (`blocked-unnamed`), a family named
in a body with no sub-issue membership (no parentage, so
no rollup — the family's members stand ungrouped until the
membership is made), and a milestone carried as a label
with the field empty (the field is what the reconciler
reads; the label supplies nothing it can read).

## The Acceptance head

A filing carries its done-when as a required
**`## Acceptance`** head in the body: a checkable
completion statement — an equality a reader can verify, or
an act whose standing can be read — in the form GR #1365
exemplifies (the page's header number equals the journal's
live open set at that instant, verified by an independent
read in the act). A sentiment is not an acceptance; a head
that would pass anyway states nothing.

The head is **checked at birth, by the same family that
checks the rest of the filing form** — the reconciler
family above, whose flag for it is `filing-no-acceptance`
(GR #1413): an open filing past the grace window with no
head in its body, or an empty one, draws the flag in the
signal journal, and the flag clears when the head stands.
An issue filed without one is an unfinished
filing, returned the way a landing without a successor is
returned: the filing act is not complete until the head
stands. At landing, the landing record cites the head or
the landing is incomplete — the head is the statement the
landing is read against.

This head is the filing's own instrument. The starter
template's `## Acceptance` head in a project's
`design/overview.md` is a project-purpose statement, a
different instrument that happens to share the name;
neither judges the other.
