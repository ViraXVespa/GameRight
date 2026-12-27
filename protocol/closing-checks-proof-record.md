# Closing checks — proof record

Part of [closing-checks.md](closing-checks.md).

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
| `doc code-map check` | `design/code-map-rows.md` (the map's committed source; its render publishes); the code files under the code roots |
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
