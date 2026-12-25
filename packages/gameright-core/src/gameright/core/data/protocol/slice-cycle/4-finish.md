## 4. Finish

1. Update affected docs, code-map rows, and changed tunable docs in the same change. Add a changelog fragment where the repo requires one. Close the task only when acceptance is met (`gameright doc task done ID`); otherwise record exact remaining work. Unit queues use `gameright slice start --unit-done` and continue in this session when the remaining work fits.
2. Commit with `gameright slice commit` (which refuses without a passing gate newer than the edits and never pushes). Push only with plain `git push` to the slice branch; resolve conflicts without overwriting another session's work; never push `main` and never force-push.
3. If a gate never ran, pass `--gate-skipped WHY`; if it ran red, pass `--red-gate LOGPATH`. These preserve the failure, never a green result. Do not wait for extra approval just to commit authorized work.
4. Report outcomes, commands and results, rough edges, and evidence. Show before/after visuals together when visual confirmation is needed. Then stop; unfinished or red work stays in its task for the next {{owner}}-opened session.
