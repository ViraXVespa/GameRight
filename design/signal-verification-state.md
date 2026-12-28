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
  This piece carries the state's four slices —
  the state itself, the pools with the
  triage-mistake record's home, the sweeps with
  the regression record's home, and the
  assignment — the design whole, no remaining
  slice standing staged.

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
  (record | standing | pools | mistake |
  regression | sweep | sweeps) write it
  on the issue's newest unoutcomed entry, with
  its recorder named on the row — an unowned
  outcome is a stamp, not a verification. The
  vocabulary is two words.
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

  **The pools** (slice 2) are the read layer's
  `standing_verification_pools`: one membership
  row per (issue, pool) for each issue standing
  `in-verification` — the pools' working set.
  Verified is closed in the derivation; returned
  is back with the work (the assignment slice's
  ground); partially-verified stands on its
  remainder and re-enters on its next landing's
  entry. The pool is read from the issue's
  standing labels, as the platform's ingress
  mirrors them in `issue_labels`: the `verify:`
  family names the method — `verify:human`,
  `verify:agent`, `verify:programmatic` — in the
  board's prefixed grammar for machine-read
  labels (task:, priority:, severity:, pillar:,
  lane:). Membership is a relation, not an
  attribute: an issue carrying two method labels
  stands in both pools, no precedence invented.
  An issue carrying none stands under pool
  `unsorted` — the absence pictured, never
  defaulted into a method its labels did not
  name. **The finding the slice states, and
  its cure:** no card on the board carried a
  method label when the slice read it, in any
  form — the labels are set at issue
  creation/update under the triage
  configuration, and their adoption there was
  that configuration's act, named here as the
  pools' standing remainder. The adoption
  stands landed (this card's remainder, in the
  clearing batch of 2026-12-28): the filing
  form states the family
  (`protocol/filing-fields.md` — the
  verification family, beside the posture
  family), and the three labels stand on the
  board in the families' standing form. The
  derivation now reads what triage sets; an
  in-verification issue carrying no method
  label still reads unsorted — the absence
  pictured, which is the truth it should
  read. `signal verify pools` reads the
  pools as they stand, narrowed by repo or pool.

  **The triage-mistake record** — the house's
  own triage accuracy, the pools' calibration
  input — stood nowhere in the corpus before
  this slice; its home is the schema's
  `triage_mistakes` (the issues part, untwinned:
  the record is itself its history). One row per
  recorded mistake: the issue, the kind in the
  companion record's own vocabulary
  (`wrong-pool`, `wrong-severity`, `wrong-door`,
  `missed-duplicate`), the pool a wrong-pool row
  names — the pool whose sorting the record
  calls wrong, required for that kind — a named
  recorder, its moment, its note. The recording
  act is `signal verify mistake`, a deliberate
  act in the outcome act's grain: an unowned
  record is refused, a stamp, not a record. The
  calibration is machinery, not prose: the pools
  read states, beside each pool, the wrong-pool
  records naming it, and the record's whole
  standing by kind — a pool assignment the
  record shows the house getting wrong stands
  pictured on the pools' own read as a
  configuration defect, not an agent error.

  **The regression record** (slice 3) stood
  nowhere in the layer before this slice — the
  finding the slice states, in slice 2's form.
  The GPU lane's regression record — the
  DepthDriver proof bars, their packets and
  weighings — stands in DepthDriver's own
  keeping, and this layer's derivations read
  this layer; no schema table stated a
  regression by door or otherwise. Its home is
  the schema's `regression_records` (the
  verification part, untwinned: the record is
  itself its history), built standing empty: one
  row per recorded regression result for a door
  of a repository — the door, the verdict
  (`regressed`: a regression stands against the
  door; `clean`: the run stood clean), a named
  recorder, its moment, its note. A result lands
  there by the recording act, `signal verify
  regression` — a running surface's run, a desk,
  a hand, programmatically where the runner can
  — never by inference; an unowned record is
  refused, a stamp, not a record. The first
  pool's working material lands there as the GPU
  lane's runner adopts the act; until a door's
  first record stands, its members stand
  unswept, which is the truth the sweep reads.

  **The sweeps** (slice 3) are the crank in
  `domainwrite`'s `verification_crank`, over the
  ground in its sibling `verification_sweeps`.
  A pool's interval is a declaration, never a
  constant: it stands in the triggers table —
  the layer's named-machinery ledger — as the
  row named `verification-sweep`, its config's
  `intervals` carrying each pool's seconds, read
  at every crank; no row, or no interval
  declared for a pool, and that pool is never
  due. A pool stands due when its newest sweep
  row stands older than its declared interval,
  or none stands. The crank groups the pool's
  standing members by door: an issue's door is a
  derivation, not a column — the standing door
  read (`gameright.core.statusdoors`) over the
  facts the layer itself holds, the issue's
  mirrored body judged against its repo's held
  map documents (`repo_documents`:
  design/routes.yaml and design/code-map.md, the
  design documents the layer's writer lands).
  Where a repo's map does not stand in the
  layer, the member's door is unread: the sweep
  judges no door fact on an unread map and
  leaves the member standing, counted unread on
  the sweep's row. The newest regression record
  for a member's door at or after the member's
  entry judges it: `clean` records the outcome
  `passed`, `regressed` records `failed`, both
  through the outcome act with the sweep named
  as recorder and the judging record named in
  the outcome's note; no record since the entry
  leaves the member standing — no verdict is
  invented for a silent door. One
  `verification_sweeps` row closes each cranked
  pool: the interval it read, its tallies (read,
  passed, failed, left standing, door-unread),
  and its per-door summary. The crank's drivers
  are the layer's own events: the sweep consumer
  in the domain consumers' chain (a WakeReread
  consumer on the domain channel — a landing's
  entry, a regression result's recording, any of
  the layer's writes wakes it; no timed poll
  stands in this chain) and a desk's hand through
  `signal verify sweep`; `signal verify sweeps`
  reads the sweep record, the declared
  configuration, and the regression record's
  standing as they stand. The consumer's
  deployment wiring — its runner in the domain
  runner's family on the VM deployment — stands
  outside the repo and is adopted by the
  deployment's own cycle, named here as the
  slice's remainder.

  **The assignment (slice 4) is the outcome's
  platform consequence.** The candidates are the
  derivation's own reading: issues whose newest
  entry carries an outcome no assignment row
  stands for — a superseded entry's outcome never
  acts, and an unoutcomed entry has no result to
  stand on its face. Per candidate the platform
  is judged fresh from the platform in the act,
  never from the layer's mirror: a full pass
  stands the result on the face as the closing
  comment and closes the issue through the
  house's standing GitHub access (a comment alone
  where the platform already stands it closed —
  the face record is the act, the close its
  consequence where the issue stands open); a
  partial pass posts the result — the landed part
  verified, the issue standing on its remainder
  in the entry's own words — and closes nothing;
  a failure posts the result (the outcome, its
  recorder, and its note — the judging record's
  name where the sweep recorded it) and reopens
  the issue where the platform stands it closed:
  returned to the work on the platform as in the
  derivation. The record is the schema's
  `verification_assignments` (the verification
  part): one row per act — the entry (unique: an
  entry is assigned once), the issue, the
  repository, the act the outcome determined
  (`closed`, `remainder`, `returned`), and the
  platform address the act landed at. The
  candidate read's transaction closes before any
  platform act runs, and the row is written and
  committed per act as it lands; a platform
  refusal writes no row — the entry stands
  unassigned, the refusal named, and the next
  crank retries it. The standing crank is the
  assignment consumer, woken on the domain
  channel by the layer's own writes — an outcome's
  recording is a domain write, as is every landing
  and sweep the outcomes follow — and a desk's
  hand drives the same crank through `signal
  verify assign`, reading the record and the
  unacted candidates through `signal verify
  assignments`; no timed poll stands in the
  chain. The consumer's deployment wiring — its
  runner in the domain runner's family on the VM
  deployment — stands outside this repo, as the
  sweeps' consumer's did, adopted by the
  deployment's own cycle.
