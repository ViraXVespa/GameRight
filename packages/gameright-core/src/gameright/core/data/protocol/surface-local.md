# Local surface path

Status: settled
Read when: starting or resuming a surface that runs on a house machine and can write a worktree {{owner}} opened there

Surfaces are classified by shape, never by product (GR #2286). The Local shape: a driver on the surface's own machine reads its store directly (the Surface Monitor's local form), its wake is the LISTEN form on the layer's channels, and it works in checkouts on that machine — the machine may be {{owner}}'s own or a hosted one; the directly-read store is what makes it local. Standing instances in this house: Grok CLI on {{owner}}'s laptop, working the slice cycle below; and Muse main with its desks on the Muse VM, whose store is the agents folder the Monitor reads and whose dispatch and routing law stands in `protocol/worker.md` and their own records, not in the slice steps.

The agent implements the requested work. {{owner}} owns design and scope.
Inside a settled design an agent decides freely; anything unsettled is asked first and waits for the answer.

Work in the {{owner}}-opened worktree, never on `main`, and never force-push. Platform permissions and secret protections always apply.

## Acts on {{owner}}'s machine

A runner or job on {{owner}}'s machine executes in her session, at her privilege. **No admin-context act on her machine without her knowing first.** Routine work that needs admin at all is a configuration defect: name it as one, never take it as a route (her caution, 2026-12-27).

## Directing a marked course (privacy mode)

A desk on this surface may direct a course to run private: name the mark in the brief, and the seat's started emission carries `--private` (started only). The mark is the desk's statement, never inferred from the work's content. From the moment it stands, nothing under the course's names — the worker name, the agent id — lands in the layer: no worker row, no movement, no count; the read layer's standings exclude them, and the queue's rows present the take as `private-take` with its path withheld, the take standing and the course running. The layer's internal record keeps the true names — the queue's base rows stand whole and the machinery reads them; the mark's own row carries only name, moment and desk. The mark is never retroactive: evidence standing before it is pre-mark history it does not reach. There is no unmark: a dispatch that should not have been private is a new dispatch, not a retraction, and a marked name keeps its first mark.

## Start or resume

1. If the first message says a gather already refined the packet, do not run `gameright slice start`. First turn: read the named task file whole (when named) and run `gameright slice expand --all` (do not page it or file-read `session-context.md`).
2. Otherwise run the `gameright slice start` command the first message names before any other read or memory lookup. If `slice start` refuses because this is not a slice worktree, stop and report; do not improvise a replacement checkout.
3. Read `protocol/worker.md` and `protocol/slice-cycle.md` for shared law, context breaks, verification, and finish. Use `protocol/handoff.md` for survey handoffs and unit queues.
4. Only {{owner}} launches implementation sessions (`gameright slice open`). Never fork or launch a second implementation session, and never edit the main checkout.

## Work and finish

- Follow `protocol/slice-cycle.md` for Gather/Understand, Prepare/Implement, mandatory planned compact stops, Permissions/Questions, Verify, and Finish.
- Keep `session-plan.md` current as facts land; change the index and Approach only via `gameright slice adjust`. Read run logs via `gameright look summary JOB`, never by opening `_logs/`.
- Commit with `gameright slice commit` (which checks for a passing gate newer than edits and never pushes), then push with plain `git push` to the slice branch when authorized. Report outcomes, commands, rough edges, and evidence, then stop.
