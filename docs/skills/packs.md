## Packs: skills in conjunction, and their configurations

Real work loads skills together, in the bundles the job
shapes actually use. A **pack** is one such bundle, declared
in its own file under `data/skill-packs/` — membership is a
design act, recorded on the pack's file, never a loader's
invention. Four packs are bundled: **landing** (the five
skills a landing runs in sequence), **prove** (the
prove-repair loop's five), **full-flow** (the flow's
step languages with the landing pack at its finish), and
**plugin** (one member of each member type, shipped as one
unit — the typed members section below). A pack
may also carry a **configuration**: per member, the
modifications that apply when the pack loads it — so the
conjunction a job actually runs is a declared product fact,
not an accident of which texts an agent happened to read.

```sh
gameright doc skills --pack landing                    # the pack's members, each with its load form
gameright doc skills verify-and-merge --pack landing   # that member's assembled text, whole
```

The list states every member's load: its base version,
the form served, and the configuration applied — or
"unmodified". Printing a member gives its **assembled
text**: the resolved form's text with the configuration
applied. An unmodified member's assembled text is its
form's text byte-for-byte; a modified member's differs in
exactly two ways — one inserted header line naming the pack
and the modifications, and the named steps' changes — so a
diff of assembled against base reads as the configuration's
own record, and the assembled text is a surface that can be
read whole (the prompt-coherence sweep reads configurations
exactly this way). The command's result carries the same
load record as fields, so a measurement row states the
configuration it ran under from the product, not from a
fixture's say-so.

The configuration grammar stands in the pack file after its
header, as member blocks of plain directive lines:

```markdown
Member: verify-and-merge
Route: local
Disable: 5
Replace: 3
<the replacement text for step 3>
```

Three modification forms stand in v1. **Route** selects the
member's form for a route — its variant file where one
stands, else the base form. **Disable** takes a step out of
service: the step stands in the assembled text as its number
plus a line stating it is disabled by the pack's
configuration, and its own text does not carry. **Replace**
substitutes a step's text with the configuration's, verbatim.
Steps are the numbered paragraphs of the procedure; the
preamble before step 1 is never addressable.

What the mechanism refuses is as much its shape as what it
applies, and every refusal is plain words with nothing
applied — a configuration applies whole or not at all.
**Threshold and parameter binding are refused as a form**:
a skill declares no named parameters, so a threshold has
nothing to bind to; a directive the grammar does not know
refuses, naming the supported forms. A step both disabled
and replaced, a step the member does not have, an empty
replacement, a member that is not bundled, a second route
line — each refuses. The assembled text must still fit the
skill budgets (4,000 bytes, 30 lines) or the load refuses:
the load-whole contract is not the configuration's to
break. A member governed by a valued setting (above)
configures only under the tree's recorded values — its
passages are whole steps, so the configuration's step
numbers address the rendered text, and an assembly asked
to configure it without values refuses, naming the form
that serves — and an assembly whose step edits leave a
governed member's setting passages unpaired refuses
rather than serve a corrupted text. And an assembled text passes the store's
refused-route guard before it is served, so a replacement
text may name `get_status` only on a line that refuses it,
exactly as a bundled skill may. `--pack` and `--route` do
not stand together: the pack's configuration is the route
authority for its members, and two authorities over one
load would apply a configuration in part.

### Typed members: hooks, agents and MCP servers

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

### Measuring a pack

A pack is measured the way it is loaded: in conjunction.
The pack programme's fixtures (benchmarks/fixtures/packs/)
are composite jobs — one tree, planted states crossing
operation boundaries — that decompose into the singles'
fixtures on the same ground truth, so a pack's figures
stand against the sum of its singles' figures per dimension
(tokens, steps, graded quality, stops), never as one
blended score. Every pack row states its
configuration from the load record above — the pack, its
version, and per member the modifications applied or
"unmodified" — so a configured run and an unmodified run
are never silently the same cell, and a configuration's
effect is measured apart from the conjunction's. The
recorder is `state/benchmarks/runner/packrecord.py`; the drain
measure runs on the fixed probe set it carries. A pack
certification pass counts under the same discipline as any
acceptance batch: its ground truths stand reference-run
before it runs, and the pass certifies only if at least
90% of its stated attempts stand measured — the rule
and its stated form stand in state/benchmarks/README.md
(*Certification passes: the measured-share rule*).
