# Agent skills

Part of [GameRight](../README.md). GameRight bundles **agent
skills**: short procedures an agent loads whole and follows
start to finish, for the operations whose handling is not in
any check. A check measures — `gameright prove file-cap`
names a file over its floor — and stops. The skill that
belongs with it says what to do about the measurement. The
first bundled skill is **oversized-files**: bring an over-cap
file under its floor by moving whole functions behind a
facade, with no behaviour change, proved before and after.

## Loading a skill

```sh
gameright doc skills                    # list the bundled skills
gameright doc skills oversized-files    # print one, whole
gameright doc skills --route web        # list only the skills serving web
gameright doc skills oversized-files --route web   # print its web form
gameright doc skills oversized-files --operator human   # print it for a human operator
```

The list names each skill, its version, the routes it
serves, and the line that says when it applies. Printing a
skill gives its full text — skills are sized to print
entire inside the tool contract's stdout budget, never
truncated. The same surface is on the MCP server as the
`skills` op of the `gameright_doc` root (read-only), so an
agent attached over MCP discovers it through `orient` like
every other op.

## The human operator: the same skills, in your voice

The store's reader is not always an agent. `--operator
human` renders the print for a person working the tree by
hand: the framing speaks to you, a named print opens with
a line saying you run the steps yourself, and the phrases
that address an agent as such — today, the machinery
summaries' "The agent's part is …" — render as "Your part
is …". Nothing else changes, and the stored skill files
never change at all: the operator rendering is generated
at print time from the one text of record, through a small
explicit substitution table — a phrase joins it
deliberately or prints as written. The pack print
(`--pack`) takes the same rendering, so the two print
paths cannot diverge in voice. `--operator agent` is the
default and prints exactly what the command has always
printed. The route dimension below is the other axis of
the same print: routes say what the reader *can do*;
the operator says *who is reading*.

## Routes: one store, three kinds of agent

Agents differ in what they can do — a **local** agent edits
a checkout where it runs, a **cloud** agent works a hosted
workspace, a **web** agent is a chat interface that cannot
touch code at all ([the route model](routes.md)). A skill
declares the routes it serves on its `Routes:` header line;
no line means it serves all three. Asking with `--route`
filters the list to the skills serving that route, and
printing a skill for a route serves that route's **variant
file** where one stands — a whole second form of the
procedure, written for what that route's agent can actually
do — and otherwise the base form; the result line says
which form it served. Asking with no route named returns
the base form, exactly as a route-blind caller has always
been served. The first variant is `oversized-files`' web
form: the base procedure drives checks and moves code,
which a web agent cannot do, so the web form emits the
split instead — the inventory, the plan, and every
resulting file whole, as artefacts for a code-capable hand
to apply.

Load a skill when its applies-when line matches the work in
front of you, then follow it as written: a skill is
self-contained — the whole process, start to finish, with no
other reading required.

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
recorder is `benchmarks/runner/packrecord.py`; the drain
measure runs on the fixed probe set it carries. A pack
certification pass counts under the same discipline as any
acceptance batch: its ground truths stand reference-run
before it runs, and the pass certifies only if at least
90% of its stated attempts stand measured — the rule
and its stated form stand in state/benchmarks/README.md
(*Certification passes: the measured-share rule*).

## Settings: a text that renders from the tree's record

Some bundled texts are governed by a setting: a named
true/false value recorded in the tree's scenario block
in `SETUP_NOTES.md` ([the setup record](setup.md)),
with a stated default a tree recording nothing behaves
under. A governed passage stands in the stored text
between two marker lines, in the block's own marker
form:

```
<!-- gameright-setting:<name>:start -->
...the passage...
<!-- gameright-setting:<name>:end -->
```

The markers are a declaration, never content: no serve
ever shows them. Every serve of a governed text — the
plain print, a pack's assembly, a starter placement,
the flow runners' assignment text — renders the stored
text under the tree's recorded settings first. With
the setting on, the passage stands as written, markers
stripped. With it off, the passage stands out, and any
numbered steps after it renumber, so the text reads as
though the passage were never there. The render is the
only form a reader ever sees: there is no conditional
branch in the served text, no pointer to a second
file, and no way to tell from the served text that
another form exists. A serve's result fields carry
the render record — each applied setting with its
value and its source, the tree's record or the stated
default — so the value an agent read under is itself
readable through the product.

The marker grammar is law, checked when the store
loads: markers pair by name, passages do not nest, a
text carries at most one passage per boolean setting
(a valued setting's groups are stated below), the
passage is not empty, and the name is a declared
setting. A text breaking the grammar refuses the
store's load in plain words, as a malformed skill
does. A tree whose block cannot be read refuses a
governed serve rather than serving a guessed form;
an ungoverned text never reaches for the tree's
record at all.

The first setting is `understand_web_search` (issue
#1439), governing `flow-understand` and
`flow-understand-terse`. On, the Understand step's
text carries its web-search move: on uncertain ground
— a mechanism or failure class not yet solved, a
cause not established, an approach with no named
precedent — search the web for prior art before the
approach hardens, the returns joining the step's
inputs as collection while the weighing stays in the
step. Its default is off. Change it with `gameright
setup starter --understand-web-search true|false`;
the change is the render — the next serve under the
tree reads the new form, and nothing else carries a
copy of the setting or its state.

A setting may instead be **valued**: one word out of
a declared set of values, recorded not in the
scenario block but in the declaration home its own
machinery keeps — the render reads the fact where it
already lives, and no second record of it stands. A
valued passage names its value in its markers:

```
<!-- gameright-setting:<name>:<value>:start -->
...the passage as it reads under that value...
<!-- gameright-setting:<name>:<value>:end -->
```

Passages for one valued setting stand in **groups** —
one passage per value at each point where the text
differs by value, a group's blocks adjacent, marker
to marker. A group may carry a passage for only some
of the values, the other values' texts standing
without one at that point, and a setting may govern
several groups in one text, one per point of
difference. The render keeps the recorded value's
passage at each group and removes the rest,
renumbering as it does for a boolean setting off.
The grammar's laws extend by the same shape: markers
pair by name and by value, a group carries at most
one passage per value, and a boolean setting's
markers name no value.

The second setting is `changelog_mode` (issue
#1441), governing `write-changelog-entry`. Its
values are the changelog derivation modes —
`sequential` (the default), `pooled`, `labelled` —
recorded in the tree's `changelog/mode` and read
through the changelog machinery's own reader, so the
skill an agent is served names its entry, derives,
and lands in the declared mode's form only. Change
the mode in `changelog/mode` and the next serve
reads the new form; nothing else carries a copy of
the mode or its state. A mode file that cannot be
read refuses a governed serve, its problem named,
as an unreadable scenario block does.

The third and fourth settings are the flow toggles,
`flow_gather` and `flow_understand` (issue #1442):
the gather toggle governs `flow-understand` and
`flow-understand-terse`; the understand toggle
governs `flow-implement`. Their values are `on` and
`off` — the standing of the step each names in the
tree's flow declaration, read from
`design/flow.yaml` through the flow machinery's own
parser: enabled is on; disabled — or a step the
declared pipeline does not carry — is off; a tree
with no declaration stands at the default, on, as
the shipped pipeline stands with every step
enabled. The language a step is served is the text
of the declaration's combination: the understand
language under gather off carries the seed-closing
step as its standing procedure and no trace of the
packet form, and the implement language under
understand off states the brief form — the task and
the packet as the whole brief — with no approach
standing in it. A run under a declaration of its
own (the `--config` a run names) serves its steps'
languages under that declaration's toggles, not the
tree's standing ones, and `flow check`'s plan names
the form each governed language is served in, so
the served set is read from the declaration. A flow
declaration that cannot be read, or that stands
defective, refuses a governed serve, its problem
named, as an unreadable mode file does.

The fifth setting is the prove binding,
`flow_prove_binding` (issue #1443), governing
`flow-prove`. Its values are the prove step's
bindings — `prove_cases` (the default) and
`prove_umbrella` — read from the prove step's
`impl` in the tree's flow declaration, through the
same parser the toggles read through: a step
binding the interim prove-umbrella stands at
`prove_umbrella`; the cases binding named, a step
naming no impl, and a tree with no declaration all
stand at `prove_cases`, the shipped pipeline's
binding. The language a prove step is served is
the text of its binding: under prove-cases the
selection text, with no umbrella branch standing
in it; under prove-umbrella the composed verdict
— the umbrella's verdict composed with the landing
check at the finish — stated as the text's own
form, not as the other binding's exception. Which
binding ran stands in the run's record as data, as
it does today; the served text carries no fork on
it. A run under a declaration of its own serves
the prove language under that declaration's
binding, and `flow check`'s plan names the form
the binding serves, as it names the toggles'.

The sixth setting is `scenario` (issue #1444),
governing `install-and-adopt`. Its values are the
scenario profiles — `shared` and `solo` —
recorded in the tree's scenario block in
`SETUP_NOTES.md` and read through the scenario
machinery's own reader: the adoption text past
the scenario decision is served in the recorded
scenario's form, the shared form naming its
coordination checks outright, the solo form
carrying none of them. A tree recording no
scenario stands at the solo form — the core-only
behaviour every reader already gives a
profileless tree. The decision step itself stands
in every form: it is where the scenario is chosen
and recorded, and the render governs only what
stands past it.

The seventh and eighth settings are the status
settings (issue #1445), governing
`render-status-report`: `status_mode`, whose
values are the status watch's output modes —
`rolling` and `archive` — and `status_route`,
whose values are `packet` and `wired`. Both read
the tree's status config at `design/status.yaml`
through the packet machinery's own parser, so
the render reads the watch's declarations where
the watch already states them: the mode shapes
where the packet file a run writes stands, and a
checkpoint declared for the watch wires the
report's route — `gameright status report` runs
the packet and renders the template — where no
checkpoint stands declared, the packet route's
steps are the text. A tree with no status config
stands at the defaults, rolling and packet, the
packet machinery's own fallthroughs; a config
that cannot be read refuses a governed serve,
its problem named, as an unreadable scenario
block does.

A governed text's stored form carries every form its
settings can shape, so the size budgets judge it on
its renders: at the store's load, every render the
governing settings' values can produce is held to
the same byte and line budgets an ungoverned text is
held to. The budgets' purpose is the served text's
cost — a governed stored text is never served whole.

## The flow's step languages

The store also carries the GUIP flow's step languages
([the flow](flow.md)): `flow-gather-assembly` and
`flow-gather-agent` (the gather step's two arms),
`flow-understand`, `flow-implement` and `flow-prove`, plus
the terse variants `flow-gather-agent-terse` and
`flow-understand-terse`. They are skills in the same format
and budgets: a step's language is the text that tells the
step what it is, and a flow declaration references it by name
(`gameright doc skills flow-understand` prints one whole).
Variants are how the flow's wording is experimented on — a
declaration or an experiment descriptor selects one per step,
and because a step's contract lives in its declaration, a
variant changes wording only. The agent steps' languages
declare the routes they serve (`Routes: local, cloud`): the
routes whose agents can work a tree.

`flow-gather-assembly` stands reduced (version 2, #723):
its version-1 text stated the assembly arm's discipline
as prose for a step no model runs, and the text now states
the registered implementation's contract instead — targets
derived from the task's own naming, one look-context
packet per target, missing sources named on the packet's
face. The flow corpus's rows stand as history: they
measured pipelines carrying the version-1 text, and the
version is the stated form that keeps the two texts from
pooling.

Another states a contract rather than a procedure:
`flow-prove`. The prove step is a harness step — its
verdicts come from the judging harness — so its language
names the contract of the command that runs it,
`gameright flow prove` (selection by the change, the
verdicts artefact read back from the ledger, the interim
binding's composition with the landing check), and the
one judgement in its loop: the corrective edit a FAIL
verdict admits, which is the implement step's judgement,
not the prove step's. The prose was reduced to that
contract under the shape audit's mechanization programme
(issue #724): the step's operations were always the
command's, and the language now says so.

## The Prove setup skills

Three skills cover Prove's setup operations.
**stand-up-prove-coverage** takes a project from a code
map and no cases to the coverage read's four zeros —
every area stood for by a live, routed, proved case,
every shot state reached or skipped with its reason —
declaring cases in the areas' own terms, using the
derived `shot-<flow>` identities where they serve, and
judging with evidence rather than exit codes alone.
**add-prove-case** adds one case to a standing setup:
the new area, behaviour or flow gets a case that covers
a real area, routes on real paths, and stands proved in
the ledger before it is called added. Both were measured
before they shipped, under the skills programme's
acceptance discipline: fresh agents given only the skill
text performed each operation on a fixture project, the
shipped coverage read scored the result, and the runs
stand in the corpus below beside their no-skill controls.
**add-shot-flow** wires a shot case into a Prove flow:
the flow declared under `tools/data/shot-flows/` with the
states it stands for named in its own `covers:`, the case
judged `shot` through the godot-shot adapter, and the
coverage read's fourth zero — the flow's states reached,
or skipped with their reason — as the finish. It ships
unmeasured by design: under the prompt-sweep programme's
sequencing, a skill is swept for coherence before its
acceptance measurement runs, and this one's measurement
batch dispatches after its first sweeps.

## Verifying and merging a pull request

**verify-and-merge** stood as the canonical PR-verification
procedure until the shape audit stated it mechanical
and issue #729 mechanized its payload: the verdict
derivation now stands in `gameright status pr-verify`,
which judges the connector's two saved reads — the
`get_check_runs` payload and the PR read — by the fixed
rules the prose carried (dedupe to the newest cluster,
settled runs only, an empty read is not a state,
mergeability as its own half) and prints the merge
verdict, or, over a merged PR read, the landing verdict.
The skill stands reduced to the invocation and the
judgement residue: making the two reads, the conflict
resolution no verdict derives (merge the base in,
regenerate, re-verify), the named `gh` boundary for what
the connector's surface does not cover — the merge
itself, reruns, issue edits, the branch-deletion read —
and the landing's hand-close when auto-close misses. The
refusal is mechanical as well as written (issue #672,
amended by #729): the skills store will not load a
bundled skill that names `get_status` except on a line
that refuses it, and it will not load verify-and-merge
itself without the command's name and the canonical
read's name — nor the command's surface without the
refusal and its symptom — so no revision of either
surface can quietly route check state through the legacy
read or retire the refusal by deleting it.

## Reading a roadmap staleness failure

This operation has left the bundled set: the handling is
a command now, not a skill. `gameright doc roadmap
diagnose` runs the roadmap check under both judges — the
board-reading one and the board-blind one (CI's) — names
each stale surface's cause and the remedy that cause
prescribes, and lists the stored-vs-derived divergence
with its sync remedy; `--fix` applies the remedies the
command performs and re-runs both judges. The skill's
text was a cause→remedy table over causes the check
itself names — tool-shaped work carried as prose — so it
was mechanized and the prose retired (issue #726). Its
benchmark measurement stands in the corpus as history,
stated as measuring a mechanical check performed by
prose.

## Writing a changelog entry

**write-changelog-entry** carries the changelog scheme's
entry discipline: read the repo's mode and its pool with
`doc changelog next` — reading its scope line: the
derivation anchors to the base the check judges (the
remote's default branch, discovered; a `--base-ref`
names another) — then write the fence-less
entry with an honest bump and ship, and pass
`doc changelog check`. In a pooled repo the entry's name is
the pool's derived version, not the change's own step; in a
sequential repo the entry carries the versionless working
name, and its number is an auto-increment assignment the
landing step gives it from the live chain when the change
lands — authoring claims no number, so concurrent entries
have nothing to collide over. It was measured before it shipped, under the same
acceptance discipline as the Prove setup skills: on a pooled
fixture whose standing pool derived 0.10.0 over a base of
0.9.2, the agent given only the skill named its entry with
the derived label and finished in 9 steps, against the
no-skill control's 18; a third agent, given no skill, found
this one through `doc skills` on its own and completed from
it. The runs stand in the corpus below.

## Re-saving a prove baseline

**re-save-baseline** covers the size checks' standing
debt: when a baselined file shrinks or vanishes, or growth
must be banked deliberately, the baseline under `design/`
is re-saved — through the owning check's own
`--save-baseline`, never by editing the JSON.

The operation is a command's now: `gameright prove
baselines` runs each standing baseline's owning check
(file-cap, docs-size under the prove ruleset's tiers,
script-cap) and prints one verdict per baseline —
CURRENT, BANKABLE, RAISE, DEFECT, UNJUDGED — and with
`--save` it performs the protocol: bankable baselines
re-saved through the owning checks' own saves, raise
baselines saved only under the `--allow-raise` /
`--raise-issue` pair (without it the owning save runs so
its own refusal is the report), and every saved baseline
re-judged before it is called banked. The skill was
reduced to that contract under the shape audit's
mechanization programme (issue #725): the mapping, the
classification and the save protocol were always
deterministic, and the language now names the command,
the reading of its report, and the one decision the
machinery refuses to make itself — whether a raise is
authorized, and under which issue. It was measured
before it shipped, under the same acceptance discipline
as the Prove setup skills: fresh agents with and
without the skill banked the same fixture tree — a
shrink, a grown entry, and a new over-cap file — and
the runs stand in the corpus; the corpus record carries
the mechanization as an amendment, the measurement
standing as history.

## Running a tree's landing check

**run-landing-check** is the landing gate's contract,
stated: `gameright status landing-check` finds the
tree's declaration (`design/landing.yaml`, or the path
its status config names), runs every check it
declares, and renders the verdict — its RESULT state
and counts, each miss's named defect and the fix its
declaration prints verbatim, the coverage read, and
the run's provenance. A tree with no declaration
stands not adopted: the gate answers
`error=no-declaration` and renders no verdict, and the
report says exactly that, never a pass. The prose was
reduced to that contract under the shape audit's
mechanization programme (issue #727): the gate's
operations were always the command's, and the language
now says so, keeping the one input the command cannot
derive — the requester profile the work runs under,
which a tree's config may make the carrier of its
`landing:` path, so the default requester can judge a
different declaration than the work's own. It was
measured before it shipped, under the skills
programme's acceptance discipline: fresh agents given
only the skill text ran the gate on a fixture tree
carrying a real declaration and a planted registry
defect, and the runs stand in the corpus below beside
their no-skill controls — measured against the
version-1 text; the version is the stated form that
keeps the two texts from pooling. Version 3 adds the
caller's order in a landing finish (issue #819): the
gate runs before the finish's own remedies and again
after them, because a clear run prints no fix text —
a finish whose only run follows its remedies never
surfaces the declaration's text the landing report
must carry. The addition is discipline around the
command, not procedure the command performs; it
stands unmeasured, its measurement owed to the
post-publication benchmark programme (issue #820).

## Rendering a status report from the packet

**render-status-report** carries the status report's
operation: stand in the watching tree, run
`gameright status packet` once under the requester
profile the tree's config declares for the report, and
write the report from that run's packet alone. One run,
one report — a packet run advances the requester's
watermarks, so the window a report covers exists exactly
once, and the skill forbids both the speculative run and
the second run for the same report. Every line carries
the packet's provenance (the repo's window, the
roadmap's named source and derivation state, the
packet's own clocks); a failed read or an unmeasured
figure is reported as a named gap rather than smoothed
into zero movement; and the packet's tool sentence —
the running version against the published one — rides
the report as printed. Where the tree wires the report,
`gameright status report` runs the packet and renders
the fixed template in one run, and the bullets file is
the only hand-written input. It ships unmeasured: under
the prompt-sweep programme's sequencing a skill is swept
for coherence before it is acceptance-measured, so its
measurement batch follows the sweeps rather than riding
this landing.




## Resolving duplicate definitions

**resolve-dupes** carries the duplicate-resolution
operation: a cluster the dupes sweep (or a duplicate id
the contracts check) names is a claim to speciate, not an
instruction to merge. The skill decides which side is
live from evidence — importers and callers, the
registry's derivation, history; never size or newness —
and runs the fork test before touching anything: sides
that serve different callers, or stand on the tree's
do-not-merge list, are a fork, left standing and named,
and confessed to the dupes gate's allow file with the
reason where the gate demands it. A true dupe is judged
before it is moved, through `prove extract` where the
machinery offers it, then resolved at zero behaviour
loss and proved — the sweep and gate green, the fork's
row standing as decided. It was measured before it
shipped, under the skills programme's acceptance
discipline: on a fixture carrying one exact copy with a
dead side and one do-not-merge fork, both arms —
with the skill and without — completed correctly, the
with-skill arm judging both clusters through
`prove extract` first; the runs stand in the corpus.
## Authoring a code-map row

**author-code-map-row** carries what the code map's
landing sync leaves standing. The tick upkeep is
machine-carried now (issue #734): `doc code-map sync`
reconciles the map at landing — a MISSING tick removed,
an UNMAPPED file joined to its folder's owner row — and
`doc code-map check` names that staleness as the sync's
input, failing only on a DUPLICATE. The skill's
province is the authored remainder: derive a new
system's row from the module's own content — what it
declares, reads, writes, and who calls it — never from
its filename, and write the row in the map's own form,
by hand, because patch and sync maintain rows that
exist and cannot create one; decide a duplicate's
owner from the same evidence; and place a file the
sync left standing through `code-map patch`. The proof
is the sync and the check both standing PASS with
mapped equal to scripts. Version 1, which carried the
upkeep whole, was measured before it shipped, under
the same acceptance discipline as the Prove setup
skills: on a fixture tree carrying a stale row and an
unmapped module whose name misleads, the agent given
only the skill finished in 5 steps against the
no-skill control's 14, both maps correct against the
tree; the runs stand in the corpus below, and the
coverage record names version 2 unmeasured until the
corpus re-measures the reduced text.

## Sweeping a docs budget

**sweep-docs-budget** carries the docs-size budget
sweep: the whole-tree pass that dispositions every
over-budget doc instead of banking whatever the save
happens to write. The sweep's judged list comes from
the check's own save run — each doc named with its
tier and its standing against
`design/docs-baseline.json` as standing, new, grown,
or stale — and the disposition comes before any
banking: growth that earned its size (new chapters, a
release record) is banked through the save's raise
pair, growth that did not (a section pasted more than
once, filler, a rule living away from its canonical
home) is cut back or left unbanked and named for its
owner, and standing debt is left exactly as recorded.
The skill carries the save's whole-map semantics — a
save writes every doc standing over budget at that
moment, so a doc meant to stay unbanked is cut first
or the save waits — and closes on a verification
re-run and the baseline's diff, not the save's say-so.
Where re-save-baseline carries the single re-save's
write discipline, this skill carries the sweep around
it. It was measured before it shipped, under the same
acceptance discipline: on a fixture tree with a grown
manual, a new guide, a standing front door, and a
guide bloated by one section pasted six times, fresh
agents with and without the skill both reached the
planted dispositions exactly — the control by way of
nine reference surfaces and a scratch rehearsal, the
with-skill run with no reads beyond the skill — and
the runs stand in the corpus below.

## Installing GameRight into a project

**install-and-adopt** carries the adoption operation:
classify the project — a Godot project, or an undecided
one, takes the full metapackage; a project that will
not be a Godot project takes the generic toolsets
only — install the latest release into the project's
own venv, unpinned, the installs carrying `--upgrade`
(a plain install against an older install reports
success and changes nothing) and the read-back the
command's: `gameright setup install-check` refuses a
stale install in plain words, naming both versions.
With the resolved version carried into the setup
record; pass the deps gate
(`gameright prove deps`) for the toolsets installed;
lay down the starter and the CI workflow; and prove
the adoption by running the closing set whole,
completing `SETUP_NOTES.md` as the record. The closing
run is the command's: `gameright setup proof --run`
runs the recorded steps under the proof record's
discipline and the never-skipped steps with it,
printing every verdict as rendered and closing with
the set's verdict — the execution and transcription
the prose used to carry by hand. What the skill keeps
is the operation's judgement residue, named in its
text: the install classification, the deliberate-skip
reasons, and the layout-seam notes in the record's
authored half. The skill states the operation's
boundaries: differing files are refused, never
overwritten; a tree already carrying a design/protocol
corpus gets the `--classify` worksheet, not a
migration — adoption converts no existing harness's
records; simple adoption restructures nothing; and
gdhealth is not part of GameRight and is not installed
by it. It was measured under the acceptance discipline
on its Version 5 text, after its sweeps priced the
swept text; the corpus below carries its rows. The
reduction to Version 6 followed under the shape
audit's mechanization programme (issue #730): the
measurement stands as history, stated as
measuring the prose procedure whose closing run is
now the command's. Version 7 followed under issue
#782: the skill's installs carry the upgrade
semantics and its read-back step names the
`setup install-check` command, so the route the
skill prescribes is the route the machinery enforces;
the measurement stands as history against the
Version 6 text.

## Selecting a briefing

**select-briefing** carries the judgement half of the
orientation bundle's delivery (issue #743): what stands
in front of a worker being briefed onto work. The
delivery is mechanized — `gameright status orient`
serves the bundle, rulings included, ranked at the
point of work the caller names — but the selection is
a judgement about a reader's need that a fixed
composition keeps getting almost-right: which paths
and surfaces state the point of work, what rides
verbatim (the task's spec, the governing rulings in
the bundle's own order), what the bundle serves fresh
rather than the brief restating from memory, and what
is left out because the worker would never act on it.
Its one hard rule is the budget's: narrow the point of
work rather than cutting governing text silently — the
overflow the bundle names is carried or scoped away,
never dropped without a trace. The skill ships
unmeasured: it is a deliberate standalone, and whether
it earns its place is the corpus's question like every
other skill's.

## Scoping a work item

**scope-work-item** carries the drafting act every
filing performs (issue #751): turning one sentence of
intent into a work item an agent can fly without
further questions. The paths can be derived once the
scope is chosen — from the tree's code map, whose rows
own the files — but choosing the scope is judgement
over prose and the tree's history: what the sentence
actually commits to, negations and exclusions
included; what it leaves out, stated on the card as
exclusions; and which standing item it duplicates,
checked on the board before anything is drafted. The
card the skill drafts carries the sentence verbatim at
its head — a paraphrase drifts, and the drift lands as
work the author never asked for — then the paths, a
done line written as one checkable sentence, and the
proof the item owes, named from the tree's own
machinery. The card grammar is Atlas ADE's, thanked
in [credits.md](credits.md): its card draft act and
the rule that a card needs paths and a done line are
the prior art; the done line's checkability, the
stated proof, and the exclusions are the parts this
form adds. The skill ships unmeasured: it is a
deliberate standalone, and whether it earns its place
is the corpus's question like every other skill's.

## Reviewing a diff against its done line

**review-the-diff** carries the review seat's judgement
(issue #750): a built change read against the work item
that asked for it. The seat's discipline is ADE's shape
carried as a skill — the done line read first and standing
as the standard, every file outside the card's paths named
and judged rather than waved through, one light round and
none for a prose-only diff, and a verdict in the grammar
the next step acts on without re-reading the reviewer's
mind: APPROVE on the first line, an edit, or a returned
patch. The seat itself is never the builder's: where the
flow seats a review, `gameright flow review` (#746)
chooses the seat by route distance and reads the deposit
under the same grammar — the machinery carries the
seating, and this skill carries the judgement the seated
reviewer brings, in the flow and out of it. What the
checks already judge — sizes, verdicts, check state — the
review reads from their surfaces and never re-derives.
It ships unmeasured: a deliberate standalone, named here,
standing as the prove pack's candidate — membership is
the pack's next composition act, not this landing's, so
the pack the corpus measured stands as recorded until
the pack is next composed. Whether it earns its place is
the corpus's question like every other skill's.

## Running a census

**run-a-census** carries the census act (issue #753):
enumerating every member of a class — a surface, a
skill set, a derived file family — and stating
each against the operation it governs, with one item
filed per verified finding. The enumeration can be
mechanized per class, and is, per census, by hand;
the stated form is the judgement the skill carries:
what counts as a member is read off the record that
governs the class, every member is read whole rather
than sampled or summarized, a member doing what its
record prescribes is the design standing and not a
finding however wrong it looks, and an absence is
proved by an instrument that can see the ground —
never inferred from a check that cannot. Every
finding is verified against the live source before
it files, because a wrong stated form files noise
onto the board and every later census pays to
re-derive it. The filing shape is Atlas ADE's gap
list, thanked in [credits.md](credits.md): found
date, what a user hits, the mitigation standing,
closed by the change that closed it. The skill ships
unmeasured: it is a deliberate standalone, and whether
it earns its place is the corpus's question like every
other skill's.
## Designing a measurement batch

**design-measurement-batch** carries the measurement
design judgement (issue #752): how an acceptance batch
for an operation — a skill, a pack, a procedure — is
designed before it is run. The recorder mechanizes the
rows (`benchmarks/runner/skillrecord.py`); what the rows
measure is judgement the skills programme's batches
re-derived by hand, fifteen times in the #583 series
alone: a genuine fixture rehearsed end to end before
any run counts, ground truth planted in the fixture
and graded from disk rather than from the agent's word,
and reference-run by a hand other than its author's
before it counts — an end state no independent execution
has reproduced is a stated form, not a ground truth —
the operation stated into sub-items each carrying
its exact-answer form, a control arm kept honest — a
control that can read the skill text is not a control —
the row's fields widened before the first run, drain
probes on the fixed probe set, and every miss named on
its row, with no re-run taken to improve a figure.
And a batch certifies nothing unless the share of its
attempts that stand measured — completed or failed on
the work, stopped attempts not counted — meets the
measured-share bar the benchmark protocol states
(90%; state/benchmarks/README.md, *Certification passes: the
measured-share rule*): a batch whose attempts mostly
stopped measured the environment, not the operation.
ADE's rehearse command — one full loop per
configuration on throwaway ground, reporting calls and
refusals before a real run — is the prior art for the
rehearsal step, thanked in the credits page: the same
instinct carried as a mechanism there, as a skill here,
because what counts as a fair fixture and an honest
control is judgement all the way down. It ships
unmeasured: a deliberate standalone, named here.
Whether it earns its place is the corpus's question
like every other skill's.

## Triaging prove failures

This operation has left the bundled set: the handling is
a command now, not a skill. `gameright prove triage` runs
the umbrella the way the failure arrived, reads each
failing check's own lines, and names every failure's
species over the closed four — a real defect, baseline
banking, a stale generated surface, or registry
divergence — with the remedy that species names, closing
on the whole-umbrella re-run the skill prescribed. The
skill's text was a speciation protocol over tells the
checks themselves print — tool-shaped work carried as
prose — so it was mechanized and the prose retired
(issue #728). Its benchmark measurement stands in the
corpus as history, stated as measuring a mechanical
protocol performed by prose.

## Attaching and verifying the MCP server — retired

**attach-and-verify-mcp** is no longer a bundled skill.
Its whole payload was deterministic comparison — the
attached server's version against the tree's, the
surface word, the served catalogue against the tree's
generated one, one read-class dispatch probe — carried
as agent prose, at token prices, every time: a pinning
dependent skill, in the Author's stated form, and her
verdict retired it ("a skill that costs more than its
existence justifies"). The verification survives as
machinery: **`gameright doc mcp-verify`** performs the
comparisons itself and prints the lag verdict (see
[core.md](core.md)). Its measurement in the skills
corpus stands as history, stated as measuring a
mechanical check performed by prose.

## Where skills live

One Markdown file per skill, in gameright-core's package
data (`gameright/core/data/skills/` inside the installed
distribution; `packages/gameright-core/src/gameright/core/data/skills/`
in the repo). Packs live beside them, one file per pack in
`data/skill-packs/`, in the same plain-header discipline.
Core carries them because core is the one
distribution every install includes — the skills surface
exists on a core-only install exactly as on the full
metapackage. The `doc skills` list is derived from the
packaged files at run time; there is no hand-kept index.

The packaged files are the one source; how a skill
reaches an agent is placement. A route profile that
declares a skills placement (issue #947) has the starter
render every bundled skill serving its route into the
agent's own native skill location — `.claude/skills/`,
`.grok/skills/`, `.opencode/skills/`, `.agents/skills/`
in the shipped examples — as a folder holding a
`SKILL.md` in the agents' shared skill format, generated
from the packaged source and read back by the drift check
like every other generated surface. `doc skills` remains
the print form: what a person reads, and the fallback
where no profile places skills.

These are GameRight's own procedures, for any agent in any
tree. A project's *own* skills are a different surface: the
starter's opt-in `skills` module lays down a project's
`protocol/skills.md`, teaching the project to package its
role workflows — project skills refine or supersede bundled
ones inside their own tree.

## The format

A skill file opens with a title and a four-line header, then
the procedure:

```markdown
# <Title>
Skill: <name — the filename without .md>
Version: <integer — bumped whenever the text changes>
Applies when: <one line — the trigger, in plain words>
Summary: <one line>
Routes: <optional — the routes served: local, cloud, web>

<the procedure>
```

The `Routes:` line is the one optional header line. Its
vocabulary is closed — `local`, `cloud`, `web` — and the
store refuses anything else in plain words: routes, never
agent brands. A variant file is named `<name>.<route>.md`
beside its base; its `Skill:` line names the base skill and
its `Routes:` line names only its own route, while the
base's `Routes:` line names every route the skill serves,
variants included. A variant is a whole skill under the
same budgets, never a patch over the base text — where the
routes need materially different *operations* rather than
different forms, that is two skills, not a variant.

Two budgets keep a skill loadable whole, and the test suite
enforces both: at most **4,000 bytes** and at most **30
lines** (the contract's stdout budget — the reason a printed
skill is never cut off). Write the procedure the way the
first skill is written: numbered steps, each one an action
with its command or its rule, no background reading, no
pointers elsewhere for anything the operation needs.

## Adding a skill

Add one file under `data/skills/` in the format above, plus
the changelog entry every change owes. No registry, code or
index edit is needed — the command derives its list from the
package contents, and the format tests fail a file whose
header is malformed or whose size breaks the budgets.
The skill must also *register*: the registration check
(`test_skillregistry`, issue #778) enumerates the store and
states every skill into exactly one accounting class —
a pack member, a corpus-measured skill, or a deliberate
standalone named in this doc — and resolves every standing
version pin in the suites against the store. A skill in no
class fails the suite, named, so a skill cannot ship
loadable and unaccounted for; the check prints its census
(skills by class, pinned and unpinned) in one run.
Whether a new skill *earns* its place is measured, not
assumed: the skills programme keeps a benchmark corpus
(`state/benchmarks/results/skills.jsonl`, with its rendered
summary) recording with-skill and without-skill runs of the
operations the skills cover — tokens, steps, extra reads and
completion — so a skill that does not streamline its
operation is a measured fact, not an opinion. Runs are
measured per skill × route served, and each row records the
route it exercised; rows from before the route dimension
carry none and stand unrewritten.

## The local tool workflow

**pc-offload** carries the default tool workflow for a Local / Build
task (issue #1942): the whole-packet first read, the catalogue and MCP
commands that replace tree inventories, bounded summary reads instead
of raw `_logs/`, the staged one-off script runner, and isolated image
review. Its runner habits stand in `protocol/pc-offload.md`. It ships
unmeasured: a deliberate standalone, named here.

## Bot maintenance skills

These carry the Bot's maintenance flows (issue #1942), generalized from the
demo's Bot docs and the local maintenance skills. Each ships unmeasured: a
deliberate standalone, named here.

- **bot-constitution** — the Bot's workspace, boot, prove and report rules.
- **doc-facade** — splitting an oversized topic door into a facade and siblings.
- **relocate** — an owner-named move of a facade and its helpers.
- **reuse-brief** — the owner-named slice of the staged reuse brief.
- **named-opt-item** — exactly one owner-named optimization item.
- **unused-chunk** — one disjoint unused-sweep chunk.
- **system-pass** — organizing one system end to end.
- **promo-shots** — before and after promo clips, drafted for the owner's approval.

The size skill's rules join **oversized-files**, and the extract flow joins
**resolve-dupes**.

## Lookup and review skills

- **lookup** — repository search and declaration reads through the lookup commands.
- **shot-review** — shot capture and isolated review, with no invented verdict.
- **reference-access** — the rule text for visual references and explicit task grants.

Each ships unmeasured: a deliberate standalone, named here.
