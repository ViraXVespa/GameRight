# GameRight — the agents' door

The agent implements the requested work. Vira owns design and scope.
Inside a settled design an agent decides freely; anything unsettled is asked first and waits for the answer. This applies to every surface, including desks.

**First message rule:** if the first message names a command or says the gather already refined the packet, start there before any other read or memory lookup. For a refined packet, read the task file (when named) and run `gameright slice expand --all` first.

**Proof rules** (`protocol/worker.md`): a missing or invalid required asset fails loudly; a fallback needs Vira's OK. Before changing behavior, state the intended outcome in one line and prove against it (ask if unclear). Prove against intent and a reference Vira confirmed, not a prior run of the same code. Report "gates pass", never "proved"; visuals and audio stay unverified until Vira confirms. Fix the bug; do not drop the improvement.

## Surfaces

| Surface | Recognize | Short path |
|---------|-----------|------------|
| **Local / Build** | You can write a slice worktree locally | `protocol/surface-local.md` -> `protocol/worker.md` + `protocol/slice-cycle.md` |
| **Cloud / Bot** | Cloud maintenance / Refactorer on a branch + PR | `protocol/surface-cloud.md` -> `protocol/worker.md` + `protocol/slice-cycle.md` |
| **Web / chat** | You cannot write the repo directly | `protocol/surface-web.md` -> `protocol/web-phases.md` + `protocol/worker.md` |
| **Default / desks** | Repo session or desk work without a narrower surface | `CONVENTIONS.md` -> `protocol/worker.md` + `protocol/slice-cycle.md` |

If unsure which surface applies: ask, then default to **Web / chat** (no repo writes).

## Shared rules

- Navigation is `design/routes.yaml` (doors, jobs, gates, indexes). `design/` is the Design Database (`design/README.md` is its topic index, never a boot file); open only the door/sibling a job names. The code map routes code one system row at a time: its authored rows stand committed at `design/code-map-rows.md`, and the map itself is a render — materialize it in your tree with `gameright doc code-map sync`, or read the published render at https://viraxvespa.github.io/GameRight/design/code-map.md for a read that must not write.
- **Multi-system job:** list every system touched and read each one's doc and code-map row before changing anything.
- Two surfaces serve one command registry: the CLI (`gameright`, alias `gr`) and the MCP server (`gameright doc mcp`). To find the command for a piece of work, read `generated/jobs.md` first (one row per command; grep the work's words); `generated/catalog.md` is the flag-by-flag reference once the command is known. Both are renders and stand unversioned: materialize them in your tree with `gameright setup merge-render`, or read the published renders at https://viraxvespa.github.io/GameRight/generated/jobs.md and https://viraxvespa.github.io/GameRight/generated/catalog.md. Check them or `gameright <group> about` before writing a lookup or script from scratch.
- Do not fetch this file again in a session. Ask as many questions as the job needs, in rounds. Report when done, with rough edges. Local/Build and Web may add a helpful tool and tell Vira.
