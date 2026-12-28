# The verification state (GR #1579)

Status: current plan
Read when: signal — The verification state (GR #1579)

  **The verification state stands between merged
  and closed.** A landing moves its issue into
  verification; closure is a verification outcome,
  not a merge consequence. The design is the
  Author's (2026-12-20, GR #1579's face): Merge PR
  -> Issue goes to verification state -> labels
  used to sort into verification pools -> pools
  sorted by verification method (human, agent,
  programmatic) -> each pool regression swept (by
  door) at configurable intervals -> regression
  results determine next assignment for the issue.
  This piece carries the state's first slice — the
  state itself — and names the remaining slices as
  the design's standing form, staged on the card
  in that order: the pools, the sweeps, the
  assignment.

  **The record** is the schema's
  `issue_verifications` (the issues part): one row
  per landing's entry of an issue into
  verification — the issue, the landing pull
  request, its merge sha, what landed (the landing
  itself), and the outcome's columns standing null
  until an outcome is written. A partial landing
  is marked on its row and carries its remainder
  in its own words: what did not land stands on
  the record, never only in a reader's memory
  (GR #1529's substance, carried into this state —
  its declaration keeps its standing form, the
  `Partial: #N — remainder` line in the landing's
  record). The entry is unique per (issue, pull
  request): a redelivered merge writes no second
  entry.

  **The entry write** stands in the GitHub
  ingress's pull-request write — the one path
  every landing crosses, the standing landing
  act's merges and hand merges alike. A delivery
  stating a merge writes an entry for each card
  the pull request's record names (its standing
  reference lines; a `Partial:` line is a
  deliberate reference in the same shape and names
  its card with or without one), in the delivery's
  own transaction. A named card with no issue row
  standing writes no entry and is named in the
  write's return — a missed entry is a stated
  fact, not a silent one.

  **The outcome** is a deliberate act, never a
  merge consequence: `domainwrite`'s
  `record_outcome` and the `signal verify` command
  (record | standing) write it on the issue's
  newest unoutcomed entry, with its recorder named
  on the row — an unowned outcome is a stamp, not
  a verification. The vocabulary is two words.
  `passed`: the landed work verified — on a full
  entry, the issue's closure in the layer's
  derivation; on a partial entry, the landed part
  verified and the issue standing on its
  remainder. `failed`: the issue returned to the
  work. An outcome is recorded once; a changed
  verdict is a new landing's entry, not an edit of
  the standing one.

  **The derivation** is the read layer's
  `standing_issue_verifications`: one row per
  issue carrying an entry, its standing derived
  from the newest entry and its outcome —
  `in-verification`, `verified`,
  `partially-verified`, `returned` — read at the
  asking, never stored. The issues table's own
  state is the platform's mirror and is not
  restated by it: the platform may close an issue
  at a merge, and that close stands as an ingress
  fact; the layer's word on where a landed issue
  stands is this derivation.

  **The detector** (GR #1205's detector half, in
  this ground) is the standing condition
  `closed-without-verification` in the read
  layer's conditions composition, in the
  reconciler's firing set: an issue standing
  closed on the platform whose closure carries no
  verification outcome, in its three forms — no
  entry at all (a proof-less closure), an entry
  standing unoutcomed (closed ahead of its
  verification — the GR #2143 shape, the close a
  hand corrected three hours after it landed), and
  a failed outcome the close stands over; a passed
  outcome on a partial entry pictures too, its
  ground naming the remainder that never landed.
  Its epoch is the state's own first entry: closes
  before the state stood are the old world's, and
  the detector does not reach back for them. The
  pass carries each standing instance to main
  through the wake fabric, once per close; the
  cure is the outcome's recording or the
  reopening — the verification the closure
  skipped, performed as the deliberate act it now
  is.

  **The remaining slices stand staged, not
  built.** The pools (slice 2): issues sorted by
  the labels they carry — human, agent,
  programmatic — the sort a derivation over the
  standing labels, with the house's triage-mistake
  record kept as the pools' calibration input
  from that slice onward. The sweeps (slice 3):
  regression sweeps by door as the layer's own
  derivations — no timed poll in this chain — a
  consumer's crank over the pool's standing rows,
  the GPU lane's regression record standing as
  the first pool's working material. The
  assignment (slice 4): a sweep's result stands
  on the issue's face and determines its next
  assignment — a pass closes it (on the platform
  as in the derivation); a failure reassigns it
  to the work.
