# gameright-core — the foundation

Part of [GameRight](../README.md). `gameright-core` is the
foundation every toolset stands on — and the one package every
install includes, because it ships the `gameright` CLI itself
(short alias `gr`). It is generic tooling: nothing in it is
Godot-specific.

What core carries:

- The **define-once, federated registry**: every command is
  defined exactly once, and the CLI parser, the MCP tool list,
  and the [catalog](../generated/catalog.md) are all generated
  from those definitions. Core discovers its command providers
  through the `gameright.commands` entry-point group — each
  installed toolset registers itself the same way a third-party
  toolset would, and core never imports a toolset. The surface
  you get is exactly the toolsets you installed.
- The **tool contract kit**: bounded stdout, the
  machine-readable `RESULT` line every command ends with, and
  the exit-code convention.
- The **external-deps machinery** behind `gameright prove deps`
  (below): external programs are declared once, in the repo's
  `deps.toml`, and checked in plain words.
- The **changelog mechanics** behind `gameright doc changelog`
  (below) — the commands everything else requires live in core,
  by the standing ruling.

Installing only gameright-core gives a working CLI carrying
core's own two commands (documented below) plus the `about`
command of every group whose toolset is installed. The
package's module map lives in its
[package README](../packages/gameright-core/README.md).

## `gameright doc changelog <check|next|assemble>`

The repo's changelog mechanics — the same scheme as the game repos,
on this repo's own semver. Every change carries one entry file in
`changelog/unreleased/` declaring its bump (major / minor / patch)
and whether it ships; the version is derived from the latest tag plus
the pending bumps, never stamped between releases.

```
gameright doc changelog next
gameright doc changelog check --diff change.diff --base-ref origin/main
gameright doc changelog assemble
```

`check` validates a change set's entry (CI runs it on PRs and as an
audit on pushes to main), `next` prints the derived next version and
whether it ships, and `assemble` builds a release: entries into
`CHANGELOG.md`, the version into the package version files, entry
files deleted. When a release PR merges, CI places the tag. The full
format and rules live in
[changelog/README.md](../changelog/README.md).

## `gameright prove deps`: is this machine set up for the tools?

The setup gate (see [setup.md](setup.md)), in the prove group beside
the static checks. It reads `deps.toml`, resolves every declared external dep
against this machine — env var, then PATH, then a pinned home install
for programs; the running interpreter for Python; an import for
Python modules — and prints one plain-words line per dep: found, with
version and where, or MISSING with what needs it and how to get it.
Missing *optional* deps are reported but pass; a missing *required*
dep is a FAIL (exit 1). No silent skips: if a dep-backed tool would
degrade on this machine, this command says which dep and why first.

```
gameright prove deps
```


## The `about` commands

Every group carries a per-group `about` command
(`gameright look about`, `gameright prove about`, …), which describes
its group and lists the group's commands from the registry. The full,
generated list lives in the [catalog](../generated/catalog.md).
