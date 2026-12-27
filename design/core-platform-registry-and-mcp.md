# The registry and the MCP surface

Status: current plan  
Read when: the federated command registry, the generated catalog and job index, or the MCP server's design

## The registry

Every command in GameRight is defined exactly once, in the package that owns it, as a definition: its name, its arguments, its help, its handler. The registry is the federation of those definitions. Core discovers providers through the `gameright.commands` entry-point group and calls each installed distribution's `register(registry)`; core imports no toolset, and a toolset registers the same way a third-party toolset would. From the one registry, four surfaces are generated:

- the **CLI** (`gameright`, alias `gr`) — the parser is built from the definitions;
- the **MCP tool list** — served by the MCP server, below;
- the **catalog** (`generated/catalog.md`) — the flag-by-flag reference;
- the **job index** (`generated/jobs.md`) — one row per command, the first sentence of its help, the routing surface a worker reads first.

The generated surfaces are generated at the merge, in landing order, and render at the Pages publish (the decoupling design carries that form; the freeze-pull-generate record is its ancestor); no branch carries a render for a command it does not change. A command that stands in the registry but not in a generated surface is a defect of the render, never a second place to write the command down.

## The contract kit

Every command, on either surface, answers in one grammar: a bounded body, a closing `RESULT` line, and the exit-code convention. The bound is the design's token discipline made mechanical — a body over budget is stored whole in the output store (`_logs/output-store`) and the caller receives the bounded form plus the store's route, so nothing is lost and nothing floods the caller's context. Commands declare their read/write posture; the posture is part of the definition, not a flag added later.

## The MCP server

`gameright doc mcp` serves the registry to agents over MCP (JSON-RPC 2.0 over stdio, standard library only). Its design rules:

- **The tool list is the registry, reshaped, not rewritten.** `tools/list` answers in the roots×actions shape: one root tool per command group, called with `op` set to a command name and that command's arguments beside it, plus the `gameright_server` root — its `orient` op serves the discovery map and any op's full input schema, composed from the live registry, and `server_info` names the server, its version, its surface shape, and its distance from origin/main.
- **Read-only by default.** A call whose command writes refuses plainly in the result; `--write` allows the full set. The posture mirrors the CLI's own declared postures — the server invents no second permission system.
- **One dispatch.** `tools/call` validates arguments against the resolved command's generated schema, then dispatches into the same handlers the CLI dispatches to, through the CLI's own parser, and returns the command's contract output. A behaviour that differs between the CLI and the MCP surface is a defect in one of them, never a feature of either.
- **Freshness is checked, not assumed.** The server verifies its declared providers and its distance from the tree it serves (the `mcp` system's freshness and attachment checks); a stale server says so rather than answering from an old registry.
