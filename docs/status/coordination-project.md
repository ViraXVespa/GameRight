## The coordination project: the watching tree as a declared project

The checks above all run from a watching tree — the
house's coordination tree, where the status config, the
gates registry and the report's inputs live. Under the
incorporation programme (issue #526) that tree is itself
a declared GameRight project, in place, under a
local-only git home (it carries house-internal record;
no public remote exists for it): its `design/routes.yaml`
names six doors — status, gates, decisions, dispatch,
receipts, programmes — each declaring the surfaces
behind it and the check that guards it, and its
`design/code-map.md` is the surface registry: one row
per surface the coordinating chat produces or trusts,
each with its source, its renderer or check, and its
verdict — gated, or hand-kept and labelled hand-kept.

The declaration is proved the way any project's is, by
the doc family's own checks over the tree as it stands:

```
gameright prove load-graph --root ~/workspace/coordination
gameright doc code-map check --root ~/workspace/coordination
```

Load-graph passes: every design doc the tree carries is
routed, and every routed doc exists. The code-map check
verifies every ticked data file stands where its row
claims (a missing one is named, and fails) and reports
its other half honestly: the tree holds no code files,
so the unmapped half examined nothing and the verdict
is INFO, not a dressed-up PASS. Surfaces whose sources
live outside the tree — the boards, the memory system,
the desks' workspaces — carry rows that name the path
in prose; a tick is a claim about a file in the tree
itself, and the map does not make false ones.

Two non-adoptions are recorded with the declaration,
both knowing decisions: the roadmap machinery is not
adopted for the house's programmes (the driver
checkpoint already carries that record; a second
derivation of the same state is the species the
programme exists to kill), and the status report's
format file carries its hand-kept label in the map and
the routes rather than in the file — the format is the
Author's own words, and the label does not edit them.
