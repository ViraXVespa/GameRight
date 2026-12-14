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
file that already declares the tree's navigation. A preset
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

Profiles are declared beside the routes:

```yaml
boot:
  profiles:
    grok-build:
      route: local
```

**Grok is the worked example.** The Grok-specific material
the demo repo carries — the x.ai setup steps, the `.grok/`
config and hooks, the `bot/<flow>` branch naming, the
Refactorer persona — is profile data for two profiles
(Grok Build over Local, Grok Bot over Cloud), never
template text: the route protocols are written once, in
generic capability language, and the generation renders
each profile's files from its route plus its facts. That
generation — the per-route path files and per-profile
incorporation and setup files rendered from these
declarations — is the programme's next slice; this page and
the read carry the model it generates from.
