# System pass
Skill: system-pass
Version: 2
Applies when: the owner names one game or project system to organize end to end
Summary: Organize one system so its route door and jobs say which files to touch, with behaviour-neutral dependency refactors only.
Routes: local, cloud

Goal: after the pass, an agent can open `design/routes.yaml`, follow the door to the job page, and know exactly which files to touch, and the project's dependency check groups that system so bad cross-system routes get flagged.

1. Setup: work in a dedicated worktree on the latest active branch; never take over the shared checkout or another bot's worktree. Keep a running plan outside the repo, including a high-risk list of refactors skipped for behaviour risk, to hand to the owner at the end.
2. Baseline: run the project's dependency or health graph and keep its cycles, findings, cross-group links and ungrouped files; read only RESULT lines, detail only on FAIL.
3. Scope: list the system's files from its code-map row and folder. Find cycles touching them and outside code reaching past the facade into helpers.
4. Refactor, behaviour-neutral only: break cycles by moving shared code into a small leaf helper; keep the facade API through thin delegates; replace outside reach-ins with a facade method; pass inputs in instead of reaching up; move misplaced files with `git mv` and update every reference. Do not move a widely shared file if the move risks a new cycle; declare it public in the door instead. Leave high-complexity functions alone when splitting risks behaviour; add them to the high-risk list.
5. Grouping: one dependency-check group per door or code-map system, with rules that flag a system reaching into unrelated systems. Shared leaf helpers get no inbound rules.
6. Routes and docs: the door is a short facade with a code line, the reach-in rule and a job table; each job gets a sibling page and a unique read-when phrase. Job keys are unique across the tree. Reuse an existing job rather than duplicating one. Keep routes, index and both facades in sync when a section moves.
7. Prove: load-graph, code-map check, the affected suites, and the dependency graph compared with the baseline.
8. Ship and stop: commit per cause cluster, push plainly, one PR. Never push `main`; never merge.

Report: system, cycles and reach-ins fixed, routes and docs changed, graph before and after, high-risk items deferred, PR URL.
