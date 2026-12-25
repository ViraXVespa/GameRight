# Survey handoffs and unit queues

Status: protocol
Read when: surveying several surfaces, saving a survey handoff, or resuming a unit queue

The agent implements the requested work. {{owner}} owns design and scope.

A normal task continues in its current session, and context breaks resume there too (`protocol/slice-cycle.md`). Use a survey handoff only when a broad survey has not begun implementation; it is not a retry or a compaction mechanism.

## Survey

1. Inspect text summaries: `gameright look route --digest --door D` (and `gameright shot flow --survey` when visual flows exist). A door with a unit queue is already ordered work, not a new survey.
2. State the findings; ask {{owner}} about unresolved intent and which group to work on first. Do not capture every screen for context. A baseline intentionally not taken during the survey is not a failed step.
3. After the answers, run `gameright slice start --handoff [--task ID]`. Fill the skeleton with intent, decisions, selected surfaces and order, relevant baselines, files and functions, failed attempts, and open questions. Use actual baseline paths and descriptions; a still is not a gameplay shot.
4. Run `gameright slice start --handoff` again to validate and save the task and any survey route edits. The tool prints the launch command for {{owner}}. Stop; do not launch it or implement from the survey session.

## Resume

For a committed handoff task, `gameright slice open --task ID` runs `gameright slice start --door D --from-task ID` itself; a saved survey's prompt names `--from-handoff PATH` to run first. That start restores saved survey context, writes `session-plan.md` when missing, and lists references to inspect without repeating the survey. Existing design answers stand unless new evidence changes them. `session-plan.md` is continuity for later turns in the same worktree; it does not replace this handoff or the task file.

Commit the task with the first implementation unit. Its `resume:` line remains {{owner}}'s launcher from the main checkout. The agent never runs that launcher.

## Unit queues and unfinished work

A task's `units:` and `done:` fields record progress. For a route-defined queue start with `--door`; for task-defined units pass `--task ID`. At unit completion, `gameright slice start --unit-done` updates progress and compacts completed notes while preserving decisions and open work.

Continue the remaining named units in the same session when they fit: a next unit gets the mechanical seed (`gameright slice plan --refresh --clean`) and closes that seed (index updates plus `gameright slice adjust approach`) before editing. Otherwise save the current task status, commit, and let {{owner}} open the next session with the next first command, exact remaining work, and result paths. Do not save stale session-fork commands as instructions.
