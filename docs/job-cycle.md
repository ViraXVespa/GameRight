# The job cycle — Gather, Understand, Implement, Prove

The flow a piece of work follows in a GameRight tree,
whatever agent runs it and whatever the work is: **Gather,
Understand, Implement, Prove** (GUIP). One pass, in that
order, with a kept record the whole way. The phases are
cheap on purpose — the discipline is in what each phase
refuses to do.

## Gather — one gather

The gather is one pass over the project's mapped context:
the code map (`design/code-map.md`), the routes
(`design/routes.yaml`), and the lookup surfaces —
`gameright look` packets and queries, and the project's
own records where it keeps them. Refine the question
before gathering: the systems the work touches, the
outcome it turns on. A route card or a file inventory is
navigation, not source review.

- Read the assignment once. It stays the assignment; a
  plan or a survey handoff does not replace it.
- Trust the packet. Where the packet and the code
  disagree, trust the code, correct the map in the same
  change, and edit.
- Do not re-read a body the gather already holds, and do
  not repeat a lookup whose answer has not changed. A
  symbol the packet does not contain is one lookup of
  that symbol, plus the map correction, in the same turn.
- Keep the working record as facts land: the outcome in
  one measurable line; open questions listing only what
  is still unanswered; changed files; latest results
  replaced, not appended. Do not paste a transcript of
  the files you read.

## Understand

Separate the named outcome from a guessed cause. For a
bug or a performance miss, a reproduction is not evidence
of its cause: if the cause is not identified, instrument
first — add the cheapest missing signal, gated so
shipping behaviour is unchanged — and fix the cause the
evidence names.

An answered task needs no repeated opening questionnaire.
Ask only for what is missing, or for a discovery that
changes an earlier answer.

## Implement

Implement the named outcome, not a guessed cause. New
systems need an agreed owner, a design doc, and their
entry and save behaviour settled before code; helpers
inside one system are the implementer's call, while a
new cross-system owner, a live-module replacement or a
greenfield rewrite needs approval first.

- Update mapped assertions for behaviour you change. Add
  a check or a runner only when existing coverage cannot
  express the requirement.
- If blocked or awaiting a design decision, update the
  task and stop that work. Do not route around the block.

## Context breaks

A planned stop for compaction is part of the flow, not
an interruption of it.

- Stop when a compact would be safe: finish the operation
  already in progress — never interrupt a mutation, a
  test or a tool call — and stop before Prove, or before
  a follow-up Gather or Implement. Do not stop in the
  middle of the first Gather, or in the middle of the
  change that follows it, and do not keep working until
  an automatic compact fires.
- Before the stop, the kept record must already match
  the turn: write facts when they land, not for the
  first time at the stop. Discard raw exploratory
  output. Say the plan is current and that you are
  waiting.
- After a compact, resume from the record: one gather
  from the kept index. Do not re-walk the tree, and do
  not repeat lookups the record holds.

## Permissions and questions

Permission to access a tool or a file is not approval of
a design choice. Ask before changing behaviour, scope,
looks or cross-system ownership the task does not
settle. Dismissal or timeout is not approval.

- Before each question, send the facts it depends on:
  the current result, the relevant paths, the proposed
  change and the unknowns. Name new assets and
  dependencies with their alternatives and sizes, and
  disclose assumptions and shared effects.
- After a rejection, clarify before editing; after a
  second rejection, offer a reference rather than
  another guess.
- Report failed steps first, as failures, from the
  record — never reconstructed from memory. A step the
  task intentionally omits is not a failure. Report
  writes outside the worktree, and temporary or reverted
  changes that affect the work; do not claim there were
  none without checking.

## Prove

Use the cheapest check that would fail if the outcome
were wrong. In a GameRight tree that is the prove
family: `gameright prove prove` over the change — the
tree's own ruleset (`design/prove_rules.yaml`) selects
the checks — and `gameright status landing-check` before
the change opens as a pull request.

- Read each run's result once, in full; do not call
  unread errors harmless. A failed or stale baseline is
  not evidence: fix the cause and capture again.
- A same-command retry is for truncation, timeout, crash
  or a busy lock, once. Prove is one small corrective
  edit and one rerun; still red, stop and report where
  the log lives.
- Compare against the accepted intent and the reference,
  not merely against a previous run of the same code.
  Gates passing does not establish visual or audio
  acceptance; that stays with the owner's verdict.

## Finish

Update the affected docs, code-map rows and tunable
documentation in the same change. Every change ships a
changelog entry (see
[changelog/README.md](../changelog/README.md)). Close
the task only when its acceptance is met; otherwise
leave the exact remaining work recorded.

Report outcomes, the commands and their results, the
rough edges and the evidence. A gate that never ran is
reported as skipped, with why; a gate that ran red is
reported as red, with the log path. A skipped or red
gate is never dressed as a pass. Then stop: unfinished
work stays in its task for the next session.

## Source

Migrated 2026-12-14 (issue #544) from the
WhatDwellsBelow-demo harness: `design/build-job-cycle.md`,
with the prove discipline of its `BOT.md`. The demo's
tool names (`slice.py`, `wdb__lookup`, `gate.py`) are
that project's own machinery and are named here only as
provenance; the rules above are stated in GameRight's
terms. The demo's game-specific verification recipes
(smoke phases, shot flows) stay with the demo project —
they are its project layer, not the flow.
