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

| Job | Open |
| --- | --- |
| The typed members — hooks, agents and MCP servers: their stated forms, placements, and accounting, and which configuration forms reach them | [packs-typed-members.md](packs-typed-members.md) |
| Measuring a pack: composite fixtures, figures against the singles per dimension, and the certification pass | [packs-measuring.md](packs-measuring.md) |
