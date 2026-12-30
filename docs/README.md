# GameRight documentation

The manuals and one-off guides for [GameRight](../README.md) (outside the harness machinery). One manual per door states how its commands are used; system design lives in [design/README.md](../design/README.md) (specimen: [design/signal.md](../design/signal.md)), never only in a manual. For which command does a job, start at the generated [job index](../generated/jobs.md) — one row per command. For the flag-by-flag reference once the command is known, use the generated [command catalog](../generated/catalog.md) (built from the same definitions as CLI and MCP).

Before writing a script or lookup from scratch, check the
catalogue, or `gameright <group> about` for one group: it is
the standing tool index. The same registry is served as the
GameRight MCP server, `gameright doc mcp` (stdio, read-only
unless `--write`); `.grok/config.toml` attaches it for Grok
Build. Registering it on a host is [mcp.md](mcp.md); what the
server does is in [core.md](core.md).

## Start here

- [signal-grok-cli-setup.md](signal-grok-cli-setup.md), [signal-grok-self-setup.md](signal-grok-self-setup.md), [signal-grok-build-setup.md](signal-grok-build-setup.md) — Signal setup guides.

- [what-is-gameright.md](what-is-gameright.md) — what
  GameRight is, and why it exists: the concept in one page.
- [how-it-works.md](how-it-works.md) — the systems at a
  glance and how they correspond, one page per system
  under [how/](how/).
- [install.md](install.md) — take the metapackage, or only the
  toolsets you need.
- [mcp-checkout.md](mcp-checkout.md) — the MCP server from
  this checkout, for people changing GameRight itself.
- [setup.md](setup.md) — the external deps the tools require,
  and the `gameright prove deps` gate that proves a machine is
  set up.
- [non-godot.md](non-godot.md) — the portable path: the
  generic toolsets on any engine, with the known seams named.
- [game-setup.md](game-setup.md) — setting up a game project
  to use GameRight: what the game repo adopts, the Godot-side
  pieces, and where DepthDriver's remit begins.
- [adopting.md](adopting.md) — adding GameRight to a game
  project that already exists: the copy-paste prompt for your
  agent, the incremental steps, the state file by file, and
  the opt-in full setup.
- [closing-checks.md](../protocol/closing-checks.md) — the closing
  checks both setup routes end with: the set itself, each
  check's expectation stated in place, and the proof record
  that keeps a returning session from re-running what is
  already proved.
- [roadmaps.md](roadmaps.md) — the roadmap system as a worker's
  guide: the mode choice, the editing loop, stretch work and
  deadlines, recreating a roadmap from its renders, and the
  MCP path.
- [status.md](status.md) — status packets: polling watched
  repos (issues, PRs, roadmap progress) into one report-ready
  packet, windowed per requester, rolling or archived.
- [filing.md](../protocol/filing.md) — the board's filing form: families
  as sub-issue membership, waits as native blocked-by links,
  grouping in the milestone field, the prose substitutes the
  reconciler flags, and the required Acceptance head.
- [practice.md](practice.md) — the board's working acts as
  worked walks: triage, the filing, claiming, the landing
  record, the release, waits, and freebies.
- [flow.md](flow.md) — the GUIP job cycle declared as data:
  the `design/flow.yaml` pipeline (steps, kinds, owners,
  toggles, step language) and the `flow check` coherence read
  that judges it before anything runs.
- [watch.md](watch.md) — the PR watcher: register a PR and
  receive one event when its CI settles green or red,
  instead of polling.
- [sweep.md](sweep.md) — the public-surface sweep: enumerate
  a banned text class across a repo's issues, PRs, comments
  and history, excise the blocks that stand alone, and queue
  the rest for judgement.
- [job-cycle.md](job-cycle.md) — the job cycle: Gather,
  Understand, Implement, Prove — the flow a piece of work
  follows in a GameRight tree, from one gather to an honest
  finish.
- [credits.md](credits.md) — credits and thanks: the one
  place the tree thanks the published work it uses as
  benchmark subjects and studies as prior art.
- [skills.md](skills.md) — the agent skills bundled with
  GameRight: procedures an agent loads whole (`gameright doc
  skills`), starting with oversized-files.
- [routes.md](routes.md) — agent routes: the capability
  model that classifies an agent as Local, Cloud or Web (or
  a custom vector), the declarations a project makes in
  `design/routes.yaml`, and agent profiles over a route.

## The toolsets

Generic tooling (any project):

- [core.md](core.md) — `gameright-core`: the CLI, the
  federated registry, the contract kit, generation, the MCP
  server — and core's own commands, `gameright doc changelog`,
  `gameright prove deps` and `gameright doc mcp`.
- [mcp.md](mcp.md) — register the MCP server on any host, and
  tell that it answered.
- [grok-cli.md](../protocol/grok-cli.md) — Grok CLI's project file,
  doctor check, and lane brief.
- [look.md](look.md) — `gameright-look`: context packets and
  the find batch.
- [prove.md](prove.md) — `gameright-prove`: the static checks
  and the diff-driven umbrella.
- [doc.md](doc.md) — `gameright-doc`: patch, task, tunable,
  code-map, prune — and the design-documentation system the
  group serves: the `design/` / `protocol/` / `state/` folder split,
  the index and document shapes, and the layout the other
  pages adopt from.
- [media.md](media.md) — `gameright-media`: clip edits and
  placeholder SFX.
- [img.md](img.md) — `gameright-img`: the image commands over
  the imglib library.
- [design/signal.md](../design/signal.md) — Signal design door (refolded specimen in `design/`).
- [signal-grok-self-setup.md](../docs/signal-grok-self-setup.md) —
  setting yourself up as an outside ingress: the walk for
  an agent on its own machine (written for Grok Bot) — the
  reported-path-only declaration, the publish form, the
  cheap reads, and the stall timer's terms.
- [signal-grok-cli-setup.md](../docs/signal-grok-cli-setup.md) —
  Grok CLI on the chain: a local desk with no
  Orchestrator, sessions under `~/.grok/sessions`, and
  the four placements (this PC or a remote server, your
  host or someone else's).
- [signal-grok-build-setup.md](../docs/signal-grok-build-setup.md) —
  Grok Build's own walk: the same outside-ingress
  system in the cloud-oidc form — an instance's key,
  a token the platform mints and nothing stored, the
  publish form, the cheap reads, and the quiet terms.
- [slice.md](../protocol/slice.md) — the worker protocol in
  `gameright-core`: a slice's session-plan card seeded from
  the carried map, its tool-maintained context index, and
  the packet built from the index.

Godot-specific tooling:

- [godot.md](godot.md) — `gameright-godot`: the Godot halves
  of look and prove, the runtime gates, the lint writers, and
  the godot-qa kit.
- [godot-shot.md](godot-shot.md) — `gameright-godot-shot`:
  screenshots and image evidence through the shot protocol.
- [godot-ship.md](godot-ship.md) — the ship group (web export
  and post-export stamping), carried by the `gameright-godot`
  distribution.

## Contributing and project records

- [adding-a-command.md](core/adding-a-command.md) — define once,
  generate every surface: how a command is added to a toolset.
- [publishing.md](publishing.md) — how the ten distributions
  reach PyPI (trusted publishing, manual dispatch).
- [conventions.md](conventions.md) — a pointer to the repo's
  working conventions.
- The changelog mechanics are specified in
  [changelog/README.md](../changelog/README.md); the release
  record itself is [CHANGELOG.md](../CHANGELOG.md).
- The benchmark suite's protocol — the arms, the subjects,
  and the run-environment topology (one install per run,
  owned by the run; job cells never install; check-env
  verifies the placement before the prompt) — is
  [state/benchmarks/README.md](../state/benchmarks/README.md).
- The subpackage index — what each package in `packages/` is —
  lives at [packages/README.md](../packages/README.md).
- The feature showcase site in [site/](../site/) is generated
  from the command catalog; how it is built and deployed is
  [tools/showcase/README.md](../tools/showcase/README.md).
