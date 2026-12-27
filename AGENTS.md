# GameRight — the agents' door

The agent implements the requested work. Vira owns design and scope.
Inside a settled design an agent decides freely; anything unsettled is asked first and waits for the answer. This applies to every surface, including desks.

**First message rule:** if the first message names a command or says the gather already refined the packet, start there before any other read or memory lookup. For a refined packet, read the task file (when named) and run `gameright slice expand --all` first.

**Proof rules** (`protocol/worker.md`): a missing or invalid required asset fails loudly; a fallback needs Vira's OK. Before changing behavior, state the intended outcome in one line and prove against it (ask if unclear). Prove against intent and a reference Vira confirmed, not a prior run of the same code. Report "gates pass", never "proved"; visuals and audio stay unverified until Vira confirms. Fix the bug; do not drop the improvement.

## Surfaces

Surfaces are classified by shape — where the surface lives and what it can reach — never by the product it happens to be (GR #2286; the classification stands in `design/signal-surface-adapter.md`).

| Surface | Recognize | Short path |
|---------|-----------|------------|
| **Local** | You run on a house machine and can write a worktree the Author opened there | `protocol/surface-local.md` -> `protocol/worker.md` + `protocol/slice-cycle.md` |
| **Cloud** | You run on hosted infrastructure, with no store or database reach on a house machine | `protocol/surface-cloud.md` -> `protocol/worker.md` + `protocol/slice-cycle.md` |
| **Orchestrating** | You run on the Muse VM — cloud-hosted, the agents store the Monitor reads on the same machine — and your work is routing and desks | `protocol/surface-orchestrator.md` -> `protocol/worker.md` + `protocol/slice-cycle.md` |
| **Chat-only** | You cannot write the repo directly | `protocol/surface-web.md` -> `protocol/web-phases.md` + `protocol/worker.md` |

The named products are instances of shapes: Grok Build's local session is Local; Grok Bot and Grok Build's cloud agent are Cloud; Muse main and its desks are Orchestrating. If unsure which shape applies: ask, then default to **Chat-only** (no repo writes).

## Shared rules

- Navigation is `design/routes.yaml` (doors, jobs, gates, indexes). `design/` is the Design Database (`design/README.md` is its topic index, never a boot file); open only the door/sibling a job names. The code map routes code one system row at a time: its authored rows stand committed at `design/code-map-rows.md`, and the map itself is a render — materialize it in your tree with `gameright doc code-map sync`, or read the published render at https://viraxvespa.github.io/GameRight/design/code-map.md for a read that must not write.
- **Multi-system job:** list every system touched and read each one's doc and code-map row before changing anything.
- Two surfaces serve one command registry: the CLI (`gameright`, alias `gr`) and the MCP server (`gameright doc mcp`). To find the command for a piece of work, read `generated/jobs.md` first (one row per command; grep the work's words); `generated/catalog.md` is the flag-by-flag reference once the command is known. Both are renders and stand unversioned: materialize them in your tree with `gameright setup merge-render`, or read the published renders at https://viraxvespa.github.io/GameRight/generated/jobs.md and https://viraxvespa.github.io/GameRight/generated/catalog.md. Check them or `gameright <group> about` before writing a lookup or script from scratch.
- Do not fetch this file again in a session. Ask as many questions as the job needs, in rounds. Report when done, with rough edges. Local and Chat-only surfaces may add a helpful tool and tell Vira.
