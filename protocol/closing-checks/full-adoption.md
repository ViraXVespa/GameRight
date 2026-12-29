## Full adoption

The two paragraphs below belong to adopting.md's opt-in
full setup: they define done for a full adoption, and
they turn on a live-code universe. The brand-new route's
close is the set above — a new tree does not owe these
at its first close.

For a **full** adoption, four more results define done
(adopting.md's full-setup section): `gameright doc
code-map check --root .` PASSes against a live-file
universe that actually contains the project's scripts
(they sit under `scripts/` now — the map's rows name
`scripts/` paths), `gameright prove script-cap --root .`
runs with no layout strays, `gameright prove load-graph
--root .` PASSes over the whole routed doc set, and
`gameright look xref <a function name> --root .` finds its
hit with no `--path` override. If any of those passes only
because there was nothing for it to see, the configuration
is partial, not full.

For a **full** adoption of a non-Godot, Python-package
project, the defining results are adopting.md's non-Godot
full section's: `gameright doc code-map check --root .`
PASSes over the `.py` universe under the declared
`code_roots` (the map's rows name paths under those
roots), `gameright prove load-graph --root .` PASSes over
the whole routed doc set, `gameright prove file-cap
--root .` PASSes with the tree's declared types,
`gameright look func <a function name> --root .` finds its
definition with no `--path` override, `gameright look
xref <the same name> --root .` finds its hit under the
same declared roots, and the roadmap, task, and CI checks
report green together. The Godot-only results above — the
`scripts/` universe, `script-cap`, the shot surfaces — are
not applicable to such a project, not unmet.
