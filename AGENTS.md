# GameRight — the agents' door

The agent implements the requested work. Vira owns design and scope.
Inside a settled design an agent decides freely; anything unsettled is asked first and waits for the answer. This applies to every surface, including desks.

**First message rule:** if the first message names a command or says the gather already refined the packet, start there before any other read or memory lookup. For a refined packet, read the task file (when named) and run `gameright slice expand --all` first.

**Proof rules:** a missing or invalid required asset fails loudly; a fallback needs Vira's OK. Before changing behavior, state the intended outcome in one line and prove against it (ask if unclear). Prove against intent and a reference Vira confirmed, not a prior run of the same code. Report "gates pass", never "proved"; visuals and audio stay unverified until Vira confirms. Fix the bug; do not drop the improvement.

## The chain

A session on this repo reads, whole and in this order, before any job routing:

1. This file.
2. `CONVENTIONS.md` — the default path file: how a session works in this tree and the settled decisions it works under.
3. `docs/README.md` — the index that routes the manuals.

That is the whole boot read. The manuals in `docs/` are not boot files. A job reaches its door's manual by routing (`design/routes.yaml`) and reads the section the job names, never the manual whole on the way in. The code map (`design/code-map.md`) routes code one system row at a time. **Multi-system job:** list every system and read each one's doc and code-map row before changing anything.

## Working shape

- Two surfaces serve one command registry: the CLI (`gameright`, alias `gr`) and the GameRight MCP server (`gameright doc mcp`, stdio, read-only unless `--write`), one root tool per phase group, each command an `op`. Before work, `gameright_server` op `server_info` reads freshness.
- Before writing a script or lookup from scratch, check the tool catalogue: `generated/catalog.md`, or `gameright <group> about` for one group.
- `design/routes.yaml` is the tree's navigation — boot, doors, jobs, gates, indexes.
- Work lands by pull request, and the prove umbrella is the tree's verdict: `gameright prove`.
- Do not fetch this file again in a session. Ask as many questions as the job needs, in rounds. Report when done, with rough edges. Build and Web may add a helpful tool and tell Vira.
