# Releasing a claim — ending a hold

Part of [practice.md](../practice.md). The claim itself
stands in [claiming.md](claiming.md); the release grammar
stands in
[claims-check-grammar-and-states.md](../status/claims-check-grammar-and-states.md).

## What the act is

A release ends the holder's own hold on an issue and
returns the card to the pool. It is a normal event — the
release valve that keeps a board's claims honest — not a
failure and not an admission: work finishes, a seat is
stood down, a charge is superseded, and each ending
releases in its own act. A released claim is flagged like
a lapsed one in the ledger: a flag, never a failure.

Only the holder releases its own hold. A release naming
another agent refuses, naming the holder; no surface
releases another seat's claim out from under it — a
reassignment is the desk's own act, taken in the open,
not a release performed on someone else's hold.

## The forms, by board

- **Comment-form boards:** `gameright status claim
  --release` performs the act, posting the `/release`
  block — `/release`, with `Agent:` / `Date:` lines, and
  no `Row:`: the release is of the agent's hold, whatever
  its row. A release standing at or after the agent's
  latest claim block ends the hold at the release's
  instant; no later activity revives it, and a claim
  posted after a release is a new hold, not a revival.
  The `claimed` label is removed only when the act's
  verification re-read shows no live claim remaining on
  the issue — another holder's live claim keeps it
  standing, and the run's lines say why it stays. A
  release by an agent holding no claim, or standing
  before its claim, is inert: it releases nothing and is
  no defect.
- **Assignment-form boards:** the seat's finish emission
  is the release — `gameright signal emit finished
  --proof <ref>` — and the layer's derivation ends the
  claim on the worker's finish, departure, or death.
  There is no comment act to perform and none is posted.

## The steps, in order

1. **Name the ending.** Finish, succession, discharge,
   stand-down — whichever act ends the work names itself
   as the ending, on the card's record.
2. **Write the closing record first where one is owed.**
   A landing's record stands in
   [landing-record.md](landing-record.md); a stand-down
   names its remaining acts so a successor or a revival
   has a standing seat to land on.
3. **Release in the same act** (GR #2298's rule: an
   ending act writes the seat's finish in the same act).
   The release is not a later cleanup step and is never
   left for the lapse window or a sweep to perform in the
   seat's place.
4. **Read it back.** The ledger or the layer reads the
   hold ended — the claim's state `released`, the issue's
   verdict no longer `held` — before the ending is
   reported as standing.

## Lapse is not a release

A claim whose activity window closes — 48 hours on a
comment-form board — reads **lapsed**: the issue returns
to the pool by the lapse, and the lapse alone never fails
the ledger. But a seat that knows it is ending releases;
it does not let the lapse speak for it. The lapse is the
valve for the seat that cannot speak — stopped, dead,
gone — and a hold left standing past its seat's ending
reads as live work on every surface that reads the board,
until the window closes or the release lands.

## Defect forms

- **The ending act with the finish unwritten.** The seat
  closes its turn; its claim stands live; the board reads
  a worker where none stands. Priced at GR #2420's
  course: a successor seat closed its turn seconds after
  its done stamp, leaving the window's remaining order
  unworked for some 88 minutes while its standing read as
  a live hold. The finish is part of the charge, not an
  afterthought the next pass infers.
- **Releasing another's hold.** A release naming an agent
  other than the holder refuses by construction; a desk
  that needs the card reassigns it by its own recorded
  act — succession stated on the card — never by a
  release written in the holder's name.
- **The revival mistaken for a release.** A claim posted
  after a release is a new hold with its own start; a
  record that reads the sequence as one continuous hold
  misstates both the hold's age and its holder's standing
  activity.
