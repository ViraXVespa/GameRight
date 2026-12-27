# Slice job cycle

Status: settled
Read when: any surface gathers, understands, implements, proves, or finishes a slice or job

The agent implements the requested work. {{owner}} owns design and scope.

The cycle's steps are **GUIP — Gather, Understand, Implement, Prove**. Understand stands as its own step: folding it into Gather is the failure the form exists to prevent, and its skipping is the house's named recurring failure. Prove is the step the cycle's older form called Verify. **Finish** is the landing act that follows Prove — docs, the commit, the report — not a fifth step of the loop. The loop stated whole stands in [guip.md](guip.md); this cycle is its slice form.

A **slice** is an {{owner}}-opened worktree/session; a **unit** is one piece of its task. A route **door** owns a system, and `door.job` selects one part. **Q0** means opening look, reference, and bounds questions. **Door/job batching:** one PR carries a batch of related jobs; one commit carries one job.

## 1. Understand (Gather)

- **One gather.** If a refined packet already stands, read the named task file whole once and run `gameright slice expand --all` (the whole packet; do not page it or file-read `session-context.md`). Otherwise run the `gameright slice start` command the first message names and close the mechanical seed before any edit: walk the edit, fix the index with `gameright slice adjust`, and write the Approach.
- **Assignment primacy.** Read the named task file whole once; it stays the assignment. `session-plan.md` does not replace it or a survey handoff. Any launcher section (`## Next Steps (User Only)` or `resume:`) is {{owner}}'s launcher, never an agent command.
- **Approach is a hypothesis.** If the Approach disagrees with the inlined code, trust the code, update the Approach with `gameright slice adjust approach`, then edit.
- **No re-reads.** Do not re-read a core body the packet already holds. A symbol the packet lacks is one lookup of that symbol plus `gameright slice adjust` (`add-func`, `add-doc`, `add-file`, or `promote`) in the same turn; do not re-read the packet that turn. Open a candidate on demand (`gameright slice expand --only ID`) plus `promote` in that turn.
- **Kept record vs index.** Change the index below `<!-- gathered -->` and the Approach only via `gameright slice adjust`. Update the kept heads as facts land: Outcome (one measurable line), Open questions (unanswered only), Changed files (edited paths), Latest results (replaced, not appended: decision, next action, result/log paths, running job id). Never paste a transcript of files read.
- **Summaries only.** Read a run's RESULT via `gameright look summary JOB`; never open `_logs/` directly. `gameright look changed` is for earlier work, not an untouched first unit. Read the shared worker protocol once if task docs are missing.
- **Cause before fix.** For a bug or performance miss, separate reproduction from evidence of its cause. If the cause is unknown, instrument first.
- **Q0.** An answered task needs no repeated opening questionnaire. Ask only for missing look, reference, or bounds, or a discovery that changes an earlier answer. Do not capture unrelated screens or read another session's memory inbox.

## 2. Prepare and implement

- Add the cheapest missing signal, gated so shipping behavior is unchanged. If blocked or awaiting design, update the task and stop that work.
- Implement the named outcome, not a guessed cause. New systems need an agreed owner, design doc, save/entry behavior, and prove coverage before code. Helpers inside one system are implementer decisions; a new cross-system owner, live-module replacement, or greenfield rewrite needs approval first.
- Update mapped assertions for behavior you change. Add a check or runner only when existing coverage cannot express the requirement.
- Run the project's load check for changed code once edits are complete. Tool or doc-only work does not need a gameplay run merely to obtain a screenshot.
- **Second topic door:** any second system touched needs its own source and doc review; unresolved design goes to {{owner}} before implementation.

## 3. Verify

- Use the cheapest check that would fail if the outcome were wrong (`gameright prove`, driven by the tree's `design/prove_rules.yaml`).
- A failed or stale baseline is not evidence: fix the cause and capture again. Review wide view first, then details; compare against accepted intent and a reference {{owner}} confirmed, not merely a previous run of the same code. Visual review defaults to isolated review; OCR is for text, not shapes. Gates passing does not establish visual or audio acceptance.
- Read each run's result and summary once via `gameright look summary JOB`. Do not call unread errors harmless. A same-command retry is for truncation, timeout, crash, busy lock, or wrong scene, once. Prove is one small corrective edit and one rerun; still red, stop and report the log path. Retries stay in the session that ran the check.

## 4. Finish

1. Update affected docs, code-map rows, and changed tunable docs in the same change. Add a changelog fragment where the repo requires one. Close the task only when acceptance is met (`gameright doc task done ID`); otherwise record exact remaining work. Unit queues use `gameright slice start --unit-done` and continue in this session when the remaining work fits.
2. Commit with `gameright slice commit` (which refuses without a passing gate newer than the edits and never pushes). Push only with plain `git push` to the slice branch; resolve conflicts without overwriting another session's work; never push `main` and never force-push.
3. If a gate never ran, pass `--gate-skipped WHY`; if it ran red, pass `--red-gate LOGPATH`. These preserve the failure, never a green result. Do not wait for extra approval just to commit authorized work.
4. Report outcomes, commands and results, rough edges, and evidence. Show before/after visuals together when visual confirmation is needed. Then stop; unfinished or red work stays in its task for the next {{owner}}-opened session.

## Context breaks (authoritative rule)

- **A planned compact stop is mandatory.** Stop and wait. Do not continue into the next phase, and do not keep working until an automatic compact fires. {{owner}} compacts, or explicitly says continue.
- **Safe stop points.** Finish the operation already in progress — never interrupt a mutation, test, or tool call. A compact is safe before Verify/Prove, and before a follow-up Gather or Implement. Never stop in the middle of the first Gather or the Implement that follows it.
- **Plan current before stop.** Write the kept sections and index updates when facts land, not for the first time at the stop. Discard raw exploratory output. Tell {{owner}} the plan is current and that you are waiting. Resume in the same session.
- **Post-compact resume.** Run one `gameright slice expand --all` from the current `session-plan.md` index, then continue. Do not re-run `slice start`, do not re-walk the tree, and do not repeat lookups the packet holds.

## Permissions and questions

- Permission to access a tool or file is not approval of a design choice. Ask before changing behavior, scope, looks, or cross-system ownership the task does not settle — even under always-allow access. Dismissal or timeout is not approval. Offer useful alternatives; do not recommend a look or feel as if it were a technical necessity.
- Before each question, send the facts it depends on: current result, relevant paths, proposed change, and unknowns. Name new assets or dependencies with alternatives and sizes; confirm required access before use. Disclose assumptions and shared effects, including other callers found by `gameright look xref`. After rejection, clarify before editing; after a second rejection, offer a reference rather than another guess.
- Put failed steps first as `Did not work: COMMAND REASON`. `gameright slice start --failed` supplies actual failed results since the last ask — never reconstruct them from memory. A step intentionally absent from the task is not a failure. Report outside-worktree writes and temporary or reverted changes; do not claim none without checking.
