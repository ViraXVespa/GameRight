# gameright-core — the foundation

Status: current
Read when: the core package, the registry, or core's own commands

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
  toolset would, and core never requires a toolset. The surface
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

| Job | Open |
| --- | --- |
| The about commands, and adding a command — define once, generate every surface | [about-commands.md](core/about-commands.md), [adding-a-command.md](core/adding-a-command.md) |
| The changelog mechanics | [changelog.md](core/changelog.md) |
| The split test files' numbers, assigned at the merge | [tests.md](core/tests.md) |
| The external-deps check: is this machine set up for the tools? | [deps.md](core/deps.md) |
| The MCP server, its attachment verified mechanically, its version and its distance, and the declared providers | [mcp.md](core/mcp.md), [mcp-verify.md](core/mcp-verify.md), [mcp-fresh.md](core/mcp-fresh.md), [mcp-providers.md](core/mcp-providers.md) |
| The bundled agent skills | [skills.md](core/skills.md) |
| The tree's checks wired into GitHub Actions, the trigger discipline and the drift read, and the classify form and the declared forms | [ci.md](core/ci.md), [ci-triggers-and-drift.md](core/ci-triggers-and-drift.md), [ci-classify-and-declared-forms.md](core/ci-classify-and-declared-forms.md) |
| Generated files: merged by regeneration, regenerated at commit time, verified against their sources, pulled and remade before a PR opens, and consolidation as one script call | [merge-driver.md](core/merge-driver.md), [hooks.md](core/hooks.md), [verify.md](core/verify.md), [generate.md](core/generate.md), [consolidate.md](core/consolidate.md) |
| The install read back, and the starter: the design/protocol/state system, laid down | [install-check.md](core/install-check.md), [starter.md](core/starter.md) |
| Not re-running what is already proved, and the status packet | [proof.md](core/proof.md), [packet.md](core/packet.md) |
