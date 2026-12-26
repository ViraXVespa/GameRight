# Local tool workflow (pc-offload)

Status: settled
Read when: a Local / Build session inventories files, runs a tool, reads a run summary, or writes a temporary script

The repository `pc-offload` skill is the default tool workflow for every Local / Build task; load it once after startup and reuse it after context breaks. This grants no local execution, runtime or network permission. These are project workflow conventions, not platform security permissions. The Cloud / Bot surface follows `protocol/surface-cloud.md` and its skills instead. Commands and flags belong to the tool catalogue (`gameright --help`, `generated/catalog.md`); `--help` is authoritative.

## Find and read

- A named door or job opens with the whole packet: `gameright slice expand --all` (or the MCP lookup that returns the packet). Do not page it, and do not file-read `session-context.md` or `session-plan.md`. A symbol the packet does not contain is one lookup of that symbol plus `gameright slice adjust` in the same turn. Do not list names or search every declaration to rebuild a plan the Approach already states.
- When the repository MCP is connected, use its lookup, check and protocol operations for those reads; otherwise `gameright look route`, `gameright look xref`, `gameright look func`, `gameright look changed` and `gameright doc code-map`. Do not use tree dumps, whole-file inventories or raw git output. Read the code actually being edited, not untouched siblings.
- After a distinct planned run, read `gameright look summary JOB` once, where JOB is the `_logs/<job>/` folder named on the RESULT line. Do not read raw `_logs/` files.
- Images default to isolated review (`gameright shot` review commands return a text report). A necessary direct reference needs the explicit task/session grant described in the `reference-access` skill; shell readers are not an alternative. Text questions use OCR first.

Where the project turns on the pre-tool hook (`gameright setup pretool`), the hook enforces these defaults. Do not disguise a command, change the working directory or use arbitrary inline Python to avoid it. A reference grant changes only selected direct image reads, not generation or host controls.

## Write and run

Write permanent edits to their real paths. For multiline code or Markdown written from a shell, write the body to a file first, then run the saved file; do not use `python -c` as a workaround.

A one-off script is staged under `_logs/agent-py/` and run with `gameright slice py --script _logs/agent-py/FILE`; it is deleted afterward unless `--keep-script` is set. Even then it is ignored, not a next-session tool. Reusable work belongs under the owning command with a catalogue row. Cleanup never targets a script outside `_logs/agent-py/`.

Use the repository's own runners for engine work (they select display, audio and locks). Real screenshots need a renderer; headless runs need the runner's headless settings.

## Finish and maintenance

Run the checks the change requires, not every catalogue command. Design and agent-doc edits require `gameright prove load-graph`. Summaries and logs stay ignored.

Extend an existing tool before adding another. A Bot asks {{owner}} before creating a new tool; new generic writers or broad skill changes need scope approval from {{owner}}. Report the command, benefit and remaining rough edges.
