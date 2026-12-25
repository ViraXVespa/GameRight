## The check

```
gameright flow check [--root TREE] [--config PATH] [--experiment PATH]
gameright flow steps [--root TREE] [--config PATH] [--experiment PATH]
```

`flow check` reads the declaration and judges its coherence
before anything runs. PASS prints the assembled plan: each
step with its owner, kind, language, every need beside its
source (a seed, an earlier step, or a recorded absence), and
its produces. Where a step's language is one the flow
toggles govern (the understand and implement languages),
the plan line also names the text the declaration's
combination serves — `text served: its gather-off form` —
read from the declaration's own toggles, so the served set
is a fact of the declaration, not an inference from the
texts. The named toggle combinations are legal: gather
off (understand's input is the task alone; the plan records
`packet: none (gather off)`), understand off, implement off
(prove over an unchanged tree is a baseline capture), prove
off, and everything off except implement — the no-flow control
arm, declared in the same grammar as every other arm.

An incoherent declaration is refused in plain words, every
defect named: a step needing an artefact no seed or enabled
earlier step produces (a custom step needing `approach` with
understand off and no seeded approach is the canonical case —
the shipped steps carry registered tolerances for their
context artefacts; a project's own steps are held to the
strict rule), an artefact with two producers, a need only a
later step produces, an unknown kind, impl, artefact or
setting, a language that resolves in neither home. The same
refusal judges the declaration's stop half when one stands:
a routing table whose rows drift from the steps, or that
leaves a stop unrouted, is a defect of the declaration (the
stop-routing section below). No
declaration anywhere is *unverified*, never a pass: the check
renders no verdict over a pipeline it did not read.

`flow steps` renders the same read as the pipeline view — the
steps themselves, in order — for a reader who wants the
pipeline rather than a verdict.
