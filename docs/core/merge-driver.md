## `gameright setup merge-driver`: generated files, merged by regeneration

A generated file is never merged as text (issue #840). The
declarations are the commit-time machinery's own — the
surfaces `setup ci` detects and the commit-time renders
keep fresh — mapped
to the files they own: the registry surfaces, the roadmap
render, the code-map sync, the size baselines, the CI
workflows, a carried showcase site.
`--install` wires the machinery once per clone: a
`.gitattributes` block routing those paths to the
`gameright-regen` merge driver (committed — it travels with
the tree), and the clone's git config naming the driver's
command (never committed). The driver itself, invoked
mid-merge, neither merges nor regenerates: a merge is still
being computed then, so the tree holds pre-merge sources and
a regeneration would bake one side in and call it the merge.
It leaves the file conflicted and names, on stderr where git
passes it through, the surface that owns the file and the
command that finishes the job. That command is the resolver
(the default act): run once the merge has stopped and any
source conflicts are resolved by hand, it regenerates every
conflicted generated file from the merged tree through its
surface's render — the baselines under their own flow, the
derivation naming the merge's incoming ref — verifies the
regeneration convergent (the render runs twice; the file
must settle), and stages the result — staging what stands:
a declared path absent from the tree and the index (a
baseline this tree never carried, as a baseline exists only
where its check runs) has nothing to stage and is skipped,
never a pathspec the whole staging fails on (issue #1567).
Its refusals are named
and leave the file conflicted: a file one side deleted while
the other changed it (existence is a person's decision), a
file whose sources are themselves still conflicted, a render
that fails, a regeneration that does not converge. Files no
surface owns are listed as hand-resolution and never touched.
`--list` prints the declared paths; `--uninstall` removes
the block and the config.

```
gameright setup merge-driver --install    # wire this clone's driver
gameright setup merge-driver              # resolve a stopped merge by regeneration
gameright setup merge-driver --list       # the declared generated paths
```
