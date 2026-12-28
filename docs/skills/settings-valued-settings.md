## Settings: valued settings — the changelog mode and the flow toggles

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
