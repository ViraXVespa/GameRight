## The prove ruleset: failure classes and verdict addresses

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
