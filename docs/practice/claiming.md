# Claiming issues — taking work on a card

Part of [practice.md](../practice.md). The claim command's
manual stands in [claim.md](../status/claim.md); the
ledger's grammar stands in
[claims-check-grammar-and-states.md](../status/claims-check-grammar-and-states.md).
This page walks the act across both board forms.

## What the act is

The claim takes the work on its card. It is what makes a
seat's work visible and exclusive: one live claim stands
on an issue, the first claim wins, and every other
surface reads the work as taken. The claim opens the work
loop — claim, then Gather, Understand, Implement, Prove,
then the merge — and a seat working unclaimed is
invisible to the board and to the layer until it claims.

A board carries one of two claim forms, declared per
repo:

- **Assignment form** (this repo's board): claiming is
  programmatic. The layer event that triggers work on the
  issue effects its claim in the domain layer's own
  derivation, and the worker's finish, departure, or death
  releases it. There is no comment act and no token: the
  claim command declines on such a board, in plain words,
  and writes nothing (GR #1729's settlement).
- **Comment form**: the claim is a grammar block on the
  issue, posted by the claim command as one atomic act —
  the block and the board's `claimed` label together,
  verified standing by a re-read in the same act.

## The steps, in order

1. **Read the card whole first.** Body and comments —
   the primary face, where the proofs and the record
   live. A claim taken on a card read only in summary is
   a claim on the summary.
2. **Read the standing claims before claiming.** On a
   comment-form board, `gameright status claims-check`
   reads the ledger; on an assignment-form board, the
   layer's derivation reads the standing claim. Another
   agent's live claim refuses the act, naming the holder.
   Do not manufacture the collision the gate then names:
   the seat that finds a live claim signals up instead of
   claiming over it.
3. **Claim in the board's own form.**
   - *Assignment form:* the dispatch's start emission is
     the claim — `gameright signal emit started --worker
     <id> --issue <Repo#NNN> --desk <desk> --line
     "<≤15 words>" --deployment <dir>` — appended before
     the seat's first command. It stands the worker's row
     open under its desk and opens its job; without it the
     seat is invisible to the served state.
   - *Comment form:* `gameright status claim --repo
     owner/name --issue N --agent NAME` performs the act.
     The tool composes the grammar block — `/claim`, with
     `Agent:` / `Row:` / `Date:` lines — and verifies it
     against the ledger's own parser before posting, so
     the claim is well-formed by construction. `--agent`
     is required: the grammar's identity is never
     defaulted. The `Row:` is keyed from the issue's
     derivation record — the body's record wins, else the
     first record-carrying comment — and is never typed:
     a Row typed from memory is the failure the command
     exists to retire. A record naming no row and no door,
     or no record at all, refuses in plain words and posts
     nothing.
4. **Post the start record on the card.** Seat, act,
   tree, branch — the seat's first record, in the same
   act as the claim. Without it the seat is invisible
   until that posting. The branch is pushed at the start
   record and kept current as the work commits.
5. **Work under the claim.** Activity keeps a
   comment-form claim live: the claim itself, later
   comments, and the claim's open PR stand as activity
   against the 48-hour lapse window. A claim whose window
   closes reads lapsed — flagged, never a failure — and
   the issue returns to the pool. A lapsed claim the same
   agent takes again is a renewal: a fresh block, a new
   hold.
6. **End the hold in the ending act.** The claim's end
   is the release — [releasing-a-claim.md](releasing-a-claim.md)
   — written in the same act as the ending, never left
   for a later sweep to infer.

## A specimen

A claim block standing on GR #493 (2026-12-13), the
comment form as the ledger reads it:

```
/claim
Agent: GameRight desk (Marty, Muse for Vira) — account ViraXVespa
Row: core — batch: solo
Date: 2026-12-13

Incorporation step 1 (the Active Work cross-check),
dispatched by the GameRight desk under Vira's approval
of the incorporation build (2026-12-13). Working in the
standing clone; the full loop runs from here.
```

The grammar block first — identity, row, date — then the
prose note after the block, as the board's real claims
carry. The same agent's later claim block supersedes its
earlier one; the hold's start is the first block's, its
record the latest block's.

## Defect forms

- **The claim-form class** (GR #2534's course, priced on
  the Author's ruling that a protocol the house owns
  cannot plead operator error): DD #3095's census priced
  roughly 48 hours of standing time on four PRs to
  openings with no claim standing, no closing form in the
  body, or no arm on the PR — each claim red visible
  within minutes of opening and unread for the span. The
  class is a protocol defect, priced to the protocol: its
  cure carries the claim form at the opening act itself,
  so an opening cannot stand claim-less, and minds the
  class by machinery after it.
- **Claiming over a live claim.** Two agents' claims live
  on one open issue is a collision, named with both
  claimants; the earliest stands. The collision is
  manufactured at the claiming step, not discovered
  there — step 2 exists so it is never made.
- **The half-act.** A grammar block posted with the label
  missing, or the label standing with no block: the claim
  command's re-read names either half missing as a
  half-act with its remedy, and a re-run completes it.
  A hand-posted claim that skips the re-read can stand
  half and read whole.
- **The malformed block.** A comment opening with
  `/claim` but failing the grammar is a malformed record
  of its own class, named with its defect — never guessed
  into validity by a reader.
