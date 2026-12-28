# The work loop — GUIP

Status: settled
Read when: any work begins — the loop every job runs, on every surface

The agent implements the requested work. {{owner}} owns design and scope.

Every job runs one loop: **claim → Gather, Understand, Implement, Prove → merge.** The claim takes the work on its card — issues are the task interface, design documentation is the information store — and the merge is the loop's tail, the landing act after Prove. The loop's slice form — its operative steps, records and gates — stands in [slice-cycle.md](slice-cycle.md).

## Gather — structured collection, not judgment

Gather assembles a clean packet from the documentation and code, scoped by the door/job the work stands under — relevance by that structure, not the gatherer's judgment. The weighing, concluding, and deciding are Understand's; a Gather return that weighs, recommends, or concludes is defective on its face (the Author's correction, 2026-12-19). The read-only investigation dispatched as its own scenario is **Audit**, a standalone beside the loop, not this stage renamed. Gather names the working session's own collection; an Audit's packet is its findings' record, ending at a filing. The naming settlement stands in [signal-conventions.md](../design/signal-conventions.md); the Audit posture and the investigation clause stand in the filing family ([filing.md](filing.md), [filing-fields.md](filing-fields.md)).

The documents, worked as their own scenario, are **Document** — a standalone beside the loop: a seat carrying what stands settled — a ruling, a correction, a design — into the design, protocol, and state documents owning it. Its scope is the corpus, not the code: the seat writes documents only, and a settlement whose home or form is itself unsettled goes back as a question, never onto a post-it. Its proof is the landing read back — the documents on the main line carrying the settled form, read from the landed state; a Document return reporting its own tree instead of the landing is defective on its face (the Author's ruling, 2026-12-27).

**The record is read at its primary face.** A system's decision record is its founding cards' full faces — bodies and comments, where the proofs and censuses live — read whole. Assembled syntheses are indexes into those records, never sources in their place; a card's Refs and seam records are part of its record and are followed. Historical claims — proved, stood, landed — are checked against the primary record of the act, never against current state alone. An assembled account carrying a settled fact its founding faces don't is a post-it: the fact moves to its home — the owning repo's design, protocol, or state for the general form, the surface's own protocol doc for surface-scoped operating content — or is struck; it is never maintained in parallel, and the house files keep only bare environment facts, with no operating content.

## Understand — its own step, and proved

Understand stands as its own step: folding it into Gather is the failure the loop's form exists to prevent; its skipping is the house's named recurring failure. **Comprehension is just Understanding, and Understanding is Proved** (the Author's ruling, 2026-12-26): Prove is not Implement's tail only — an Understanding is stated in checkable form and proved or refuted against the material before Implement builds on it. For a bug or a performance miss, that proof separates the cause from the symptom: cause before fix. The brief carries the seat's curiosity level, which sets the depth Understand pursues — never whether the work is understood ([curiosity.md](curiosity.md)).

## Implement

Implement the named outcome, not a guessed cause. Inside a settled design an agent decides freely; anything unsettled is asked first and waits for the answer. Its operative form stands in the slice cycle and the worker law ([worker.md](worker.md)).

## Prove — two halves

Prove has two halves (the Author's correction, 2026-12-17). **The cheap half is local and precedes the PR:** the static gates — file-cap, changelog, the guards, the floor — run in the seat's own tree, in seconds. **The heavy half runs on the board:** opening the PR starts it, and Prove is not complete until the verdict reads green — read through the PR watcher — or the red is cured inside the PR. A red PR standing unread is the defect, not the opening itself. **The watcher's cadence is events, not polls.** The verdict stands in the layer's record, so the watch reads when the landing machinery moves — a settlement on the head, a check-run's completion, the consumer's act — and a waiting seat states its wait by the event it waits on. A head with no settlement reads unsettled: the wait is the verdict; re-reading an unchanged head discharges nothing. A poll in the watch's place is a defect of the watch, not diligence (DD #3015's silent seat, 2026-12-27). Prove also reaches back: it proves an Understanding, not only an Implement's tail.

**The cheap half's route is the tree-built install in the seat's slot.** A gate's verdict names its judging install: the gates run as the slot install's `gameright prove …`, the tree's distributions (root metapackage, `packages/` set) built into it. The pool stands fixed to the surface's seat arrangement (the Author's correction, 2026-12-27): each slot a standing dir on the home volume, which keeps a heavy wheel build off a small `/tmp` — holding its install and scratch, the install refreshed when its tree changes, the scratch cleaned in place between phases by the queue's own acts, nothing per-act left as waste. On `PYTHONPATH` the tree's code names no install (the registry assembles from installed distributions): the prove gates refuse it (`judge-unnamed`), minting no verdict; the unit suites run under it.

**A proved-live pipeline carries its transfer.** When a build's pipeline proves live on the served state, the coordination act moves off the desk that performed it onto the signal chain, the transfer named on the record in the same act — what moved, what the desk stops doing, what the chain now carries. A pipeline that lights up and leaves its desk still coordinating by hand has landed half (the Author's direction, 2026-12-27).

**A correction binds and lands in one act.** A correction's binding (the hand performs it from the act) and its corpus landing are two faces of one act — effectiveness and permanence in the same breath. Where the landing rides a PR's course, the binding-by-hand is that act's interim face, not a phase before it; the meantime problem exists only where the two are performed as two acts at two times, and a record that splits them names the split as the defect (the Author, 2026-12-27: "It's both at once.").

**A settled-green PR lands as a standing act.** When a PR reads settled green — the required contexts green, mergeable, no cure outstanding on its face — its landing does not wait: the chain lands it where the machinery can carry the act, and the nearest free hand where it cannot, in the act the green settles. Every settled-green PR resolves as machinery; hands enter only on the exceptions machinery cannot perform — a conflict needing judgment, a red needing a cure — each a build's act, not a landing's. The emergency mark ([filing-fields.md](filing-fields.md)) is read for the record, not as a gate: a marked PR's landing carries the emergency form, the mark's face record and transfer standing on it. A green PR standing unlanded is a hand missing from a mechanical path (PR #2187's hour on a green board, 2026-12-27; the machinery build is GR #2188's).

## The loop's edges

- **The brief is the loop's dispatch form.** Its fields — the start record, the thread title, the curiosity level, the check disposition, the stand-down, and an Audit brief's why — stand in [worker.md](worker.md)'s "## The brief"; the seat's first act inside the loop is its start record on its card.
- **The loop as it stands has four stages.** Document is not a fifth stage: adopted on {{owner}}'s ruling (2026-12-27) as a standalone scenario beside the loop; the loop's stages are unchanged by it.
