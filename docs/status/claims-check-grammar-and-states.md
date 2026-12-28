## The claims ledger: the grammar, liveness, and the states

The ledger is the **full-grammar** reader, where the
cross-check reads loosely (a claim counts there on a valid
date alone, because that check only asks whether a stream
has live work). `Agent:` and `Date:` are required, and the
claim carries the ledger line that is actually in force.
The claim act posts `Row:` (`<system> — batch: <name>`, or
the door form `none — door:<door>`). An Address-form
comment carries `Address:` instead: a door, a `door.job`
address, or an exception word (`programme`, `none`,
`underdetermined`), with the same `— batch:` separator when
the address names a batch. A comment that carries both
lines must name the same claim. A comment that opens with
`/claim` but fails the grammar is a **malformed** record of
its own class, named with its defect, never guessed into
validity. The door in either line is a name in
`design/routes.yaml` — dispatch by door means a door that
file names, and a `task:*` label is grouping, not a door.
The check still reads a Row comment whose door token the
map does not name, so a hold already on the board stays a
hold; the claim act is what refuses to post a new one.

**Liveness** is the cross-check's definition, extended by
the half that check deferred to this one. A claim is live
while its last activity stands within 48 hours of the run
instant, the boundary included. Activity is the claim
itself, any later comment on the issue that is not another
agent's claim block (a rival's claim is a competing act,
not a progress note on the standing claim), and the PR
half: an open PR that references the issue and was opened
at or after the claim's first block counts as the claim's
PR, its creation and latest update standing as activity.

**The release grammar.** A comment opening with `/release`
and carrying `Agent:` / `Date:` lines is the holder's
release of its claim on that issue (no `Row:` — the
release is of the agent's hold, whatever its row). A
release by the same agent standing at or after that
agent's latest claim block ends the hold at the release's
instant: the claim's state is `released` — not standing,
not lapsed — and no later activity revives it. The
agent's blocks split into holds at its releases, and the
ledger's per-agent entry reports the latest hold, its
*since* that hold's first block: a claim posted after a
release is a new hold, not a revival. A release by an
agent holding no claim on the issue, or standing before
its claim, is inert — it releases nothing and is no
defect. A comment that opens with `/release` but fails
the grammar is a malformed record of the standing class,
named with its defect beside the claim attempts. A
released claim is flagged like a lapsed one — a flag,
never a failure — and an issue whose claims all stand
released reads verdict `released`.

**Supersession, pinned.** Identity lives in the grammar —
the `Agent:` line is who is claiming — so supersession
does too. A later claim block by the *same* agent
supersedes that agent's earlier block: the ledger's record
is the latest block's, and the hold's *since* is the first
block's. A prose correction note (the house's practice on
issue #493, where a holder's note corrected a claim's Row
slug) carries no grammar identity, so the ledger counts it
as progress activity, never as an amendment of the parsed
record — the thread is the record the house keeps, and the
ledger does not rewrite parsed fields from prose. The gate
judges the standing board: two claims that overlapped in
the past but no longer stand live together read as the
lapse they ended in, not as a collision.

Per claim the state is `standing`, `colliding`,
`released` or `lapsed`; per issue the verdict is `held`,
`collision`, `lapsed`, `released` or `malformed`; the
section's state is
`collision`, `partial` (a board could not be read — its
claims are **unverified**, never a zero), `flagged`, or
`clean`. Like the checks beside it, the ledger runs in two
forms: inside `status report`, where the packet gains a
`claims` section (per-repo, per-issue, per-claim verdicts
and the read's provenance), the rendered report prints the
section's plain-words lines in its Active Work area, and
the run's fields carry `claims_check`, `claims_collisions`,
`claims_lapsed` and `claims_released`; and standalone as
`gameright status claims-check`, which reads the watched
boards alone (no checkpoint input — the boards are its
only source), writes nothing, moves no watermark, and
fails on a collision or on a board it could not read. A
lapse alone never fails it.
