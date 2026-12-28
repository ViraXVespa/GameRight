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

| Job | Open |
| --- | --- |
| The valued form, and its settings: the changelog mode and the flow toggles | [settings-valued-settings.md](settings-valued-settings.md) |
| The prove binding, the scenario, and the status settings, and how the budgets judge a governed text | [settings-prove-scenario-and-status.md](settings-prove-scenario-and-status.md) |
