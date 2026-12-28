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

| Job | Open |
| --- | --- |
| The grammar, liveness, and the states: the full-grammar read, the release grammar, supersession, and the states and verdicts the ledger renders | [claims-check-grammar-and-states.md](claims-check-grammar-and-states.md) |
| The per-repo declarations: the claims mode and the claims form (the assignment carriage) | [claims-check-per-repo-declarations.md](claims-check-per-repo-declarations.md) |
