# Gather — agent (one gather over the mapped context)
Skill: flow-gather-agent
Version: 3
Applies when: a flow run reaches the gather step run by an agent session — the step's language is flow-gather-agent
Summary: One gather over the project's mapped context — the packet trusted, bodies never re-read, lookups never repeated — producing the packet the flow runs on.
Routes: local, cloud

Address: this step stands at `job-cycle.gather` — resolve it with `gameright look route --job job-cycle.gather` and read the manual it names only on FAIL or for a flag.

1. Read the assignment once. It stays the assignment; a plan or a survey handoff does not replace it.
2. Refine the question before gathering: the systems the work touches, the outcome it turns on. A route card or a file inventory is navigation, not source review.
3. Gather once, over the mapped context: the code map (`design/code-map.md`), the routes (`design/routes.yaml`), and the lookup surfaces — `gameright look` packets and queries, and the project's own records where it keeps them.
4. Trust the packet. Where the packet and the code disagree, trust the code, correct the map in the same change, and edit.
5. Do not re-read a body the gather already holds, and do not repeat a lookup whose answer has not changed. A symbol the packet does not contain is one lookup of that symbol, plus the map correction, in the same turn.
6. Keep the working record as facts land: the outcome in one measurable line; open questions listing only what is still unanswered; changed files; latest results replaced, not appended. Do not paste a transcript of the files you read.
7. Produce the packet artefact and stop: the gather writes no approach — that is Understand's product.
