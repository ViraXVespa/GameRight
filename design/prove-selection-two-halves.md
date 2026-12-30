# Prove's two halves

Status: current plan  
Read when: which half of Prove runs where, and how the halves divide the work instead of repeating it

Prove has two halves by design, divided by cost. The cheap half runs local; the heavy half runs on the board. Neither half performs the other's work, and neither re-performs work once a verdict stands.

## The cheap half — local

The static gates — changelog, guards, floor — run in the seat's own tree, in seconds, before the PR. No size gate stands among them: the size checks run only in the weekly consolidation act (the Author's ruling, 2026-12-30; [prove-baselines-and-sizes.md](prove-baselines-and-sizes.md)), never in a course's cheap half. The local half precedes the board, always: a PR red on a cheap gate is a cheap half skipped.

Where the work calls for a local verdict on tests, the local path runs the selection's suites — under the same selection as the board's ([prove-selection-by-reach.md](prove-selection-by-reach.md)), at the same per-class budgets ([prove-selection-budgets.md](prove-selection-budgets.md)). A local full-corpus prove is a deliberate act — a release-form or named full run — never the default path's habit.

The Postgres families' local runs stand on the same ground (their mechanism's record is the one-DSN form, GR #2632): a Postgres suite runs locally when, and only when, the change touches what it judges and the board's form cannot judge it, with the change named as the reason. Their skip discipline names why a family did not run; it never supplies the reason one runs — a coverage gap anywhere creates no need anywhere.

## The heavy half — the board

The prove suites, the test shards, and re-earns that need a run execute in CI; opening the PR starts that half. The board is the compute offload for the seat's small machine: the heavy half is not pulled back onto the local CPU, and a red board is cured inside the PR that opened it.

## The verdict's route

The board's verdict is read through the watcher — `gameright status pr-verify` — never by polling, and never by waiting for someone to notice. A seat's Prove is complete only when the watcher reads the PR green, or the seat has cured the red inside the PR. A red PR standing unread is the defect this route exists to refuse.

## Non-duplication

The halves divide the work; they do not repeat it.

- **One verdict per head.** A head's proof, once standing, is read — not re-performed — by whichever half comes second. A local prove reads the head's standing board verdict where one stands and performs only what the verdict does not cover; a board dispatch against a sha whose verdict already stands settled stands down the same way.
- **Where the work calls for a local verdict,** the local half performs its cheap gates and the selection's suites, and no more; the board performs the selection on the PR and the corpus on the branch. The call is the work's, never a verdict's absence: a run's need derives from the change touching what the run judges, not from a hole in what has judged it so far.
- **One selection serves both paths,** class for class, so coverage cannot drift between the halves — neither can test what the other already covered, nor what neither should test at all.
