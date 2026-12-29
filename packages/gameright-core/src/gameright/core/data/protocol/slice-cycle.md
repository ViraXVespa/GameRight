# Slice job cycle

Status: settled
Read when: any surface gathers, understands, implements, proves, or finishes a slice or job

The agent implements the requested work. {{owner}} owns design and scope.

The cycle's steps are **GUIP — Gather, Understand, Implement, Prove**. Understand stands as its own step: folding it into Gather is the failure the form exists to prevent; its skipping is the house's named recurring failure. Prove is the older form's Verify. **Finish** is the landing act after Prove — docs, the commit, the report — not a fifth step. The loop stated whole stands in [guip.md](guip.md).

A **slice** is an {{owner}}-opened worktree/session; a **unit** is one piece of its task. A route **door** owns a system, and `door.job` selects one part. **Q0** means opening look, reference and bounds questions. **Door/job batching:** one PR carries a batch of related jobs; one commit carries one job.

## 1. Understand (Gather)

- **Q0 — the opening step.** Before the one gather, ask the opening look, reference and bounds questions. Ask only for missing look, reference, or bounds, or a discovery that changes an earlier answer; an answered task needs no repeated questionnaire. Do not capture unrelated screens or read another session's memory inbox.
- **One gather.** If a refined packet already stands, read the named task file whole and run `gameright slice expand --all` (the whole packet; do not page it or file-read `session-context.md`). Otherwise run the named `gameright slice start` command, close the mechanical seed before any edit: walk the edit, fix the index via `gameright slice adjust`, write the Approach.
- **Assignment primacy.** Read the named task file whole once; it stays the assignment — `session-plan.md` does not replace it or a survey handoff. Any launcher section (`## Next Steps (User Only)` or `resume:`) is {{owner}}'s, never an agent command.
- **Approach is a hypothesis.** If the Approach disagrees with the inlined code, trust the code, update the Approach with `gameright slice adjust approach`, then edit.
- **No re-reads.** Do not re-read a core body the packet already holds. A symbol the packet lacks is one lookup plus `gameright slice adjust` (`add-func`, `add-doc`, `add-file`, or `promote`) in the same turn, without re-reading the packet. Open a candidate on demand (`gameright slice expand --only ID`) plus `promote` in that turn.
- **Kept record vs index.** Change the index below `<!-- gathered -->` and the Approach only via `gameright slice adjust`. Update the kept heads as facts land: Outcome (one measurable line), Open questions (unanswered only), Changed files (edited paths), Latest results (replaced, not appended: decision, next action, result/log paths, job id). Never paste a transcript.
- **Summaries only.** Read a run's RESULT via `gameright look summary JOB`; never open `_logs/` directly. `gameright look changed` is for earlier work, not a first unit. Read the shared worker protocol once if task docs are missing.
- **Cause before fix.** For a bug or performance miss, separate reproduction from evidence of its cause. If the cause is unknown, instrument first.

## 2. Prepare and implement

- Add the cheapest missing signal, gated so shipping behavior is unchanged. If blocked or awaiting design, update the task and stop.
- Implement the named outcome, not a guessed cause. New systems need an agreed owner, design doc, save/entry behavior and prove coverage before code. Helpers inside one system are implementer decisions; a new cross-system owner, live-module replacement, or greenfield rewrite needs approval first.
- **Fixes along the way are freebies:** a fix made in a work's own course rides its PR — no separate PR, card or landing. Noted on its record; documented where it changes something important, in terms of what it changes, never in generic improvement language. A fix wanted on a card is filed and claimed in place in the same act, checked against its door/job's standing work; a conflicting freebie is gated — held as blocked, never ridden through.
- Update mapped assertions for behavior you change. Add a check or runner only when existing coverage cannot express the requirement.
- Run the project's load check for changed code once edits complete. Tool or doc-only work needs no gameplay run merely for a screenshot.
- **Second topic door:** any second system touched needs its own source and doc review; unresolved design goes to {{owner}} first.

## 3. Verify

- Use the cheapest check that would fail if the outcome were wrong (`gameright prove`, driven by the tree's `design/prove_rules.yaml`; route in [guip.md](guip.md)).
- A failed or stale baseline is not evidence: fix the cause and capture again. Review wide first, then details; compare against accepted intent and an {{owner}}-confirmed reference, not merely a previous run. Visual review defaults to isolated review; OCR is for text, not shapes. Gates passing does not establish visual or audio acceptance.
- Read each run's result and summary once via `gameright look summary JOB`. Do not call unread errors harmless. A same-command retry is for truncation, timeout, crash, busy lock or wrong scene, once. Prove is one small corrective edit and one rerun; still red, stop and report the log path. Retries stay in the session that ran it.

## 4. Finish

1. Update affected docs, code-map rows and tunable docs in the same change. Add a changelog fragment where the repo requires one. Close the task only when acceptance is met (`gameright doc task done ID`); otherwise record exact remaining work. Unit queues use `gameright slice start --unit-done`, continuing here when the work fits.
2. Commit with `gameright slice commit` (refuses without a passing gate newer than the edits; never pushes). Push only with plain `git push` to the slice branch, without overwriting another session's work; never push `main`, never force-push.
3. If a gate never ran, pass `--gate-skipped WHY`; if it ran red, pass `--red-gate LOGPATH`. These preserve the failure, never a green result. Do not wait for extra approval to commit authorized work.
4. Report outcomes, commands, results, rough edges and evidence. Show before/after visuals together when confirmation is needed. Then stop; unfinished or red work stays in its task for the next {{owner}}-opened session.

## Context breaks (authoritative rule)

- **A planned compact stop is mandatory.** Stop and wait at the planned point: do not continue into the next phase until an automatic compact fires. {{owner}} compacts, or explicitly says continue.
- **Safe stop points.** Finish the operation in progress — never interrupt a mutation, test, or tool call. A compact is safe before Verify/Prove and before a follow-up Gather or Implement; never stop mid-first-Gather or in the Implement following it.
- **Plan current before stop.** Write kept sections and index updates as facts land, not first at the stop. Discard raw exploratory output. Tell {{owner}} the plan is current and you are waiting; resume in session.
- **Post-compact resume.** Run one `gameright slice expand --all` from the current index, then continue; do not re-run `slice start`, re-walk the tree or repeat lookups the packet holds.

## Permissions and questions

- Permission to access a tool or file is not approval of a design choice. Ask before changing behavior, scope, looks, or cross-system ownership the task does not settle — even under always-allow access. Dismissal or timeout is not approval. Offer useful alternatives; do not recommend a look or feel as a technical necessity.
- Before each question, send its facts: current result, relevant paths, proposed change, unknowns. Name new assets or dependencies, with alternatives and sizes; confirm access before use. Disclose assumptions and shared effects, including other callers found by `gameright look xref`. After rejection, clarify before editing; after a second, offer a reference, not another guess.
- Put failed steps first as `Did not work: COMMAND REASON`. `gameright slice start --failed` supplies the actual failed results since the last ask — never reconstruct from memory. A step intentionally absent from the task is not a failure. Report outside-worktree writes and temporary or reverted changes; never claim none without checking.
