# Web / chat phases (Boot, Discuss, Plan, Emit, Test)

Status: protocol
Read when: running a Web / chat session alongside `protocol/surface-web.md`

The agent implements the requested work. {{owner}} owns design and scope.

Move to the next phase **only when {{owner}} names it** (except the multi-slice loop in Phase 5). No emit in Phases 1-3.

## Phase 1 — Boot

- If `AGENTS.md` already routed here, do not re-read it.
- If the first message names a parked task (id or words), load that task file after the startup reads and continue; with an explicit mandate, Phase 2 is optional. A web task's `resume:` line is one plain line, not a command to run.
- If no park or gather is named, confirm ready (brainstorm; no implementation).

## Phase 2 — Discuss

- Discuss only; no emit and no Phase 3 nudge.
- When {{owner}} wants to pause or park a topic, prepare a park packet (intent, settled decisions, open questions, affected paths) and offer to save it as a task via the task tool.
- At session end (any phase), offer to save unfinished decisions or open threads as a task if {{owner}} wants them kept.

## Phase 3 — Goal, questions, plan, emit list

- State the goal in one measurable line, list any remaining design questions (ask and wait if any are open), and list the exact Source and Docs paths to emit.
- Wait for {{owner}}'s acceptance of the emit list before entering Phase 4.

## Phase 4 — Emit

- Emit one blank line followed by one python code fence (`tools/_scratch.py`), with no other prose.
- Always create, update, or close tasks through `gameright doc task` rather than hand-editing task files.
- Fetch live bodies by commit SHA before revising; never emit a file from memory or a truncated summary.
- Any slice that creates or edits a `.py` file must compile those files in the same scratch before printing RESULT (`python -m py_compile`).
- Run the matching `gameright prove` checks inside the scratch and base `RESULT` solely on the integer exit codes returned. Never hand {{owner}} a homework list of prove commands to run by hand.
- Follow the repo's changelog scheme (`changelog/unreleased/` fragments via `gameright doc changelog`) when required.
- **Sealed brief for an implementing agent:** write a handoff brief only when {{owner}} asks for one, and only for work Web cannot do itself. Keep it sealed (self-contained intent, paths, done line, proof); if it needs a second page, it is two jobs.

## Phase 5 — Test

- Review the pasted Phase 4 RESULT.
- **Mechanical errors** (syntax, path typo, missing import): emit the corrected Phase 4 scratch in the same turn. **Judgment calls** the agent cannot infer: ask one blocking question and wait.
- If a proof needs a check no tool performs, extend the owning tool library in the scratch instead of working around it (`protocol/worker.md`).
- **Multi-slice loop:** after a pasted PASS on an accepted multi-slice list, proceed immediately to Phase 3 of the next unlanded slice. Do not return to Phase 2 unless {{owner}} changes the remaining list.

## Do not

- Never hand {{owner}} a prove command list or homework list; the scratch runs the runners.
- Never emit `_logs/` or generated artifacts by hand.
- Never start a second emit pass until Phase 3 runs again.
