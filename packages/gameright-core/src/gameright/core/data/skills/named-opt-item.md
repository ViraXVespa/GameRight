# Named optimization item
Skill: named-opt-item
Version: 2
Applies when: the owner names one optimization item id
Summary: Implement exactly one owner-named optimization task file, finish it in the same PR, then stop.
Routes: local, cloud

Items are task files under `design/tasks/` (for example `opt-<N>.md`), read and closed with `gameright doc task`. The owner names one item id. Do not start other pending items, and do not invent items, numbers or extra clusters. Do not mix size, reuse, docs or extract flows into this PR unless the item says so.

1. Boot: fetch; a fresh branch named for the item from `origin/main`.
2. Status: `gameright status bot-status`, confirm the open item ids.
3. Load the item: `gameright doc task show <id>`, then read that one task file. Do not open other task files.
4. Read set: the item, one code-map row, only the files the item lists.
5. Inventory first: do not edit until the duplication or shape the item describes is real and listed. Dead-code items: `gameright prove unused` as a report first; review before any apply.
6. Implement only that item, in the owner or module it names. No new systems, no player-facing design, no invented extras. Touched files stay under the floor the project declares.
7. Finish it in the same PR: write the changelog entry first, then `gameright doc task done <id>`.
8. Prove: the Bot prove list, once after the batch of edits; read only RESULT lines, detail only on FAIL.
9. Ship and stop: commit, push plainly, open one PR. Never push `main`; never merge.

Report: item id, inventory findings, paths changed, verdicts, PR URL, remaining open item ids.
