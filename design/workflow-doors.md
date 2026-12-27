# The workflow doors

Status: current plan  
Read when: the workflow doors' design — what a door is, the routing table, and the fourteen doors stated by cluster  
Code: `design/routes.yaml` (code-map: `slice`, `skills`, `agent routes`, `flow`)

A door is the unit that carries jobs. Every piece of work in the harness is addressed as `door.job`: the door names the system the work belongs to, the job names the part of that system the work touches. The routing table — `design/routes.yaml` — is the declaration the whole form stands on: one entry per door, naming its file (the manual or protocol the door opens onto), when it is read, the code-map systems it governs, and its jobs.

## The design

- **The address is the routing.** The packet a worker receives, the verdict a check returns, and the batch a dispatch forms all key on `door.job`. Work that cannot be addressed cannot be routed, batched, or judged — so every system takes a door decision: it stands under a door's `systems:` list, or it stands in the `doorless_systems` declaration by deliberate decision (this tree's one: the root suite, [root-suite.md](root-suite.md)). An undecided row fails the roadmap check; a batch packet on an undecided row refuses outright.
- **A door whose work is indivisible says so.** A door may declare `jobs: {}` with its reason at its entry, rather than inventing parts; conventions and adding-a-command stand so in this tree.
- **The table is data, judged like code.** The routing check judges a declared join like the code map itself; the boot chain's read set is declared in the same table (`boot_max`, `boot_budgets`), so the cost of a cold start is a stated figure with a cap, not an accumulation.
- **Standing jobs are no door's.** The maintenance jobs (the sweeps and the refactorer jobs) stand in the table's `worker_jobs` section under their charter, run by a session that did not build what it cuts.

## The fourteen doors, by cluster

- **The work cycle** — [workflow-doors-work-cycle.md](workflow-doors-work-cycle.md): slice, filing, job-cycle, flow — the doors that carry a piece of work from assignment to landing.
- **Agent configuration** — [workflow-doors-agent-configuration.md](workflow-doors-agent-configuration.md): agent-routes, conventions, skills — the doors that declare how agents are set up and what they carry.
- **The project lifecycle** — [workflow-doors-project-lifecycle.md](workflow-doors-project-lifecycle.md): adding-a-command, publishing, adopting, game-setup, install, non-godot, godot-ship — the doors that bring a project into the harness and carry it to release.

The remaining doors (core, doc, prove, look, media, img, godot, godot-shot, signal, status, setup, roadmaps) open onto their systems' own design records — this family's fourteen are the doors whose subject is the workflow itself.

## Jobs

| Job | Open |
|---|---|
| The work cycle doors | [workflow-doors-work-cycle.md](workflow-doors-work-cycle.md) |
| The agent-configuration doors | [workflow-doors-agent-configuration.md](workflow-doors-agent-configuration.md) |
| The project-lifecycle doors | [workflow-doors-project-lifecycle.md](workflow-doors-project-lifecycle.md) |
