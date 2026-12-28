## Typed members: hooks, agents and MCP servers

A pack's members are not only skills. A member carries a
**type** — skill, hook, agent or mcp — and a type stands in
the grammar only with its stated form written: a declared
artefact, a declared placement per profile, and
registration accounting like a skill member's. A type with
no stated form written here does not enter: a pack that
declares a member of an unstated type refuses, naming
the stated types. Membership stays a design act
recorded on the pack's file: the header's `Members:` line
names the skill members, and three further lines name the
typed members — `Hooks:`, `Agents:`, `Mcp:` — each
comma-separated, in load order. A name stands on exactly
one membership line: a member has one type, and a name
named under two types refuses.

The three typed stores stand beside the skills store in
the package data, each artefact in the skills' plain-header
discipline — a title, then `Key: value` lines, then the
body. A header line the type's stated form does not name
refuses: what is not stated does not enter, at the
level of a single line as at the level of a type.

**A hook member** (`data/hooks/<name>.md`) declares an
event-bound action: header `Hook:`, `Version:`, `Event:`,
`Summary:` — the event is one of the stated events
(`session-start`, `before-push`) — and the body is the
command the hook runs, verbatim. A hook has no steps and
no matcher in this grammar: an event and a command are
what a hook is, here. Its placement: a profile that
declares a `hooks` placement in its facts (a directory)
receives one JSON record per bundled hook under that
directory, `<name>.json`, carrying the hook's name,
version, event and command — the declared record from
which the tree's own hook surfaces are composed. Its
accounting: a bundled hook stands accounted as a pack
member where a pack names it, else as a doc-named
standalone where this doc names it, else unregistered —
and the registration check fails, naming it.

**An agent member** (`data/agents/<name>.md`) declares a
subordinate agent's brief: header `Agent:`, `Version:`,
`Summary:` — the summary is the delegation text, what the
agent is for — and the body is the agent's instructions,
whole. An agent's body is prose, not a procedure: it has
no steps, and no step form reaches it. Its placement is
the folder form the skills placement established: a
profile that declares an `agents` placement receives
`<name>.md` under that directory — frontmatter naming the
agent and carrying its summary as the description, a
provenance comment naming the bundled artefact, then the
title and the body — the shape Claude Code's and
OpenCode's agent folders document as their own. Its
accounting stands as a hook's does.

**An mcp member** (`data/mcp-servers/<name>.md`) declares
one MCP server: header `Mcp:`, `Version:`, `Transport:`
(`stdio` or `http`), `Summary:`, and the transport's own
lines — `Command:` and `Args:` (comma-separated) for
stdio, `Url:` for http. The header is the whole
declaration; an mcp artefact carries no body, and a line
standing after the header refuses. Its placement: a
profile that declares an `mcp` placement receives one
JSON record per bundled server under that directory,
`<name>.json`, carrying exactly the server entry an MCP
configuration states — the command and its args, or
the url. Its accounting stands as a hook's does.

The bundled artefacts stand as the forms' worked examples:
the **check-before-push** hook (the file-cap prove, run
before a push), the **landing-reviewer** agent (a landing
reviewed by an agent that did not land it), and the
**gameright** mcp server (the registry itself, served over
stdio by `gameright doc mcp`). The **plugin** pack carries
one member of each type — the install-and-adopt skill, the
check-before-push hook, the landing-reviewer agent and the
gameright server — shipped as one unit: the shape the
plugin bundles established, taken in this grammar's terms.

The configuration forms split by anatomy. Membership,
placement and whole-member **Disable** are type-general:
a block for any member may carry the single directive
`Disable: all`, which takes the whole member out of
service under this pack — the member stands in the pack's
list stated as disabled by the pack's configuration,
and printing it under the pack refuses, naming the
configuration. `Disable: all` stands alone in its block: a
member out of service whole is not also re-formed in part.
The step-shaped forms — **Route**, **Disable** by step,
**Replace** — are a skill's anatomy and stay skills-only:
a block that addresses one of them to a hook, agent or mcp
member refuses in plain words, naming the member's type
and the forms that do reach it. A hook has no step 3, and
the grammar will not pretend one.
