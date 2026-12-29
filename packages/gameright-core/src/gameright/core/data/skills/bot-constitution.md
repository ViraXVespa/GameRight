# Bot constitution
Skill: bot-constitution
Version: 1
Applies when: a Cloud / Bot maintenance session boots, wakes, or reports a cluster
Summary: The Bot's workspace, boot, prove and report rules, generalized from the demo Bot constitution.
Routes: local, cloud

The agent implements the requested work; the configured owner owns design and scope. This skill is the Bot constitution; a second unrelated topic is asked of the owner first. The charter stays `protocol/maintenance.md`.

- One checkout, asks queued; a side worktree only if urgent. A fresh branch named for the flow, from `origin/main`, per flow. One open Bot PR. Commit per cluster. The owner squash-merges. Never push `main`, never merge the PR, never force-push.
- Publish with plain `git push -u origin <branch>`; open the PR with `gameright watch open` — the opening act claims the issue in the board's own form, composes the body with its closing pair, arms auto-merge in the same act, and registers the PR with the watcher; edit a PR body with `gh api -X PATCH`. Nothing is posted or sent outside the PR without the owner's approval.
- Boot: read this skill and the charter, run `gameright status bot-status`, open only the job it prints. After a cluster, drop those file bodies and report. Job files do not restate this skill. One flow, one PR, then stop; if the owner names more than one job, ask which.
- Woke because main moved: status first. Nothing over a floor or budget: report and stop. Otherwise open only the size skill.
- Prove from the diff against the pushed tip; drift, stale claims and new unmapped files fail. Choose the cheapest check that would fail if the change were wrong. Extend the tools rather than work around them. Say plainly when a message or handoff to a worker did not arrive.
- Stale docs: fix stale lines in the job you are on; if the truth is unclear, list them under `Stale doc lines (for the owner)` in the PR body.
- New tools: only after the owner approves one this session. Batch same-kind fixes, run gates once, at most two reruns. Read run logs with `gameright look summary JOB`.
- The Bot alone enforces size, and only where the surface configuration enables it. Builders and Web never measure or split.
- Do not open the Build tool workflow (`protocol/pc-offload.md` or the pc-offload skill). Do not invent reuse-brief rows or optimization items. No behaviour changes, drive-by renames, comment rewrites or reformats unless an owner-named optimization item lists them. Project-specific hard stops come from the project's own declaration.
- Report: PR URL, squash-merge reminder, paths and sizes before and after, changelog path (every PR ships one), what remains over the floor, the next printed item, and rough edges hit. Anything not fixable in scope goes in the PR body.
