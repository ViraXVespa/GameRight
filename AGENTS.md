# GameRight — the agents' door

GameRight is a portable agent coding harness for game
development: one CLI (`gameright`, short alias `gr`), ten
distributions, and a design-doc system — routes, code map,
roadmap, tunables — kept in the project it serves. The
README is the front door for people; this file is the
front door for agents, and the boot chain's first link.

## The chain

A session on this repo reads, whole and in this order,
before any job routing:

1. This file.
2. `CONVENTIONS.md` — the default path file: how a
   session works in this tree and the settled decisions
   it works under.
3. `docs/README.md` — the index that routes the manuals.

That is the whole boot read, and it is budgeted as one
(design/routes.yaml, `boot_budgets`): the door under
4,096 bytes, a sibling under 8,192, the set under
32,768. The manuals in docs/ are not boot files. A job
reaches its door's manual by routing — design/routes.yaml
names every door and its jobs — and reads the section
the job names, never the manual whole on the way in.
The code map (design/code-map.md) routes the code the
same way, one system row at a time.

## Surfaces

One surface stands in this tree: the default session,
whose path file is CONVENTIONS.md. A second surface
earns a path file of its own when its work differs from
the default's, and the boot declaration names it then;
until then there is one chain, and it is the one above.

## Working shape

- Two surfaces serve one command registry: the CLI
  (`gameright`, alias `gr`) and the GameRight MCP server
  (`gameright doc mcp`, stdio, read-only unless `--write`),
  one root tool per phase group, each command an `op`.
  `.grok/config.toml` attaches it for Grok Build once the
  folder is trusted; `search_tool` finds its tools. Before
  work, `gameright_server` op `server_info` reads freshness.
- Before writing a script or lookup from scratch, check the
  tool catalogue: `generated/catalog.md`, or
  `gameright <group> about` for one group.
- design/routes.yaml is the tree's navigation — boot,
  doors, jobs, gates, indexes. Routing questions start
  there, not in a manual's table of contents.
- Work lands by pull request, and the prove umbrella is
  the tree's verdict: `gameright prove`. Its routing
  check judges this chain, budgets included.
- Do not fetch this file again in a session. It does
  not change under you, and a re-read is boot cost paid
  twice.
