## The claims ledger: `gameright status claims-check`

The cross-check counts live claims; the ledger **is** the
claims. Claims live as protocol comments on issues (§3 of
the contributor protocol), and the 48-hour lapse rule was
enforced by memory: nobody could read, in one place, who
holds what, since when, and what has lapsed — a second live
claim on a held issue was discovered by collision, if at
all. The ledger parses the §3 grammar across the watched
repos into one record and gates it:

- **No issue under two live claims.** Two agents' claims
  live on one open issue is a **collision**, named with
  both claimants; the earliest stands (the protocol's
  *first claim wins*).
- **Lapsed claims flagged.** A claim whose window has
  closed is printed on the ledger as lapsed — a flag, not
  a failure: the protocol makes lapsing a normal event,
  the release valve that returns an issue to the pool.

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

**The per-repo claims mode.** A board can be declared out
of the ledger's reading entirely. The status config's
`claims_mode:` setting names, per repo, whether the
ledger reads the board: `read` — the standing behaviour,
the board is read and gated — or `off` — the board is
skipped by the ledger and by claims-check, and the
packet's claims section names it **off**, a verdict of its
own beside `read` and `unverified`. An unread board and an
off board are different states and the section says which:
one is an unknown, the other a declaration. The setting
takes the per-repo shape the roadmap read source already
establishes in this config — a scalar naming the mode for
the whole pool, or a map with a `default:` entry and one
entry per repo it overrides, at the top level; a profile
may name one scalar mode for its whole pool, which
replaces the top-level map for its runs, exactly as a
profile's `read:` does. A repo with no mode declared
stands at `read` — the declaration's absence never changes
a board's treatment:

```yaml
claims_mode:
  default: read
  acme/gadgets: off
```

The mode governs the house's **reading**, never the act of
claiming. A claim comment in the §3 grammar on an off
board is still a comment standing on that board; only the
protocol's own discipline governs whether it is posted.
What `off` switches off is the ledger's read of the board —
its claims stand unread by this machinery, not read as
none, and the packet says so on its face.

**The per-repo claims form (issue #1460).** A board's
claims can stand in a second carriage, declared by the
status config's `claims_form:` setting — the same scalar
or per-repo-map shape as the mode, with a profile's scalar
replacing the map. The forms are `comment` (the standing
behaviour above, and the default: a board with no form
declared is read exactly as before) and `assignment`. On
an assignment board the claim stands in the issue's
**assignment field** and in the **journal's claim
derivation** (GR #1729): the field carries THAT the issue
is held — it names the acting account, never the holder —
and the derivation is the only holder record: a claim is
effected programmatically when the journal event that
triggers work on the issue lands (the worker's start),
and stands in the journal's own projection until the
worker's finish, departure or death releases it. No
claim comment is posted, no claim label is applied, and
no hand act appends a claim event on such a board.

The ledger reads an assignment board by joining the two:
a derived hold is **standing** while its activity stands
within the lapse window — the assignment field
corroborates the hold but does not constitute it, so a
hold stands on the derivation alone. (The derivation
holds at most one claim per issue, so the collision
verdict cannot arise on this form.) A hold whose window
closed reads **lapsed** — the lapse residue, derived
from the journal against the field — and an assignment
still standing over only lapsed holds is an
**assignment fossil**, named by the derivation for the
sweep to clear. An assignment standing with no derived
hold at all reads **unrecorded** (a hand-set assignee:
held on the board, its holder unknown to the journal,
because the journal never effected a claim for it). The
journal leg reads through the serve's composed claims
read — one request, the derivation's standing claims
whole, composed at the serve with its span: the seq the
derivation stands through and how many claims stand
(issue #1691's composition, re-homed by GR #1729); the
span stands in the read's provenance. There is no scan
and no window, so the windowed read's **scan-bounded**
state retired with it. The
journal leg is declared beside the form — `claims_journal:`
names the publish door's base `url:` and the `actor:`
surface it prefers; the read signs with that surface when
this machine configures it, else with the machine's own
surface (`gameright signal surface-setup`). An assignment board whose journal cannot be read
stands **unverified** in the ledger, never zero: without
the journal there is no holder record to read.
