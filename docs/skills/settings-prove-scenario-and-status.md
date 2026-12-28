## Settings: the prove binding, the scenario, and the status settings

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
