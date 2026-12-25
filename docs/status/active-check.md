## The Active Work cross-check: `gameright status active-check`

The block the report lifts is hand-written prose in the
checkpoint, and a rendering can only lift it — it cannot say
whether the boards agree with it. The cross-check compares
the block with the watched boards, in both directions: every
stream the block names must have **live work** on its board,
and every stream with live work must be named. Live work is
defined mechanically, so the check never stands on a
judgment: a stream's repo has at least one open PR, or at
least one open issue carrying a live claim. A claim is a
comment in the contributor protocol's §3 grammar — it opens
with `/claim` and carries `Agent:` / `Row:` / `Date:` lines
— and it is live while the protocol's expiry leaves it
standing: a claim with no PR and no progress note within 48
hours lapses. The check measures the progress-note half from
the board (the standing claim's last activity is the later
of the claim itself and any comment standing after it on the
issue); the PR half is the named simplification — a claim
kept alive only by a PR, with no comment activity inside 48
hours, reads as lapsed here, because PR linkage is the
claims ledger's computation, not this check's. A holder's
release is likewise not parsed here — the release grammar
stands in the claims ledger, and this check, which asks
only whether a stream has shown live work, still reads a
released claim live until it lapses. The exact reader is
the ledger; this reader stays loose, and says so.

The check runs in two forms over the same inputs:

- **Inside `status report`.** The report hands the block's
  entries to the packet build, which computes the verdicts
  from its own repo read plus one claims read per repo and
  records them as the packet's `active_work` section —
  per-stream verdicts, the open-PR and live-claim counts
  behind them, and the read's provenance. The rendered report
  prints the agreement in its Active Work area when the block
  and the boards agree, and one plain-words line per failing
  stream when they do not; the render stands either way,
  because the report is the surface the finding belongs on,
  and the run's fields carry the check's state
  (`active_check`, `active_problems`) for a caller gating on
  it. The check consumes no delta window of its own — it
  reads only, and the run's watermark movement is the
  packet's, exactly as a run without the check moves it.
- **Standalone.** `gameright status active-check` reads the
  configured checkpoint and the boards, writes nothing,
  moves no watermark (the state file is never opened), and
  fails on a mismatch or on a board it could not read, so the
  driver or the heartbeat can gate on its exit. Its input
  refusals are the report's: a config problem, no checkpoint
  configured, a checkpoint that is not a file, a block
  absent, empty or malformed — each named before any board
  is read.

Neither form passes silently or vacuously: a repo whose read
failed is a named unknown in the section, never a zero, and
nothing named with nothing live anywhere is the named
**idle** state, stated as such.
