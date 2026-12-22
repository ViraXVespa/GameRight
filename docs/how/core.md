# How GameRight Works — Core Registry & Generated Surfaces


The core registry is where every GameRight command is defined, once. The registry is federated — each toolset contributes its own definitions — and the surfaces a user or an agent actually touches are generated from those definitions rather than written separately: the CLI parser, the MCP tool list, and the catalog all come out of the same source.

## Features

- **Define once, federated** — a command's definition lives in one place, contributed by the toolset that owns it.
- **Generated surfaces** — the CLI parser, the MCP tool list, and the catalog are generated from the registry, so they cannot drift apart.
- **Installed means present** — the surface you get is exactly the toolsets you installed; nothing advertises a command that is not there.

## How it interacts with the other systems

Every other system in GameRight registers its commands here — the slice tools, prove, status, setup, watch, skills, sweep, the CI forms, and all five toolset packages. That single registration point is what makes the CLI and the MCP surface the same surface: an agent calling through MCP and a human typing at the CLI are using one set of definitions, generated two ways.

**Deeper:** [docs/core.md](../../docs/core.md) · [docs/mcp.md](../../docs/mcp.md)
