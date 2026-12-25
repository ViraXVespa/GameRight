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
