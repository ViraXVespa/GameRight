# gameright-core — the foundation

Part of [GameRight](../README.md). `gameright-core` is the
foundation every toolset stands on — and the one package every
install includes, because it ships the `gameright` CLI itself
(short alias `gr`). It is generic tooling: nothing in it is
Godot-specific.

What core carries:

- The **define-once, federated registry**: every command is
  defined exactly once, and the CLI parser, the MCP tool list,
  the [catalog](../generated/catalog.md), and the
  [job index](../generated/jobs.md) — one row per command, the
  first sentence of its help — are all generated from those
  definitions. Core discovers its command providers
  through the `gameright.commands` entry-point group — each
  installed toolset registers itself the same way a third-party
  toolset would, and core never imports a toolset. The surface
  you get is exactly the toolsets you installed.
- The **tool contract kit**: bounded stdout, the
  machine-readable `RESULT` line every command ends with, and
  the exit-code convention. Behind the bounded surface stands
  the **output store**: a body that exceeds the budget is kept
  whole under `_logs/output-store`, the caller is served the
  head, the stated verdict lines and the tail, and
  `gameright look output` (see [look.md](look.md)) pages the
  whole by its handle.
- The **external-deps machinery** behind `gameright prove deps`
  (below): external programs are declared per toolset, in each
  toolset's own deps fragment set, and checked in plain words.
- The **changelog mechanics** behind `gameright doc changelog`
  (below) — the commands everything else requires live in core,
  by the standing ruling.

Installing only gameright-core gives a working CLI carrying
core's own commands (documented below) plus the `about`
command of every group whose toolset is installed. A group
no installed toolset serves is still on the bare menu,
marked not installed with the distribution that provides
it — the registry's declared provider table, pinned by the
federation tests — and invoking it degrades to a plain-words INFO naming that
distribution, so a partial install never meets an empty
argparse choice list. The
package's module map lives in its
[package README](../packages/gameright-core/README.md).

## Topic pages

| Page | What it answers |
| --- | --- |
| [changelog.md](core/changelog.md) | gameright doc changelog <check|next|assemble> |
| [tests.md](core/tests.md) | gameright prove tests <land|next>: the split test files' numbers, assigned at the merge |
| [deps.md](core/deps.md) | gameright prove deps: is this machine set up for the tools? |
| [mcp.md](core/mcp.md) | gameright doc mcp: the MCP server |
| [mcp-verify.md](core/mcp-verify.md) | gameright doc mcp-verify: the attachment, verified mechanically |
| [mcp-fresh.md](core/mcp-fresh.md) | gameright doc mcp-fresh: the version and its distance |
| [mcp-providers.md](core/mcp-providers.md) | gameright doc mcp-providers: declared MCP providers |
| [skills.md](core/skills.md) | gameright doc skills: the bundled agent skills |
| [ci.md](core/ci.md) | gameright setup ci: the tree's checks, wired into GitHub Actions |
| [merge-driver.md](core/merge-driver.md) | gameright setup merge-driver: generated files, merged by regeneration |
| [hooks.md](core/hooks.md) | gameright setup hooks: generated files, regenerated at commit time |
| [verify.md](core/verify.md) | gameright setup verify: generated files, verified against their sources |
| [generate.md](core/generate.md) | gameright setup generate: generated files, pulled and remade before a PR opens |
| [consolidate.md](core/consolidate.md) | gameright setup consolidate: generated-file consolidation as one script call |
| [install-check.md](core/install-check.md) | gameright setup install-check: the install, read back |
| [starter.md](core/starter.md) | gameright setup starter: the design/protocol/state system, laid down |
| [proof.md](core/proof.md) | gameright setup proof: not re-running what is already proved |
| [packet.md](core/packet.md) | gameright status packet: the report-ready progress packet |
| [about-commands.md](core/about-commands.md) | The about commands |
| [adding-a-command.md](core/adding-a-command.md) | Adding a command: define once, generate every surface |
