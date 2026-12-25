## Triaging a red umbrella: `gameright prove triage`

The speciation of a red umbrella, performed as machinery
(issue #728; the retired triage-prove-failures skill's
protocol). Triage runs the umbrella the way the failure
arrived (`--range`, `--gates` and `--timeout` as the
umbrella's own), reads each failing check's own lines,
and names every failure's species over a closed four:

```
gameright prove triage --range origin/main...HEAD --root ~/path/to/game-repo
```

- **Real defect** — the check names something the change
  set itself broke: a contract the code violates, a doc
  claim its own record contradicts, drift the diff
  introduced. A failed or unrunnable prove case speciates
  here too, as does a size check's stray (a placement
  error, never baselined) and a size failure with no
  baseline standing to bank against. The remedy is the
  change set's fix; no banking, regeneration, or ruleset
  edit answers it.
- **Baseline banking** — a size check (file-cap,
  docs-size, script-cap) whose ratchet moved, stated
  by its rows: stale entries bank on a plain re-save
  through the owning check's own `--save-baseline`; new
  and grown debt is unbaselined — pay it down, or bank it
  only as a deliberate raise with `--allow-raise` and
  `--raise-issue` recorded on the entry. A baseline JSON
  is never edited by hand.
- **Stale generated surface** — catalogs names a
  `generated/` file stale against the registry. The
  remedy is regeneration with the owning command, never a
  hand edit and never a hand merge; on a branch, on the
  merged tree.
- **Registry divergence** — the tree's generated catalog
  states commands the running build's registry does
  not carry: the running build lags the tree's registry,
  so its catalogs verdict cannot judge the change set.
  The remedy is the tree build's reproduction — its
  verdict judges (the prove job's registry-divergence
  fallback performs it in CI); if the tree build fails
  too, it is not divergence, and its own lines reclassify.
  The surfaces are never regenerated with the lagging
  build, which would stamp them with the smaller registry.

A failure no tell names is reported **indeterminate**,
its lines carried verbatim and no remedy invented.
Triage performs no remedy itself: the remedies are the
owning surfaces' acts, and the report closes with the
discipline the skill carried — a red prove is never
answered by disabling a check, widening a ruleset trigger,
weakening a cap, or banking a raise without its record,
and the close-out is a whole-umbrella re-run. The verdict
mirrors the umbrella's: FAIL while any failure stands
speciated, the umbrella's own status when there is
nothing to speciate.
