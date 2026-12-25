## Running the gather

```
gameright flow gather [--root TREE] [--config PATH] [--experiment PATH]
    --task TEXT [--run ID] [--packet FILE]
```


The gather runs (S3) over the checked declaration — a
defective one runs nothing — and the run's task. Each run
writes its record under `flow-runs/<run-id>/`:
`record.json` (the task, the declaration, one entry per
step with its arm, state and artefact digests) and the
artefact files — the gather's is `packet.md`, the packet
the next steps consume. The record stands at the root,
not under `design/`, on purpose: the assembly sweeps the
tree's design documents, so a record kept there would
feed the next run its own prior packet. The arms:

- **assembly** — the step derives its targets from the
  task (the declared areas and routes it names) and
  assembles one `look context` packet per target into the
  artefact. Deterministic: the same tree and task assemble
  a byte-identical packet.
- **agent** — the step's language is the execution
  surface. The first invocation records the assignment
  (task, language text, the artefact's contracted path)
  with the step *awaiting*; the session gathers, and the
  completing invocation deposits its packet
  (`--packet FILE`) to be validated against the contract —
  present, non-empty — and sealed into the record. A
  session that deposits nothing records a failed step.

An experiment descriptor's `arms:` mapping selects the
gather's arm over the declaration's form — the benchmark's
arm-selection form. A disabled gather is recorded as
skipped, with its why; an arm that cannot complete records
a failed step, never a fabricated packet.
