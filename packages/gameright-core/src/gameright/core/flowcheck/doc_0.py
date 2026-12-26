from __future__ import annotations


DOC_0 = """The flow declaration and its coherence read (issue #552, S1).

The GUIP job cycle (docs/job-cycle.md, #544) began as prose an
agent reads. This programme makes its steps data (the Author's
design, adopted 2026-12-14): a tree declares its pipeline in
``design/flow.yaml`` — each step's identity, kind, language and
artefact contract — and ``gameright flow check`` reads the
declaration and refuses an incoherent one in plain words BEFORE
anything runs. ``gameright flow steps`` renders the same read
as the pipeline view. Slice S1 declares and checks; it runs no
step (the language store is S2, the G arms S3, the U/I runners
S4, the P binding S5).

The declaration is written in the routes subset (no YAML
library enters core), a sibling of design/landing.yaml and
design/prove_rules.yaml in the same grammar and refusal
dialect. One top-level mapping, ``steps:``, in declaration
order — that order is the run order:

    steps:
      gather:
        kind: harness          # harness | agent | command
        impl: assembly         # harness only: the registered
                               # implementation
        language: flow/gather-assembly   # optional for harness
      understand:
        kind: agent
        language: flow/understand        # required for agent
        needs: [packet, task]
        produces: [approach]
      implement:
        kind: agent
        language: flow/implement
        needs: [task, approach]
        produces: [diff]
      prove:
        kind: harness
        impl: prove-cases
        needs: [diff]
        produces: [verdicts]

A step entry names exactly: **kind** (``harness`` — a
registered implementation; ``agent`` — an agent session driven
by its language; ``command`` — a declared command line, its
``run:``, admitted as data the way landing-check admits its
entries), **impl** (harness steps only, required there: one of
REGISTERED_IMPLS — a harness step needs a registered
implementation, and that asymmetry stands on the declaration's
face), **language** (a reference into the language store:
required for agent steps, optional for harness steps, never
for command steps), **variant** (only beside a language: names
the variant file, §2 of the design — ``terse`` resolves
``flow/understand-terse``; the un-suffixed file is the shipped
variant, and ``variant: shipped`` names it), **owner**
(``harness`` | ``project`` — whose step this is; see below),
**needs** / **produces** (the artefact contract with the
step's neighbours, over the closed vocabulary ARTEFACTS),
**enabled** (false = the step does not run, and the read says
so by name — a skipped step is a recorded fact, never a silent
absence), and **why** (free text: the place a toggle's reason
lives).

**Project steps are first-class** (the Author's direction,
2026-12-14): a project routes its own steps into the pipeline
beside the harness's — DepthDriver's issue triage, a repo's
PR closing policies, today prose disciplines — as ordinary
data in the same declaration, under the same contract and the
same coherence rules. Ownership is visible, not structural:
a step declares ``owner: project`` (or ``harness``); undeclared,
ownership derives from the name — the four shipped steps
(gather, understand, implement, prove) are the harness's,
every other name is the project's — and the read names each
step's owner on its line, so a pipeline's provenance is legible
at a glance. DepthDriver's declaration is the named first
consumer.

Two standing seeds open every run: ``task`` (the work the run
exists for) and ``record`` (the kept record the harness itself
maintains as facts land). A declaration may seed more with a
top-level ``inputs:`` list. A harness step whose impl carries
a default contract (assembly produces the packet; the prove
implementations take the diff and produce the verdicts) may
omit the matching needs/produces — a declared value replaces
the default; steps of any other kind declare their whole
contract.

Coherence, checked before anything runs (design §1): every
artefact has at most one producer among the declared steps,
and every enabled step's needs are satisfied by the seeds
plus the produces of enabled earlier steps. One refinement
carries the design's named legal combinations: the shipped
steps' contracts tolerate a recorded absence for their context
artefact — understand may take ``packet`` as none when gather
is off (its input is then the task alone), implement may take
``approach`` as none when understand is off, prove may take
``diff`` as none when implement is off (a baseline capture
over an unchanged tree). The read records each such absence
by name (``packet: none (gather off)``). A step outside the
shipped four holds no registered tolerance: its needs must be
met by seeds or enabled producers, so a custom step needing
``approach`` with understand off and no seeded approach is
refused, naming the step, the artefact, and what would
satisfy it. Declaration order is run order, so a need only a
later step produces is refused the same way.

"""
