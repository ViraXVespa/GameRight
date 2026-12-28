## The prove ruleset: the entry forms

- `enabled: false` — the check never runs under the umbrella.
- `always: true` — the check stands in the tree's always-run
  set (issue #747): it runs on every umbrella run, whatever
  the change set carries, the trigger — built-in or `when` —
  no longer deciding. `enabled: false` still stands it down,
  and gd-load still needs the umbrella's `--gates` switch on
  top: `always` is a selection stated form, not the
  operator's say-so for a runtime gate. The run's face names
  the always-run checks it selected.
- `when: [patterns]` — replaces the check's built-in trigger with
  fnmatch path patterns over the changed paths (`*` spans
  folders, as in the demo). gd-load keeps the umbrella's
  `--gates` switch on top of either trigger: the flag is the
  operator's say-so for a runtime gate, not a path condition, so
  a ruleset cannot switch it on by itself.
- `classes: [...]` — the failure classes the check's failures
  carry (below). A failing check's verdict line then reads e.g.
  `check catalogs: FAIL (drift, stale)`, and the umbrella's
  result fields name the classes that failed (`failed_classes`).
- `limit: N` — docs-size only: its byte limit for this tree. (The
  caps' limits are not the ruleset's to tune — they already live
  in `design/routes.yaml`'s `file_types`.)
- `allow: [...]` — diff-drift only: `file|symbol` pairs the
  check does not report — a surviving naming the tree knows is
  deliberate, as a test fixture naming the old form to reject
  it (the demo carried the same confession as `drift_allow` in
  its rules file). A line stating such a pair — the list's own
  text, in the rules file itself — is not a naming either: the
  judge does not indict its own exemptions.
- `tiers:` — docs-size only: named budgets by kind of doc, the
  demo's door / sibling / hard-stop discipline as data. Each tier
  is a mapping with a `limit` and a `when:` list of path patterns
  claiming its docs; a doc is judged under the first tier that
  claims it, and the check's `limit` judges the rest (the default
  tier). Declaring tiers makes docs-size a budget under the
  umbrella: it FAILs while a doc stands over its tier, and each
  listed row names the tier. Undeclared, docs-size stays the
  flat INFO sweep it has always been.
- `components:` — docs-size only: the component tier's
  declaration (issue #748, below). Each component is a mapping
  with only a `when:` list of path patterns claiming its docs —
  a named subsystem whose docs the check totals and banks.
  A component carries no limit: its budget is the total banked
  in the size baseline. file-cap's components are declared in
  `design/routes.yaml` instead, beside its `file_types`.
- `change-base: REF` — docs-size / file-cap / script-cap only:
  the change judgement's anchor (issue #873). With it declared,
  the umbrella and the CI jobs `gameright setup ci` generates
  judge a change against the check's baseline as it stands at
  the ref, the working baseline file read only as claims: an
  upward claim applies where its raise records cover the move,
  new and grown debt against the ref's baseline fails, and
  stale is reported, never taxed, because the baselines
  re-derive at landing. The claim judgement is scoped to the
  change's own moves (issue #1243): the ref moves while a
  change stands open, so a claim's records cover where they
  chain continuously from any waypoint of the entry's own
  recorded history — the ref's value, the merge base's, or
  any from/to the standing records name — to the claimed
  value, and the append-only leg judges the claim against
  the records that stood at the merge base of the change and
  the ref, so a sibling landing's banked raise neither breaks
  an honest claim's chain nor taxes it for records it never
  saw; a record that stood at the merge base and is missing
  from the claim remains the pardon problem, and where no
  merge base can be read the strict rule stands. This tree
  declares `change-base: origin/main` for all three checks
  (issue #912), so no branch banks a baseline here: a change's
  growth stands as a claim under its issue, and the landing
  derivation writes the landed baseline.
- `gate: off` — docs-size / file-cap / script-cap only: the
  check's gate stood down by configuration (issue #1751).
  The check still runs everywhere it ran and reports in
  full — measurement stays on — and its failure fails no
  run: the umbrella carries it apart from its tally and
  names it on the verdict line, the standalone commands
  report it as measured-not-blocking, the baselines read
  carries a stood-down member's non-currency the same way,
  and `gameright setup ci` wires the check's plain job as
  continue-on-error under a comment naming the
  declaration. It is the temporary form, declared for a
  window the tree names (a design recreation, say):
  standing the gate back up is the flip to `gate: on` (or
  removing the key) and a regeneration. A defect — the
  check unable to judge at all — still fails: the setting
  stands down size verdicts, not the instrument. This tree
  declares `gate: off` for all three checks for the design
  recreation's window (the Author's direction, 2026-12-21);
  its own ruleset header carries the window's terms and
  the re-enable.
