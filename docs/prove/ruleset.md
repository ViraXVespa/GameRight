## The prove ruleset: `design/prove_rules.yaml`

The selection above is the *default* ruleset. A tree can declare
its own in `design/prove_rules.yaml` (issue #277 — the demo kept
its prove ruleset as data, `tools/data/prove_rules.json`; this is
that mechanism in this repo's declaration shape, parsed with the
same subset discipline as `design/routes.yaml`). The file's
`checks:` mapping overrides the default per check; an absent
check, or an empty entry, keeps its default. Each entry takes:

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

```yaml
checks:
  catalogs:
    classes: [drift, stale]
  selftests:
    enabled: false
  docs-size:
    limit: 12000
    tiers:
      door:
        limit: 4000
        when: ["README.md", "docs/README.md"]
      reference:
        limit: 20000
        when: ["docs/reference/*.md"]
```

The failure classes are the demo's (its `check_prove.py`): verdict
vocabulary, not severities — they say what *kind* of disagreement
a failure is, so a reader or another agent's procedure can key on
the kind.

- **drift** — a derived surface no longer matches the source it
  derives from: generated files stale against the registry,
  routes naming docs that are not in the tree, the CLI parser
  missing a registered command.
- **claim** — a doc's claim about itself disagrees with its own
  record: a lifecycle declared not-started over a body carrying a
  settled decision, a status word outside the vocabulary the
  tree's indexes declare.
- **stale** — a surface goes on naming a thing that has been
  superseded or retired: docs invoking a `gameright` command that
  no longer exists.

The diff-semantic checks (issue #546) carry the classes in the
demo's original diff sense, one each: diff-drift → drift (a
removed name still named in the tree), diff-claim → claim (a new
comment naming a module the diff did not touch), diff-stale →
stale (an untouched dependent repeating a changed docstring's
words). The two senses share the words because they share the
shape — a surface disagreeing with its record — judged over
different surfaces.

The default mapping gives the classes to the checks whose failures
are those disagreements — contracts → drift; catalogs → drift,
stale; load-graph → claim, drift; the diff checks as above — and
none to the size caps, the selftests, or the runtime gate: a size
failure is a plain failure, and dressing it in a class would claim
a semantics it does not have. A tree's ruleset can reclass any check's failures (the
classes are the tree's vocabulary to assign), but the class
*names* are closed: an entry naming an unknown check, an unknown
class, an unknown setting, a `limit` on a check that has none, or
any other shape the format cannot carry is refused in plain words
before anything runs — the umbrella reports the unusable ruleset
itself rather than run a selection the tree did not declare, and
rather than silently fall back to the defaults the file meant to
override. A tree with no ruleset file gets exactly the
long-standing selection and output; the classes ride only a
declared ruleset. This repo's own `design/prove_rules.yaml`
declares the default selection and mapping it runs under,
and `gameright setup starter` lays that same default
selection down for a new adoption (issue #274), so an
adopting tree runs the umbrella under a declared ruleset
from its first day.

Beside the classes, every verdict line carries its owning
address where the tree's routes state one (issue #1008):
`check load-graph: FAIL (claim, drift, door: prove.static-checks)`,
`check file-cap: PASS (door: prove.static-checks)`. The
address is the one the row→door join in `design/routes.yaml`
names — a door's `systems:` list governs the code-map row
the verdict answers to: for a check, the package that
implements it (the generic half is gameright-prove's,
script-cap and gd-load are gameright-godot's); for a case,
the rows its `covers` name. The stamp carries the whole
`door.job` where the joined door carries the job the work
answers to (issue #1227) — for a check, the job of prove's
own division (the static checks, the selection's diff
detectors, script-cap under its own name on the Godot side,
gd-load among the runtime gates); for a case, the cases
job — and the door alone where the door carries no such
job: the address is checked against the map at the read,
never asserted past it. The ledger rows a case's verdict
records carry the same address. The stamp is read from the
routes at the run, not declared in the ruleset, and it is
independent of the classes: it rides PASS and INFO lines
as well as FAIL, ruleset or no ruleset. A verdict whose
row the join does not govern — no routes file, no join
declared, a doorless or undecided row — carries no
address: the owner is the tree's stated form, and an
unstamped line says the tree has not made it, never a
guessed address. A report (the triage report, a desk)
routes a verdict from the line itself, without joining
check → package → address by hand.

The selection itself can key on the address (issue
#1227): `gameright prove prove --job prove.selection` runs
the checks and cases whose verdicts carry that address —
a bare door (`--job prove`) runs every address under it —
and reads no change set. The work at an address is derived
from the same join the verdicts stamp, so the work a
verdict names is the work the address runs. An address the
routes do not carry is refused in plain words before
anything runs; an address that resolves but stands over
no prove work (a door's documentation job, say) runs
nothing and says so, an INFO rather than a vacuous pass.
gd-load keeps its `--gates` switch over this selector too:
naming the gate's address selects it without switching it
on, and a run that cannot start it for want of `--gates`
names it unrun on its face. `--job` and `--case` name two
different runs; given together they are refused.
