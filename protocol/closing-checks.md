# The closing checks

Part of [GameRight](../README.md). Both setup routes end
here: a brand-new project taking
[game-setup.md](../docs/game-setup.md)'s route and an existing repo
following [adopting.md](../docs/adopting.md) run the same closing
set to prove the setup is done. The set lives on this page
alone — each check names the step it proves, and where a
brand-new tree and an existing repo answer differently,
the expectation is stated in place for both. The step
numbers are adopting.md's — the existing-repo route's
steps; game-setup.md's route reaches the whole set at its
own step 6.

See [closing-checks-proof-record.md](closing-checks-proof-record.md) for the proof record contract.

## The closing checks

Run from your repo's root; each check names the step it
proves.

```
gameright prove deps                                  # step 1: RESULT PASS (or FAIL naming the missing program — install it, re-run)
gameright prove contracts                             # step 1: RESULT PASS, with a commands count — the registry's size on your install; it grows as commands are added, so the PASS is the expectation, not any fixed count
gameright look xref <a function name from your code> --root .   # step 2: INFO with no hits while the tree holds no code of its own for it to find; PASS, with the hit listed, once it does
gameright look context <a keyword from your game> --root .      # step 2: an INFO packet; its header names any sources still missing
gameright prove gd-load --all --root .                # step 2 (Godot): PASS, every script loads, on a tree with a project.godot; INFO before the tree has one
gameright doc changelog next --root .                 # step 3: INFO naming your base version (and the next, once an entry exists) — a tree with no base version yet (a brand-new starter project, before its first release) FAILs "no base version": that is the expected pre-release state, and the tree's own changelog/README.md states the pick-up — its anchor is the hand-kept record of the first release, not an input the command reads (its inputs are the CHANGELOG.md and the entries at the base ref the derivation anchors to — the remote's default branch, or the `--base-ref` named — and the tags; a tree with a remote but no discoverable base ref FAILs naming that, rather than stating from its own pool alone)
gameright prove load-graph --root .                   # step 4: PASS once routes.yaml routes your design docs — the starter's lay-down is such a tree, so a brand-new project PASSes here; INFO on a tree with no routes yet
gameright doc code-map check --root .                 # step 4: FAIL missing-code-map while the tree has no code map at all (author the table — the starter lays one down); INFO once the map exists while the code roots hold no live code (never a PASS over an empty universe); PASS once the roots hold code
gameright shot flows --root .                         # step 5: the flow survey (INFO while there are no flow files — a brand-new tree has none; the starter lays down no shot surfaces)
gameright shot gaps --root .                          # step 5: the coverage report (INFO while there is no states.json — a brand-new tree has none)
```

On a tree with no code of its own yet, the step-2
lookups take any name and keyword as their argument —
their answers there (no hits; a packet naming the
missing sources) do not depend on the choice.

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
