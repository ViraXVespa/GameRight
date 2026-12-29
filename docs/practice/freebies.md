# Freebies — a fix made along the way

Part of [practice.md](../practice.md). The emergency
lane's exclusion stands in
[the-emergency-mark-is-a-tenancy-not-a-priority.md](../../protocol/filing-fields/the-emergency-mark-is-a-tenancy-not-a-priority.md).

## What the act is

A freebie is a fix made inside a piece of work's own
course: the seat is already there, the ground is already
read, and the defect stands in the work's path. The
freebie rides that work's course — it does not become a
piece of work of its own. The filing formality is the
house's comfort, not a requirement: a fix the house wants
a card for gets one, filed and claimed in place in the
same act — what is not optional is that it rides the
work's own course and PR rather than spawning its own.

## The form

- **It rides the work's own PR.** No separate PR, no
  separate card-driven landing, no separate landing
  record. The PR that carries the work carries the fix,
  in its own commit where that reads cleaner.
- **It is noted on the work's record as a matter of
  course** — named as a freebie, in the landing record,
  with what it changes.
- **Where it changes something important, it is
  documented in terms of what it changes.** A freebie is
  never justified in generic improvement language:
  "makes things better" names nothing, and a reader of
  the record should be able to say what the tree does
  differently because the fix rode along.
- **An in-place claim is gated for anything
  conflicting.** The only seat that can even see an
  in-place claim is one working the same door/job —
  shared terrain is the door/job pair — so the claim is
  checked against that pair's standing work, and a
  freebie that conflicts with it is gated: held as
  blocked, in the board's native form, never ridden
  through the conflict.

## A specimen

PR #2586 (GR #1360's bench build) carried two, both
named as freebies on the card's record. The priced one:
the course's web specimens failed on the board because
the Install Godot step provisioned the editor binary
only, the same release's export templates standing
nowhere on the board — proved by a local control
(templates standing: exit 0, the site produced; templates
absent: exit 1, the board's own error line). The cure —
the step gains the templates leg, the archive fetched,
verified against the same sums, cached beside the binary
archive, installed into the templates dir — rode the
bench PR as a named freebie in its own commit, with no
machinery, specimen, or assertion changed. The second,
smaller: one test's expectation took the oversized-files
skill's standing declared version over its stale one,
verified stale on main itself before the change. Neither
spawned a PR; both stand on the work's record with what
they change.

## Defect forms

- **The freebie spawned into its own PR.** A fix priced
  in minutes standing in the landing machinery for a
  day: its own review surface, its own verdict route, its
  own landing record — the full cost of a piece of work,
  paid for a passenger. The spawn is the defect, however
  clean the fix.
- **The generic justification.** A freebie recorded as
  improving things in general, with no statement of what
  it changes: the next reader cannot tell whether the
  tree's behaviour moved, and the record carries a
  passenger nobody priced.
- **The freebie piled onto the emergency lane.** Nothing
  rides the critical build — no freebies, no side cures
  sequenced through it, no new dispatches into its lane.
  It travels alone until it lands; a fix found in its
  path is staged behind it, not onto it.
- **The ungated in-place claim.** A freebie claimed in
  place without the check against its door/job's standing
  work, ridden through a conflict another seat is
  standing in: two seats in one terrain, each reading
  its own course as the only one. The gate is the check;
  a conflict found there holds the freebie as blocked
  until the terrain clears.
