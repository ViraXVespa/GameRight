## The claims ledger: the per-repo declarations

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
from the domain layer against the field — and an assignment
still standing over only lapsed holds is an
**assignment fossil**, named by the derivation for the
sweep to clear. An assignment standing with no derived
hold at all reads **unrecorded** (a hand-set assignee:
held on the board, its holder unknown to the derivation,
because the domain layer never effected a claim for it).
The domain leg reads through the serve's composed claims
read — one request, the derivation's standing claims
whole, composed at the serve with its span: how many
claims stand (issue #1691's composition, re-homed by
GR #1729, crossed to the domain form by GR #1959); the
span stands in the read's provenance. There is no scan
and no window, so the windowed read's **scan-bounded**
state retired with it. The
domain leg is declared beside the form — `claims_domain:`
names the domain serve's base `url:` and the `actor:`
surface it prefers; the read signs with that surface when
this machine configures it, else with the machine's own
surface (`gameright signal surface-setup`). An assignment
board whose claims read cannot be read stands
**unverified** in the ledger, never zero: without the
derivation there is no holder record to read.
