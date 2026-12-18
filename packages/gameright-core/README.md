# gameright-core

The core of [GameRight](../../README.md): the machinery every
GameRight toolset stands on, extracted from the original `wdbtools`
package (GameRight reorganization, step 2; the federated registry and
the CLI rename landed in step 3). Stdlib-only. This distribution
ships the `gameright` command (and its `gr` alias).

- `gameright.core.registry` — the define-once, *federated* command
  registry: every command is defined exactly once, and the CLI
  parser, the MCP tool list, and the catalog are all generated from
  the definitions. Core registers its own definitions
  (`gameright.core.definitions`: `doc changelog`, `prove deps`,
  `doc mcp`, `setup ci`, `setup starter`, `status packet`) and
  discovers every other provider through the `gameright.commands`
  entry-point group — a toolset distribution declares a
  `register(registry)` callable there, exactly as a third-party
  toolset would; core never imports a toolset. Installing only this
  package yields a CLI carrying core's own commands; each installed
  toolset adds its groups.
- `gameright.core.contract` — the tool contract kit: bounded stdout,
  the machine-readable `RESULT` line, and the exit-code convention
  every GameRight command talks to its caller with.
- `gameright.core.outputstore` — the output store behind the
  contract's short-output surface: a body that exceeds the budget
  is stored whole under `_logs/output-store`, the caller is served
  the head, the denominated verdict lines and the tail, and
  `gameright look output` pages or searches the whole by its
  handle. A cache — deletable, never the source of a fact — with
  retention by count and total size.
- `gameright.core.generate` — renders the MCP tool list and the
  catalog from the registry (`python -m gameright.core.generate`,
  `--check` fails if a committed surface is stale).
- `gameright.core.cli` — the argparse CLI built from the registry.
  It names no command itself; groups, commands, and arguments all
  come from the registry.
- `gameright.core.mcp` — the MCP server behind `doc mcp`:
  JSON-RPC 2.0 over stdio, stdlib only. `tools/list` answers with
  `generate.mcp_tools` (the same dicts the generator commits);
  `tools/call` dispatches through the CLI's parser into the same
  handlers and returns the contract output. Read-only by default;
  the module's `ACCESS` table classifies every command as read or
  write (argument predicates where an action or flag decides),
  and unclassified commands count as writing.
- `gameright.core.deps` — the external-dependency manifest reader
  behind `prove deps`: external programs and Python modules are
  declared per toolset (each toolset's bundled `deps.toml`;
  the repo root's is core's) and checked in plain words, scoped
  to the toolsets actually installed.
- `gameright.core.mcpdecl` (+ `mcpdeclfind`, `mcpderive`,
  `mcpdeclwrite`) — declared MCP providers (issue #998): a toolset
  bundles `data/mcp-providers.toml` naming an MCP server as one of
  its command providers; the enumeration act denominates the
  server's tools into the file's machine-kept tail, and
  `load_registry` folds them into the registry as commands.
- `gameright.core.mcpclient` — the wire half of that machinery:
  one MCP session with a declared server, over stdio or streamable
  HTTP, refusing in plain words when the server cannot be read.
- `gameright.core.mcpproxy` — the one handler every denominated
  MCP tool routes through: the call is judged against the server's
  live tool list (drift refuses, named) and returns under the
  output contract.
- `gameright.core.mcpproviders` — the command behind
  `doc mcp-providers`: list the declarations, enumerate them,
  or check them against their servers' live tool lists.
- `gameright.core.changelog` — the changelog mechanics (entry check,
  next-version derivation, release assembly) that this repo — and
  the game repos that adopt the same scheme — run.
- `gameright.core.skills` — the bundled agent skills behind
  `doc skills`: the reader for the Markdown procedures shipped
  in this package's data (`data/skills/`), their strict header
  shape and loadable-whole budgets, and the list/print handler.
  The list derives from the packaged files; there is no
  hand-kept index.
- `gameright.core.cisetup` — the generator behind `setup ci`:
  detects the check surfaces a tree carries (changelog scheme,
  roadmap, code map, routes, capped code, a deps manifest) and
  writes the GitHub Actions workflow that runs them, one job per
  wired surface, with the drift read (`--check`) and the
  no-clobber refusal the house write discipline requires.
- `gameright.core.ciworkflow` — the checks workflow's text, the
  rendering half of `setup ci`: the surface order, the job
  builders, and the block-scalar discipline for run steps.
- `gameright.core.starter` — the lay-down behind `setup starter`:
  writes the design/protocol starter (the minimal core plus any
  opt-in modules) into a target tree, generating its surfaces
  through their owning commands (`doc roadmap`, `doc task`,
  `setup ci`) rather than static text, and finishes by running
  the laid-down tree's own checks.
- `gameright.core.found` — the shared lookup helpers every toolset
  imports from core rather than from a sibling toolset: the `Found`
  result type, the root/relative-path/walk helpers, the `git`
  runner, and the routes.yaml subset parser (moved out of
  `wdbtools.look` in step 4.0).
- `gameright.core.statuspacket` — the status packet tool behind
  `status packet`: polls the watched repos through `gh` (issues
  and PRs since each requester's own watermark, open PRs, and a
  roadmap summary) and
  writes one report-ready JSON packet per run — rolling or
  archived — with the watermark state kept apart from the output.
  Where the roadmap text comes from is the watch's *read source*
  (issue #216), chosen per watch (the config's `read:`, a
  requester profile's, or `--read` for one run): `checkout`
  (the default) reads the local checkout named in `checkouts:`;
  `github` reads the file from the repo's default branch on
  GitHub, through the same `gh` seam as the issue/PR reads —
  and either way the section carries its provenance (the git
  HEAD and branch it was read at, or the ref and blob sha the
  API returned). In `github` mode the summary's item states are
  *derived* from that run's live issue read — every cited
  issue closed derives done, some closed derives in-progress,
  none derives planned, and a `manual:` item keeps its
  declared state — while a `checkout` read cannot derive, and
  its summary line says so in plain words: the state shown is
  the source's stored status, source-state, UNMEASURED
  against the board.
- `gameright.core.session` — the run-log surface (`_logs/` index
  rows, stamps, the legacy fallback) shared by `gameright look
  summary` (the read side) and `gameright doc prune` (the write
  side); it lives in core because both groups stand on it
  (step 4.0).

The built-in toolsets' definitions live in their toolset's
definitions module and reach the registry through the entry point,
like any provider's: every group the reorganization moved into its
own subpackage declares the same entry point from there — the doc
group's, in `gameright.doc.definitions` (the `gameright-doc`
distribution), was the first to land, and the ship group's, in
`gameright.godot.definitions` (the `gameright-godot`
distribution), was the last (issue #98: the root distribution is
a pure metapackage now and carries no definitions of its own).
The shared `about` handler every group registers lives in
`gameright.core.definitions`.

Install from a checkout of the GameRight repo:

```
pip install ./packages/gameright-core
```

Tests live in `tests/` and run with the repo's suite:

```
python3 -m unittest discover -s packages/gameright-core/tests
```
