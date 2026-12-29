from __future__ import annotations
from .constants import PHASES, _title
from .plan import _Plan
from .module_files_late import _module_files_late
from .module_files_tools import _module_files_tools
from .indexes import _protocol_doc
from .language_articles import articles_body


def _module_files_early(plan: _Plan) -> dict[str, str]:
    files: dict[str, str] = {}
    if plan.has("graph"):
        files["protocol/load-graph.md"] = _protocol_doc(
            "Load graph",
            "changing routes, doors, or how docs cite each other",
            """The human sketch of the routing graph. The
machine-readable truth is `design/routes.yaml`; this doc is
the picture a human reads, and `gameright prove load-graph`
is the check that keeps the two in agreement — in CI, from
the day the starter laid this system down.

## The picture

Boot (`AGENTS.md` + the path file) → requires → the door the
work matches → that door's Job table → gates when their
trigger fires. Indexes are lookup surfaces, reached when a
route names them, never boot files.

## Citation rules

- Navigation is `design/routes.yaml` alone. Topic bodies do
  not name doc paths; there is no "see also".
- The one exception: a door's Job table names its own
  siblings — that table is routing, written in the door.
- Boot expectations derive from `design/routes.yaml` alone.
  A checker, a doc, or a habit that hard-codes a second copy
  of the boot set is a bug: the routes change, the copies
  rot.
- When a doc is added, moved or renamed, its routes entry
  moves in the same change, and `prove load-graph` is the
  proof it still holds together.""",
        )
    if plan.has("sessions"):
        for surface in plan.surfaces:
            body = f"""The entry doc for the {surface} surface: what
a session acting as {surface} boots with, and the mechanics
that are this surface's alone.

## Boot set

`AGENTS.md`, this file, `protocol/agent-protocol.md`,
`design/constraints.md` — then the door the work matches.
Anything beyond that is opened because a route sent you
there, not for context.

## This surface's mechanics

<The write mechanics, tools and habits that belong to the
{surface} surface and no other — filled in as the surface
earns them. Shared mechanics live in the core protocol
docs, not here.>"""
            if plan.has("phases"):
                phase_rows = "\n".join(
                    f"| {phase.capitalize()} | protocol/session-{surface}-{phase}.md |"
                    for phase in PHASES
                )
                body += f"""

## Phases

This surface works in phases; each phase has its own doc,
opened when the phase starts:

| Phase | Doc |
|---|---|
{phase_rows}"""
            files[plan.session_file(surface)] = _protocol_doc(
                f"Session: {surface}", f"acting as the {surface} surface", body
            )
            if plan.has("phases"):
                for phase in PHASES:
                    files[f"protocol/session-{surface}-{phase}.md"] = _protocol_doc(
                        f"Session: {surface} — {phase}",
                        f"the {surface} surface enters its {phase} phase",
                        f"""The {phase} phase of the {surface} surface.

## The phase's job

<What this phase produces, and what it must not produce —
the phase before it and the phase after it own those.>

## Exit

<What must be true, and recorded where, before the work
leaves this phase. The next phase opens this doc's exit
record, not the chat history.>""",
                    )
    if plan.has("worker"):
        files["protocol/worker.md"] = _protocol_doc(
            "Worker constitution",
            "a restricted worker is running, or a job is being chartered for one",
            """A worker is a restricted agent: it does exactly
the job its charter names, with the read set its charter
names, and stops at the charter's edges. This constitution
is the standing law every charter inherits.

## The worker's law

- **Narrower scope wins.** The charter's mandate is the
  whole job. Work outside it is not initiative; it is a
  report back, not a change.
- **The read set is closed.** The charter names what the
  worker may read. Anything else is opened only if the
  charter's routes lead there.
- **Pass is defined by the charter.** The worker reports
  against the charter's pass definition, with evidence —
  never against its own sense of done.
- **No silent invention.** Missing facts are reported as
  missing. A worker never fills a gap with a plausible
  guess and presents the result as found.
- **Escalate, don't improvise.** A charter contradiction,
  a missing input, a failing gate the job did not cause:
  stop, report plainly, wait.

## What a worker never does

- Widens its own mandate or read set.
- Edits the charter it is running under.
- Reports a check it did not run as run.""",
        )
        files["protocol/worker-jobs/README.md"] = """# Worker jobs

Status: open — decided by <the project owner>, <YYYY-MM-DD>
Read when: chartering a job for a restricted worker

One file per worker job: `protocol/worker-jobs/<job>.md`.
A job charter is complete when a worker who has read only
the charter and `protocol/worker.md` can do the job and
report against it. A charter carries:

- **Mandate** — the job, in one paragraph, and its edges:
  what is explicitly not the job.
- **Read set** — the files and surfaces the worker may
  read, named exactly.
- **Inputs** — what the job starts from, and where each
  input lives.
- **Pass** — the definition of done, as checks that can
  fail, with the evidence each produces.
- **Report** — where the result goes, and in what shape.

There are no charters yet; the first job earns the first
file.
"""
    for name in plan.languages:
        carried = articles_body(name)
        if carried is not None:
            # A toolset carrying this language's generalized
            # articles stands installed (issue #1361): the
            # language doc is the articles in the scaffold's
            # form, with the project's own configuration
            # standing apart under its own head — its own
            # calls, never graded against the articles.
            body = carried.rstrip() + """

## The project's own configuration

<The project's warning configuration and placement
instantiations: its own calls, recorded here. They stand
apart from the articles above and are never graded
against them.>"""
        else:
            body = f"""The {_title(name)} law for this repo: the rules
{_title(name)} code here follows beyond what the compiler
enforces. Filled in by the project as its conventions
settle; an empty section is a convention not yet chosen,
not permission to improvise one per file.

## Types and shapes

<The typing and data-shape conventions.>

## Style

<Formatting, naming, and structure conventions the formatter
does not decide.>

## Warnings

<Which warnings are errors here, and which are noise — and
who decided.>"""
        files[f"protocol/language-{name}.md"] = _protocol_doc(
            f"Language: {name}",
            f"writing or reviewing {_title(name)} code",
            body,
        )
    return files


def _module_files(plan: _Plan) -> dict[str, str]:
    """The opt-in modules' files — only the selected ones. Each
    is a frame in the same shapes as the core: prompts and empty
    tables, never invented project content."""
    files = _module_files_early(plan)
    files.update(_module_files_tools(plan))
    files.update(_module_files_late(plan))
    return files
