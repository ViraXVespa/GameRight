# Triage — staging the board around its bottleneck

Part of [practice.md](../practice.md). The filing form
triage reads against stands in
[filing.md](../../protocol/filing.md); severity, priority,
and the emergency mark stand in
[filing-fields.md](../../protocol/filing-fields.md).

## What the act is

Triage is staging the board's work around its bottleneck —
not sorting items into buckets once. It is a standing act:
every landing, closure, unblocking, and outside entry
reopens it, and the order it derives is re-derived as the
board moves. A priority list is a list of considerations
triage weighs; it is never the sequence the work executes
in. The desks derive the order themselves, around the
bottlenecks, from both weighings and the board's live
state.

## The steps, in order

1. **Read the board whole, live, in the act.** Every
   count or state the pass asserts comes from that read,
   and the read's time is carried where the state can
   move. A claim about the board made from a relay, a
   report, or a stale read is not a triage read. The open
   total equals the sum of the states the pass names; an
   item that fits no state is a triage defect, cured in
   the pass, not a rounding note.
2. **Give every open item exactly one readable state** —
   buildable, claimed, in review, blocked, awaiting a
   design decision, awaiting the Author's verdict, stopped
   on a flag, or waiting on something external — readable
   from the board itself, in the board's native carriers
   (labels, links, fields), never from a side list.
3. **Cure filing defects on sight.** An item missing its
   priority, its task family, its milestone, or its
   Acceptance head is a triage failure by definition (the
   filing form stands in [filing.md](filing.md)); the pass
   cures it or names the gap — an uncovered card is a
   named map gap, never force-fit into a milestone whose
   charter it does not fit.
4. **Weigh severity and priority separately.** Severity
   is how bad the defect is, read off the defect; priority
   is how badly its fix is needed, read off the fix's
   place in the whole board's work. Two classes carry
   `priority:high` as classes, on their own evidence:
   work-efficiency defects and lost signal. Collapsing
   the two weighings into one label loses the information
   the staging runs on.
5. **Find the bottleneck and stage around it.** Name the
   scarcest channel first and stage its next job before
   the current one ends. Refill each work pool to its
   stated capacity; an empty seat is named in the act,
   with what will fill it. Commissioning is not staging
   until a seat is taken and its first activity observed.
   Work is dispatched by door, in batches that share one
   verification pass — a door is a door in the repo's
   routes, and the address is `door.job`.
6. **Put every wait in its native form.** A wait stands
   as a blocked-by link to the issue waited on, or — for
   a non-issue bar — as a stated absence on the item's
   face, naming the missing carrier. The act stands in
   [waits-and-blocked-by.md](waits-and-blocked-by.md). A
   wait carried in chat, memory, or prose is a lost wait.
7. **Hold the emergency lane to its tenancy.**
   `priority:critical` is not the scale's next step; it is
   the emergency lane's tenancy — the one piece of work
   holding up everything the Author is actively working
   on. It seats in the reserve, carries extra supervision,
   and travels alone: nothing piles onto its build. Many
   critical marks standing at once means priority was
   mislabelled, and the true count — often zero — is
   restored in the pass.
8. **Close only on proof re-earned.** An item closes when
   its Acceptance reads met against the landed work, read
   firsthand — never on a worker's or a desk's report that
   the work is done. A merged fix whose item stays open
   names its remaining proof on the item's face.
9. **Re-triage on movement.** The next pass is woken by
   the board's own change signals, never by a new timed
   poll. Until the wake is proved standing, every pass
   checks for blockers landed since the last pass.

## Specimens

- **A whole-board pass:** GR #2527's disposition census —
  154 open cards read face by face and dispositioned
  (close-on-verification, build, parked, gated, blocked),
  the dispositions becoming the clearing plan the desks
  then worked. A census is triage at board scale: every
  item read, every state named, the arithmetic stated.
- **The emergency tenancy:** GR #2656 — the signal page
  down on the Author's own read, filed `priority:critical`
  as the lane's single occupant, seated in the reserve,
  and closed whole on its landing the same morning.

## Defect forms

- **Reporting aggregates while a stall stands inside
  them.** A count that reconciles while a lane inside it
  has not moved is a report of the count, not of the work.
  The pass names each active worker's work, not only the
  totals.
- **Counting rows as workers.** A board's or a layer's row
  total is not its working total; rows whose workers are
  gone are cleared in the act that names them stale.
- **The prose wait list.** Waits kept in a chat message or
  a memory file hide their own discharge: when the blocker
  closes, nothing fires. Every wait the pass finds in
  prose is converted to its native form in the pass.
- **Priority read as a sequence.** Working a priority list
  top to bottom is sorting, not staging: it piles work
  onto the bottleneck the list cannot see.
- **A parent with no sub-issues.** Either the parent is
  done or its work is missing; a body of work with parts
  stands as sub-issue membership, and the pass files or
  promotes the parts in the act.
