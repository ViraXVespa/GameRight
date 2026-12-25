## Running prove

```
gameright flow prove [--root TREE] [--config PATH] [--experiment PATH]
    --task TEXT [--run ID] [--timeout SECONDS]
```

Prove is a harness step (S5): its verdicts come from the
judging harness, so they stay comparable and stamped, and
the binding is direct to the prove-cases machinery (#545)
— the design's interim binding is unnecessary now that
its runner, ledger and derivation have landed. The record
names which registered implementation ran:

- **prove-cases** — selection is by the change, and the
  change is the run's own diff artefact: the changed paths
  (and the deletion/rename statuses a path pattern cannot
  see) are read out of the patch implement sealed, the
  case universe — declared ∪ derived — is routed over
  them, and the selected cases run through the shipped
  runner into the tree's verdict ledger
  (`design/prove-ledger.jsonl`). With the diff a recorded
  absence (implement off), the run is a baseline capture:
  every live case runs.
- **prove-umbrella** — the interim binding: the
  `prove prove` umbrella over the working tree, same
  ledger, plus the landing check at the finish when
  the tree carries a landing declaration — the step's
  verdict composes both halves, each half's RESULT on
  the record, a FAIL in either failing the step with
  the failing half named. A tree with no landing
  declaration runs the umbrella alone, and the record
  names the absence.

The product is the verdicts artefact
(`flow-runs/<run-id>/verdicts.md`), *read back from the
ledger* — each run case's latest row, with its failure
classes and the judging install's stamp — so the record's
outcome and the ledger's standing verdict are the same
fact read twice. Verdicts the runner could not record are
not verdicts: a failed step names the problem, and no
artefact is fabricated over them. The artefact carries
the coverage read's four zeros after the run, and its
outcome word is the run's prove verdict: **PASS** when
the judged cases all stand passed, **FAIL** with its
classes when any case fails or cannot run, **UNPROVED**
when nothing was judged. A disabled prove is recorded as
skipped with its why, and the run ends unproved.
