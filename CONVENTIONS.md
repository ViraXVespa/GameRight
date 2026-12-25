# Conventions — GameRight

Status: seed. These are the settled decisions this repository works under.
Shared worker rules live in `protocol/worker.md` and the slice cycle in
`protocol/slice-cycle.md` (single source of truth; not repeated here).

## Command surface

- One CLI, `gameright` (alias `gr`), organized in phase groups (look / prove / shot / ship /
  doc). Audiences differ in permissions, not in commands.
- One addition to the audit's five groups: a small `media` group holds
  the non-generative media utilities that decision 13 keeps in this
  repo — `gameright media clip` (ffmpeg edits) and `gameright media sfx`
  (placeholder SFX). They fit no phase group (clip is not evidence
  production, sfx is not docs or shipping), and a group of their own
  keeps the phase groups meaning what they say.
- A second addition, on the same logic: a small `img` group is the
  thin command surface over the imglib library, folded into the
  same `packages/gameright-img` distribution
  (`gameright img key|remap|matte|compare|info`). PR #8 extracted the
  library with no commands over it; the surface was built when the
  remaining tools work was completed (2026-12-07). The commands are a
  front door only — the library does the work, the surface module
  stays stdlib-only at import time, and a missing package or dep is a plain-words FAIL,
  never a silent skip.
- A third addition, on the same reasoning: a `lint` group holds the
  GDScript hygiene *writers* — `gameright lint split`, `move`, `requal`,
  and `blanks`, the demo `lint.py` commands that restructure code.
  They fit no phase group either: prove is a read-only verification
  surface and doc writes documents, not code, so a group of their
  own keeps those contracts sharp. (Prove's purpose line no longer
  claims "lint"; its static checks are checks, not lint.) The demo's
  read-only lint reports (dupes, unused, hostify) are not in this
  group — the audit slates them for the later godot-qa kit.
- Every command is defined once. The CLI parser, the MCP tool list, and
  the catalog docs are all generated from that single definition.
- Both surfaces stand for a working session: the CLI, and the
  GameRight MCP server (`gameright doc mcp`, stdio), which serves
  every command as a tool op — read-only unless `--write`. The
  tool catalogue — `generated/catalog.md`, and
  `gameright <group> about` per group — is the standing tool
  index: check it for a command that does the job before
  writing one from scratch.
- The registry is federated: gameright-core registers its own commands
  (`doc changelog`, `prove deps`) and discovers every toolset through
  the `gameright.commands` entry-point group — a toolset distribution
  declares a `register(registry)` callable there, and core never
  imports a toolset. Duplicate command ids across providers are a
  hard error, so toolsets cannot shadow each other.
- Commands end with a single machine-readable result line and keep stdout
  short by default; detail goes to log files that a summary command reads
  back in brief. Token efficiency is a design requirement, not a nicety:
  a fresh agent session should be able to boot, find, and prove without
  assembling context from hundreds of KB of routing docs.

## Versioning

- SemVer, this repo's own changelog: a change declares its
  compatibility in its entry's `bump:` header (breaking → major,
  additive → minor, fix → patch), and below 1.0 the deriver
  applies SemVer §4's reading — the 0.x line carries no
  stable-API contract, so its leftmost non-zero position carries
  the significance. No week numbers, no pins from
  the game repos' release cadence.
- Game repos install the latest tools release and record the
  version they run — a repo may pin as its own choice, never
  as a requirement; a tools release never reaches into a game
  repo.
- Changelog mechanics are the settled scheme from the game repos,
  adapted in `changelog/README.md`: one entry file per change in
  `changelog/unreleased/` (bump + ship + kind declarations, the
  last the entry's Keep a Changelog category, no exemptions),
  the version derived from the changelog's newest release plus pending
  bumps (a version-line restart — the GameRight rename restarted this
  repo at 0.1.0 — is declared with a `reset:` entry header, never
  derived), CI checking entries on PRs and auditing pushes to main,
  and the release tag placed by CI on the release PR's merge commit.
  The tooling is `gameright doc changelog`.

## Boundaries

- Game-specific stays here; universal gets extracted. When a tool proves
  useful to any Godot game, it is a candidate for its own standalone
  package repo, and this repo then consumes it like any other user.
- DepthDriver: depended on as an external tool, never vendored here. The
  generative half of the demo's old media pipeline is DepthDriver's
  remit, not this repo's; clip and sfx tooling stays here.
- The bug-report relay ships with the game builds and lives with the
  game repos.
- Context assembly (the demo's slice.py packet idea) is a first-class
  command here, not a multi-step ritual.
