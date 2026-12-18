# Agent routes — Local, Cloud, Web

Part of [GameRight](../README.md). GameRight's agent-facing
files — the protocols, the boot rules, the bundled skills —
are written for a *kind* of agent, and kinds differ in what
the agent can actually do. A **route** names the kind as a
capability vector: four capabilities, each with a small
closed set of values. Routes replace agent-brand text with
generic agentic capabilities, so a new agent is classified,
not accommodated by hand.

## The four capabilities

- **Reach** — where the agent runs relative to your
  machine: `local` (your own environment and credentials),
  `hosted` (a provider workspace), or `none` (a chat surface
  with no environment at all).
- **Code access** — what it may do to the checkout:
  `write` (edits it directly), `propose` (produces branches
  and pull requests it cannot land itself), `emit`
  (produces artefacts — file bodies, scripts — that a human
  or another agent applies), or `none`.
- **Execution** — whether it runs the project's tools and
  checks itself: `full`, `host-mediated` (a human or host
  runs what it emits and pastes the results back), or
  `none`.
- **Persistence** — what survives between its sessions:
  `workspace` (a durable checkout or disk) or `session`
  (the conversation only).

## The three presets

Three vectors are the presets — the routes GameRight ships
protocol language for:

| Route | Reach | Code | Execution | Persistence |
| --- | --- | --- | --- | --- |
| **Local** | local | write | full | workspace |
| **Cloud** | hosted | propose | full | workspace |
| **Web** | none | emit | host-mediated | session |

Local is an agent in your own environment — Grok Build,
Claude Code. Cloud is a hosted teammate with repo access —
Muse, Grok Bot; note it is `propose`, not `write`: it
branches and opens pull requests but never merges and never
touches the main branch, and the protocols differ exactly
there. Web is a chat interface that cannot directly access
or edit code, so its protocols are emit-and-paste-back:
guidance, plus the artefact a host or another agent runs.

## Classifying an agent

Answer the four questions, in plain words: *Where does it
run? Can it edit a checkout where it runs — or only propose
changes — or only emit artefacts for someone else to apply?
Does it run the project's tools itself, or does a host run
them and paste results back? What is still there when it
wakes up again?*

An agent whose answers match a preset takes that preset.
An agent whose answers match no preset is a **custom
vector**: the four values are declared as data (below), its
protocol reuses the nearest preset's language — the preset
differing on the fewest capabilities — with the differing
capabilities substituted, and for bundled skills it
consumes the nearest preset's skills. The read does the
classification for you:

```sh
gameright doc routes --reach local --code propose \
    --execution full --persistence workspace
```

## Declaring a project's routes

A project declares the routes its agents use in
`design/routes.yaml`, under the boot section — the same
file whose doors carry the tree's jobs, each job naming a
part of its door's system and the doc that carries it, with
`door.job` the address the tools resolve. A preset
is an empty entry under its name; a custom route declares
its four values; a name must be a slug (lowercase words
joined by dashes):

```yaml
boot:
  routes:
    local:
    cloud:
    review-tablet:
      reach: none
      code: emit
      execution: none
      persistence: session
```

A preset takes no capability lines of its own — its vector
is fixed. To vary a preset's capabilities, declare a custom
route under another name. The read renders what a tree
declares, and refuses a declaration outside the model in
plain words (an unknown capability, a value outside its
set, a route that is neither a preset nor a full vector):

```sh
gameright doc routes            # render the declaration
gameright doc routes --root .   # …in a named tree
```

The same read is the `routes` op of the MCP `gameright_doc`
root (read-only).

## Agent profiles: the second layer

A route carries the protocol. A specific agent is a
**profile** over a route: it names the route it rides (or
its own vector), plus the agent-specific facts the
generated files must incorporate — its incorporation files
(an MCP config, a hooks file, a skills directory, an
addendum doc, each at its declared path), its boot
specifics (the command or first message that starts it),
and its permission facts (what it may do without asking,
what it must ask for). A profile adds facts and fragments;
it never restates the route's protocol.

Profiles are declared beside the routes. Beside its route,
a profile declares its **facts** — the agent-specific data
the generation renders from:

```yaml
boot:
  profiles:
    grok-build:
      route: local
      boot: The user's first message names the command
      files:
        .grok/config.toml: Grok's project config
      allow:
        - the same-system work the task names
      ask:
        - a design decision
```

The facts are: `boot` (the command or first message that
starts it, one line), `files` (its incorporation files — a
mapping of tree-relative path to what the file is),
`allow` / `ask` (its permission facts: what it may do
without asking, what it must ask for first), `addendum`
(a fragment merged into the router file's starter
section), `skills` (its skill placement: the
tree-relative directory its agent reads skills from
natively, the placement form, and optionally the route
whose forms the placements take when that differs from
the profile's own — issue #947), and `operator` (who
works the profile: `agent`, the default, or `human` — a
person working the tree by hand; the fact stands on
profiles only, never on a route entry, because a route
is a capability class, not a worker). A profile adds
facts and fragments; it never restates its route's
protocol.

## The human operator

A profile with `operator: human` declares that the
operator of this profile's share of the tree is a person,
not an agent session. The work is the same work: the same
routes, the same steps, the same standing files. What
changes is the voice of the generated surfaces, because a
person does not need to be told what an agent is or how
one boots:

- instead of the setup doc, the starter generates
  `protocol/operator-<name>.md`: the route's steps in
  operator voice — second person, commands as things you
  run, the profile's facts as *your* start, *your* standing
  files, what you may do without asking, and what is not
  yours to decide alone. The machinery that exists only for
  agents (incorporation frames, profile switching, the
  claims on work) is named there as not applying to you —
  stated, never silently carried over;
- the router row in the agents file names you — "You, the
  human operator" — and points at the operator doc;
- the incorporation frames a human profile declares use
  operator wording where they speak of the profile's own
  body. Their claims of origin stand byte-identical: the
  drift check reads them to recognise a frame;
- the declaration itself records the fact
  (`operator: human` under the profile), so the drift
  check judges the operator doc like every other generated
  surface, and an operator file standing without a human
  profile behind it is a leftover.

Agent profiles render exactly as they always have — the
human voice is a second rendering of the same declaration,
not a fork of it. The bundled skills follow the same
split: `gameright doc skills --operator human` prints a
skill for the person working by hand ([skills](skills.md)).
One shipped example profile, `human-operator`, rides the
local route in operator voice.

**Grok is the worked example.** The Grok-specific material
the demo repo carries — the x.ai setup steps, the `.grok/`
config and hooks, the `bot/<flow>` branch naming, the
Refactorer persona — is profile data for two profiles
(Grok Build over Local, Grok Bot over Cloud), never
template text: the route protocols are written once, in
generic capability language, and the generation renders
each profile's files from its route plus its facts. The
starter ships the Grok profiles (and OpenCode, whose demo
addendum is the addendum shape's evidence, and Claude,
whose frame is its project instruction file) as example
profile data: a tree receives one only when it is named
with `--agent` or declared in the tree itself — never as
a default in every tree.

## Generation: the starter renders the declaration

`gameright setup starter` takes the routes as plan inputs
beside the scenario (issue #556's input, when it lands —
scenario selects the module and CI defaults, routes select
the agent-facing files, and neither implies the other):

```sh
gameright setup starter --route local --agent grok-build
```

`--route` names a preset, or a custom route the tree
already declares; `--agent` names a profile the tree
declares, or a shipped example. A profile's route is
declared and rendered with it. From the declaration the
starter renders:

- the **AGENTS.md router table**, with the *Recognize*
  column restored — one row per route and profile, each
  carrying the capability test the demo's path table keys
  on, plus a profile's addendum where one is declared;
- one **path file per route**, `protocol/route-<route>.md`
  — the preset's protocol in generic capability language;
  a custom route's file reuses its nearest preset's
  language with the differing capabilities substituted,
  stated on the file's face;
- per profile, its **incorporation files** — a frame at
  each declared path, carrying the profile's facts and a
  marked owner section for the agent-specific body — and
  its **human-side setup doc**,
  `protocol/agent-<name>-setup.md`: what to set up, what
  the agent may do, and the first message that starts it —
  or, for a human profile, its **operator doc**,
  `protocol/operator-<name>.md`, in place of the setup doc
  (see *The human operator* above);
- per profile that declares a placement, its **placed
  skills**: every bundled skill serving the route the
  placement takes, rendered from the packaged source into
  the agent's native skill form at the declared directory
  — one folder per skill, its `SKILL.md` carrying the
  name-and-description frontmatter the agents' skill
  loaders key on and a provenance comment naming the
  skill, its version, the form taken and the profile.
  Two profiles never share one skills directory: a
  placement names its profile, so one path carries one
  profile's placement, and the starter refuses the join
  in plain words;
- the **Refactorer constitution** when — and only when —
  the tree declares the Cloud route: the constitution is
  the Cloud preset's maintenance charter, absorbed from
  the starter's old unconditional fixture. A tree that
  does not declare Cloud receives no Refactorer doc, row
  or gate.

Generated files are written under the starter's standing
disciplines: compared before writing, never silently
overwritten. A route or profile an earlier lay-down
rendered that the declaration no longer names is reported
as *left standing* by name — starter-owned, never silently
orphaned, never removed by the starter — and the protocol
index keeps naming it, marked as left standing, so the
tree's own load graph stays truthful about what stands in
it.

## The drift check: `setup starter --check`

The lay-down's accounting is also a standing audit:

```sh
gameright setup starter --check
```

It writes nothing. It re-derives what the starter would
render for the tree's declared routes and profiles and
compares it against what stands on disk, naming each
generated route surface in plain words: **current** (it is
what the declaration renders), **drifted** (it stands but
differs — the declaration moved, the generating version
moved, or a hand edited the generated part), **missing**
(the declaration renders it and it is not there), or
**leftover** (it stands, starter-owned, but the declaration
renders no such file). Two surfaces are judged by their
generated part only: an incorporation frame by its facts
head — the owner section below the marker is the project's
own, filled in by hand — and the AGENTS.md starter section
by its route-derived lines, the router rows the declaration
renders. Placed skills are judged whole: a placement whose
bytes differ from the rendering — a newer bundled skill
behind it, or a hand edit — reads **drifted**, and a
removed profile's placements read **leftover**, found by
the claim of origin in their provenance comments and named
with the profile that placed them. A tree that declares
no routes or profiles gets the plain statement of that
fact, never a vacuous pass.

The check runs in CI from the day the tree declares routes:
`gameright setup ci` detects the declaration and gives the
tree a `routes` job that runs `gameright setup starter
--check`, beside its other generated-surface checks.
