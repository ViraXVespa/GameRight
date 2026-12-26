# Documentation facade splits
Skill: doc-facade
Version: 2
Applies when: the owner or the status worklist names a documentation facade sweep, or a topic doc stands over its declared budget
Summary: Split an oversized topic door into a facade and siblings, or trim repeated rules, with no change of meaning, in a docs-only Bot PR.
Routes: local, cloud

Docs-only. Do not mix size, reuse, extract, relocate or optimization work into this flow. No live source edits unless a code-map path must stay accurate. The three folders: `design/` holds design, `protocol/` procedures, `state/` records.

1. Boot: fetch; on a fresh docs PR after a squash, a new branch from `origin/main`; continuing an open docs PR, stay on its branch.
2. Read set: this skill, the doc index row for the door; after inventory only that door and its new siblings. Do not concatenate all siblings into context.
3. Inventory: `gameright prove docs-size`, ranked. Show the worklist; do not edit yet. Pick one topic door not already facaded this sweep.
4. Split: move existing prose into siblings; one door may become several. The door keeps its status, read-when, code line and a job table covering every former top-level section. Live snapshots travel with their sibling. Callers keep linking the facade path unless they need one sibling. Cut routing without losing comprehension; do not change what the docs say.
5. Links and index: fix links, index rows and `design/routes.yaml` jobs. No "see also" footers. Find stale "read the whole of X" wording.
6. Changelog: one entry for the PR.
7. Prove once per batch of doors: the Bot prove list, `gameright prove load-graph` and stale-reference checks. A moved section gets its routes entry.
8. Ship: commit, push to the open Bot docs PR or open one. Stop after the named count of doors. Never push `main`; never merge.

Trim sweep, when the owner asks: `gameright prove docs-size --dupes`; one canonical home per repeated rule with one-line pointers; cut boot files hardest; keep line endings. Design choices that are the owner's go in the PR body as numbered questions with options, never guessed.

Report: door and sibling paths, bytes before and after, PR URL, verdicts, next oversized doors left.
