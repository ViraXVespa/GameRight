## Settings: a text that renders from the tree's record

Some bundled texts are governed by a setting: a named
true/false value recorded in the tree's scenario block
in `SETUP_NOTES.md` ([the setup record](../setup.md)),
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
