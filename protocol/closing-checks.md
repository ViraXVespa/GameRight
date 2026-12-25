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

## The proof record: do not re-run what is already proved

These checks are deterministic functions of what they
read, so a verdict stands while its inputs stand — and
re-running a proved check every session is waste, not
diligence. The proof record makes the standing checkable:
it lives in `SETUP_NOTES.md` as a machine-kept block
(between the `gameright-proof` markers; the starter lays
the empty frame, and `gameright setup proof` keeps the
block — the rest of the file remains the project's).

**The first session** runs the closing checks in full,
then records them:

```
gameright setup proof --record
```

`--record` runs every step that has no standing verdict
and writes the block: per step, its verdict (the check's
own RESULT line), the instant, and an **input
fingerprint** — a hash of exactly what that check reads,
in the named groups of the table below.

**A returning session** reads the record first:

```
gameright setup proof --check
```

`--check` recomputes every fingerprint *without running
any check* and renders each step's state:

- **PROVED** — the fingerprint is unchanged and the
  recorded verdict was healthy (RESULT PASS or INFO).
  Skip the step; do not re-run it.
- **STALE** — an input changed; the render names the
  changed group. Re-run that step.
- **FAILED** — the recorded verdict was a failure. A
  failure is never skipped, however fresh: re-run it.
- **UNRECORDED** — no verdict stands. Run it.
- **EXCLUDED** — the step is never skipped, by name
  (below). Always re-run it.
- **ABSENT** — the step's command is not in this
  install; it takes no part.

After re-running the named steps, close with
`gameright setup proof --record` again — it runs exactly
the steps still owed and rewrites their entries; PROVED
steps are not re-run.

**The closing run** performs the whole set in one
command:

```
gameright setup proof --run --name <a fresh name> --keyword <a keyword>
```

The recorded steps stand under the record's discipline
— owed steps run and are recorded, PROVED steps are not
re-run — and the never-skipped steps run with the set:
`prove deps`, the two lookups on the name and keyword
the session names, and, on a shared tree, the three
coordination checks. Without both choices the run
refuses before anything runs: the lookups take the
session's own arguments, and the set does not run in
part. Each verdict prints as rendered, and the run
closes PASS when every step that took part rendered
healthy, FAIL naming the steps that did not — the run
an adoption closes with, the set performed by the
command rather than transcribed by hand.

**Invalidation is a state, not a judgement.** A step is
skippable exactly when its fingerprint recomputes equal
*and* the recorded gameright version equals the installed
one: the installed version is an input to every step, so
a version change makes every step STALE at once. Nothing
else extends a verdict's life, and no session decides a
step is "probably still fine".

**What each fingerprint reads** (the same table the tool
implements):

| step | its inputs |
| --- | --- |
| `prove contracts` | the installed command registry |
| `prove gd-load` | `project.godot`; the `.gd` files; the Godot program version |
| `doc changelog next` | `CHANGELOG.md` and the unreleased entries at the base ref (the remote's default branch, or `--base-ref`'s); the git tags |
| `prove load-graph` | `design/routes.yaml`; the `design/`, `protocol/` and `docs/` docs |
| `doc code-map check` | `design/code-map.md`; the code files under the code roots |
| `shot flows` | the shot-flow files (`tools/data/shot-flows/*.json` except `states.json`) |
| `shot gaps` | `states.json`; the shot-flow files |

**Excluded from skipping, by name:** `prove deps` — its
subject is the machine's installed program set, and
fingerprinting it would mean probing every program,
which is the check itself; and the step-2 lookups
`look xref` and `look context` — their argument is a name
or keyword the session chooses each time, so there is no
fixed input set to fingerprint. Both always re-run; they
are cheap, and their freshness is the point. They stand
outside the record entirely: the block holds entries for
the seven fingerprinted steps only — `--record` runs
those seven, the ones owed — and the excluded three are
run directly, each session, leaving no entry.

**The set follows the tree's scenario**
([setup.md](../docs/setup/scenario-profiles.md#scenario-profiles-a-setup-carries-what-its-scenario-needs)):
a tree serving the shared profile adds the coordination
verification steps — `status claims-check`, `status
decisions-check`, `status gates-check` — as EXCLUDED
steps of the same kind: their subject is the
coordination state as it stands when they run, not a
fixed tree input set, so no fingerprint can stand for
them and they are re-run every session, leaving no entry
in the block. A solo tree's set never carries them, and a
tree with no recorded scenario renders exactly the set
above. Changing the profile re-opens exactly the
affected steps: the added steps stand owed, the dropped
steps take no part, and the seven fingerprinted steps'
verdicts stand across the change — the profile is not
among their inputs.
