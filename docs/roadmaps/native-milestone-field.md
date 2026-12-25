## The native milestone field

The group tie has a second board surface beside the labels:
GitHub's native Milestone field. The adoption is a command,
built for any tree that carries a roadmap — a coupled
consumer adopts it against its own roadmap of record the
same way:

```bash
gameright doc roadmap milestones --dry-run   # show the acts; write nothing
gameright doc roadmap milestones             # perform them, verified by read-back
```

The roadmap stays the source; the milestones are its board
surface, derived from it. One milestone per declared group,
titled by the one derived form — `<group id>: <group
title>` (`P4: The completion programme`, `M1: Core
harness`) — the id riding in the title so the tie stays
programmatic, and a description on each adopted milestone
naming the derivation, so a reader on the board can tell it
is derived, and from what. A milestone that claims a group
under a stale title (the id's prefix, an old wording) is
renamed to the derived title; each **open** issue is
assigned to the milestone its roadmap tie names — the item
that cites it in its `issue:` field, and that item's group.
A closed issue's assignment is its history and is never
judged or touched.

What the derivation cannot settle, the adoption names for a
human and never resolves: a GitHub milestone no roadmap
group names, and an assignment with no tie behind it (the
issue is claimed by no item, or its item sits in the
holding pen). The act never deletes a milestone and never
clears an assignment. It is idempotent — a second run over
an adopted board changes nothing and says so — and its
verdict stands on a read-back of the board, not on the
writes' own say-so.

The drift read (`issues`) judges the field alongside
labels, citations and states: a group with no counterpart,
a milestone no group names, or an open issue whose
assignment differs from its tie is a named finding, so the
field cannot rot silently the way an unadopted tie does.
New issues take their milestone at filing — cite the issue
from its item, then run the adoption (or assign the derived
milestone by hand in the same form).
