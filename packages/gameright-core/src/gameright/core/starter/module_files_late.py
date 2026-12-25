from __future__ import annotations
from .plan import _Plan
from .indexes import _design_doc, _protocol_doc
from .constants import _title


def _module_files_late(plan: _Plan) -> dict[str, str]:
    files: dict[str, str] = {}
    for name in plan.machines:
        files[f"protocol/machine-{name}.md"] = _protocol_doc(
            f"Machine: {name}",
            f"work runs on {_title(name)}, or its state matters to the work",
            f"""Working on {_title(name)}. Machines are named
descriptively — what they are and what they run — never by
an absolute path or a private address; those live in the
machine's own configuration, not in this doc.

## Inventory

<What the machine is: hardware, operating system, the
runtimes and tools the work depends on, and how a session
reaches it.>

## Read summaries, not raw state

When this machine's state matters, read the smallest
summary that answers the question — a status command's
verdict, not a directory listing of everything. Raw dumps
are for diagnosis, and are labelled as such when taken.

## Write safely

<The write discipline for this machine: what may be
written directly, what goes through a queue or a job, what
is never touched while work is running.>""",
        )
    if plan.has("media"):
        files["protocol/media-generation.md"] = _protocol_doc(
            "Media generation",
            "generating, reviewing or shipping generated media",
            """Generated media is produced in isolation and
admitted by review — never written straight into the
project's live surfaces.

## Isolation

Generation happens in a scratch area, with the inputs
recorded (the prompt or source, the model and version, the
settings, the seed where there is one). An output whose
inputs are not recorded is not reviewable and is not kept.

## Review gates

- An output is reviewed against the brief it was generated
  from, by a session that did not generate it where the
  work allows.
- What passes is copied into its real home with its
  provenance; what fails is deleted or kept in scratch as
  a named counterexample — never left ambiguous.
- <The project's own gates: sizes, formats, licences,
  likeness rules — filled in as they are decided.>""",
        )
    if plan.has("coverage"):
        files["protocol/coverage.md"] = _protocol_doc(
            "Coverage",
            "judging whether a phase, a surface or a release is actually covered",
            """The acceptance checklist, kept separate from
`design/constraints.md`: constraints are the lines a change
may not cross; this doc is how the project tells whether
what it claims to have is actually there — every surface
exercised, every claim with its proof named.

| Area | Covered by | Last exercised |
|---|---|---|
| <a surface or claim> | <the check, walk or record that covers it> | <date, or "never" — said plainly> |

A row whose coverage is "we believe it works" is not
coverage; it is a gap wearing a row. Gaps are listed as
gaps, with the work that would close them.""",
        )
    if plan.has("freeze"):
        files["protocol/freeze.md"] = _protocol_doc(
            "Freeze",
            "this tree is frozen or in maintenance-only mode",
            """The governance for a frozen tree: what may
still change, what may not, and who lifts the freeze.

## Permitted while frozen

- <The change classes still allowed — typically: fixes for
  data loss or security, and nothing else.>

## Not permitted

- <Everything else: features, refactors, cleanups,
  "while I'm here" changes of any size.>

## The freeze

- Frozen by: <name, date, and the reason>
- Lifted by: <who may lift it, and what has to be true
  first>

A change that argues it is an exception is reviewed
against this doc, not against its own urgency.""",
        )
    if plan.has("archives"):
        files["design/archives.md"] = _design_doc(
            "Archives",
            "finding or citing a historical build or artifact",
            """The catalogue of historical builds and
artifacts: what was published, when, and the exact commit
it was built from. A row is a record, written when the
artifact ships and never edited after — a correction is a
new note under the row, dated.

| Artifact | Published | Commit | Notes |
|---|---|---|---|
| <nothing archived yet> | — | — | — |""",
            kind="record",
        )
    if plan.has("automation"):
        files["protocol/automation.md"] = _protocol_doc(
            "Automation",
            "a scheduled job or a local-model automation runs, or one is being added",
            """The protocol for unattended work: scheduled
jobs, watchers, and local-model automation. Unattended work
runs under a charter, like a worker's, and reports like
one.

## The charter rule

Every automated job has a written charter before it runs:
its trigger, its inputs, its one job, its outputs, and
where its report goes. A job without a charter is a script
someone forgot, and it is retired or chartered — not left
running on trust.

## Failure reporting

A failed run reports itself in the same channel a success
does, in the same shape, naming what failed and what state
it left behind. Silence is never a success signal: a job
that cannot report its failure is not finished being
built.

## Local models

<A local model's output is a draft until a check or a
review admits it — the same isolation and review gates as
generated media (`protocol/media-generation.md`) where
that module is in force, and this rule where it is not.>""",
        )
    if plan.has("skills"):
        files["protocol/skills.md"] = _protocol_doc(
            "Skills",
            "packaging a role's workflow as a reusable skill, or picking one up",
            """How this project packages role workflows as
skills: a skill is a workflow a role runs often enough
that re-deriving it each session costs more than writing
it down once, well.

## When a workflow becomes a skill

- It has run the same way at least twice, and the shape
  held.
- Its inputs, steps and pass definition can be written
  without the session that invented it present.
- Getting it wrong has a cost worth preventing.

## The registry

| Skill | Serves | Lives at |
|---|---|---|
| <no skills yet> | — | — |

The routing graph's `skills` bucket in
`design/routes.yaml` names the same set for agents; this
table is the human picture. The two are updated in the
same change.""",
        )
    return files
