## `gameright doc changelog <check|next|assemble>`

The repo's changelog mechanics — the same scheme as the game repos,
on this repo's own semver. Every change carries one entry file in
`changelog/unreleased/` declaring its bump (major / minor / patch)
and whether it ships; the version is named by the releaser when a
release is assembled, never derived from the pending bumps and
never stamped between releases.

```
gameright doc changelog next
gameright doc changelog check --diff change.diff --base-ref origin/main
gameright doc changelog assemble --version M.m.p
```

`check` validates a change set's entry (CI runs it on PRs and as an
audit on pushes to main), `next` prints the suggested next version
and whether it ships — advice beside the name, never the name —
and `assemble` builds a release under the version the releaser
names: entries into
`CHANGELOG.md`, the version into the package version files, entry
files deleted. When a release PR merges, CI places the tag. The full
format and rules live in
[changelog/README.md](../../changelog/README.md).

Under the weekly derivation, the assignment stands at the merge
(GR #2027, the Author's settled form). An entry rides in its
change unnumbered, under the versionless working name, and the
change check judges its form only — a carried number is refused
as a form problem, naming the working name the entry must carry.
The merge act (`doc changelog land --merged`) then assigns each
standing working entry its count from the merged tree's own
chain, in landing order, as one mechanical commit — CI conforms
the change to the merge and generates nothing; the merge act
performs the generation and only the generation. The collision
prevention the diff check once carried (issue #2067) is struck:
it policed the doubled count the branch-side assignment made
possible — two branches deriving one count off one chain head —
and under assignment at the merge that state cannot form. A
doubling already standing from that era is still corrected by a
**targeted renumber** (issue #2069), which stands as the
historical cure: the later landing of each doubled count renamed
to the week's next free count, contents byte-identical, under a
Corrections entry naming the collisions — judged on its own claim
beside the weekly re-form, which stands untouched for change sets
that claim the whole pool's recomputation.

A version may stand **reserved** (issue #1327): `changelog/reservations`
declares it as data — the version, the reason, the board conditions
that lift it, and the issue a lift by the Author's word stands on.
`assemble` naming a reserved version reads the conditions' state
from the board itself in the act and refuses while they stand
unmet, naming each one; a board it cannot read refuses the reserved
version with the unreadability named. A version the record does not
name is never the guard's business — no board read, nothing changes —
and `next` names a reserved suggestion as reserved when it prints one.
