from __future__ import annotations
from .. import (
    cisetup,
    enginefact,
    memberplace,
    platformfact,
    routegen,
    scenarioprofile,
    skillplace,
)
from .plan import _Plan
from .indexes import _design_doc, _design_index, _protocol_doc
from .protocol_files import _protocol_files
from .protocol_files_late import _protocol_files_late
from .prove_rules import _prove_rules_text
from .routes_text import _routes_text
from .constants import _title


def _design_files(plan: _Plan) -> dict[str, str]:
    topic_title = _title(plan.topic)
    files: dict[str, str] = {}
    files["design/README.md"] = _design_index(plan)
    files["design/overview.md"] = _design_doc(
        "Overview",
        "project purpose, scope, principles, what this project is",
        """<The project's front door: what it is, in the owner's
words. The starter lays down the questions; the owner answers
them. An unanswered question stays a question — agents do not
fill these in by assumption.>

## Purpose

<What is this project for? Who is it for?>

## Scope

<What is in? What is explicitly out?>

## Principles

<The few rules every design choice here answers to.>

## Non-goals

<What this project will not become, however easy it would be.>

## Acceptance

<How anyone can tell the project is doing its job. The hard
constraints live in design/constraints.md.>

## Open questions

- <A decision only the owner can make, still unmade.>""",
        code="none yet",
    )
    files["design/constraints.md"] = _design_doc(
        "Constraints",
        "before changing scope, shape, or anything the project promises",
        """The hard constraints: the lines a change may not cross
without the owner's explicit say-so. Product scope lives
here; code-architecture rules live with the doors they
govern, and working rules live in `protocol/` — this file is
what the project promises, not how it is built or how agents
work.

## Hard constraints

- <A line that may not be crossed, and whose line it is.>

## Completion

A piece of work is complete when it meets the acceptance
criteria in `design/overview.md` and crosses none of the
lines above. The proof standard is `protocol/prove.md`.""",
        code="none yet",
    )
    files["design/routes.yaml"] = _routes_text(plan)
    files["design/prove_rules.yaml"] = _prove_rules_text()
    files[f"design/{plan.topic}.md"] = _design_doc(
        topic_title,
        f"<the triggers for {topic_title} — the owner replaces these with the real ones>",
        f"""This file is the door for {plan.topic}: the shared rules
every job under it follows. Open the Job-table sibling only
when its row matches the work in hand; the settled design
for a job lives in its sibling, not here.

<Shared rules that apply to every job under this door. The
owner writes the real ones; until then this door is a frame,
not a design.>

| Job | Open |
|---|---|
| <no jobs yet — add a row when a job earns its own file> | — |""",
        code="none yet",
    )
    files["design/code-map.md"] = """# Code map

Status: index
Read when: finding which files a system owns, or adding code

One row per system: the system, and its live files as
backtick-ticked paths. A bare basename inherits the folder of
the last full path before it; a tick ending in `/` names a
folder and covers everything under it.

The map is kept in the same change as the code: a new system
earns a new row written into the table; after that, a change
that adds, moves or deletes a live file patches its row's
membership (`gameright doc code-map patch`). `gameright doc
code-map check` diffs this table against the live files — a
script no row covers, a listed file that is not there, a
file in two rows. There are no rows yet: the first system
earns the first row when its code lands.

| System | Live files |
| --- | --- |
"""
    files["design/tunables.md"] = _design_doc(
        "Tunables",
        "a number the project runs on changes, or you need its current value",
        """The numbers layer: values the project runs on live in
tables like this one, never buried in prose — a design doc
says what a number governs, this file says what it is. Rows
are read and patched one at a time (`gameright doc tunable
get/set/add`), and the same key with two different Live
values anywhere in `design/tunables*.md` is drift the
checker fails.

Split by domain (`design/tunables-<domain>.md`) only when
this file grows past comfortable reading, or a domain's
numbers get their own jobs — not before.

| Key | Live |
| --- | --- |""",
    )
    files["design/refs/README.md"] = """# Task references

Status: index
Read when: a task needs an image or file a session must look at

Reference material for a task — screenshots, images, captured
output — lives at `design/refs/<task-id>/`, one folder per
task, named for the task it serves. A reference is linked or
named from its task file, with a caption saying what it shows
and what to compare against.

Refs are exempt from routing (`design/routes.yaml` says so)
and from the doc checks: they are evidence, not design. When
the task finishes, delete its refs folder with it — a refs
folder whose task is gone is litter.
"""
    files["state/benchmarks/README.md"] = """# Benchmarks

Status: index
Read when: recording a measurement, or comparing one against an earlier record

Measured records live here, one file per measured subject
(`state/benchmarks/<subject>.md`). A record states what was
measured and carries its provenance: the date, the machine,
the commit, the version, the environment, and the method.

Measurements and thresholds are different things and live in
different places: a record says what was measured; a budget
or threshold it is judged against lives in
`design/tunables.md`. Compare records only within one
machine — numbers from different machines are different
measurements, not a trend.

There are no records yet; the first measurement earns the
first file.
"""
    return files


def _core_files(plan: _Plan) -> dict[str, str]:
    """The minimal core's authored files (the merge-managed
    AGENTS.md / README.md and the generator-owned surfaces are
    handled by their own paths in the run)."""
    files: dict[str, str] = {}
    files = _design_files(plan)
    files.update(_protocol_files(plan))
    files.update(_protocol_files_late(plan))
    return files


def _route_files(plan: _Plan) -> dict[str, str]:
    """The route family's files (issue #557, slice S2): one
    protocol file per declared route, rendered from the preset
    (or, for a custom route, its nearest preset with the
    substitutions stated); one human-side setup doc per agent
    profile — or, for a human profile (issue #950), its
    operator doc in operator voice; and a frame at each
    incorporation path a profile declares. All rendered from
    the declaration by routegen, in the starter's doc shapes —
    the declaration is the one source, so a re-render from the
    same declaration is the same files.

    A profile that declares a skills placement (issue #947)
    adds its placed skills to the set, rendered by skillplace
    from the bundled store: one SKILL.md per bundled skill
    serving the placement's route, in that agent's native
    form, under the profile's declared skills directory. A
    profile that declares a typed placement (issue #1003)
    adds its placed hooks, agents and mcp servers likewise,
    rendered by memberplace from the bundled typed stores,
    under the directory it declares for that type."""
    files: dict[str, str] = {}
    for route in plan.routes:
        riders = [p for p in plan.profiles if p.route == route.name]
        title, read_when, body = routegen.route_doc(route, riders)
        files[plan.route_file(route.name)] = _protocol_doc(title, read_when, body)
    for profile in plan.profiles:
        if profile.human:
            # A human profile renders an operator doc, not an
            # agent setup doc (issue #950): the setup doc is a
            # human setting up an agent, and here the human is
            # the operator.
            title, read_when, body = routegen.operator_doc(profile)
            files[plan.operator_file(profile.name)] = _protocol_doc(
                title, read_when, body
            )
        else:
            title, read_when, body = routegen.setup_doc(profile)
            files[f"protocol/agent-{profile.name}-setup.md"] = _protocol_doc(
                title, read_when, body
            )
        files.update(routegen.incorporation_files(profile))
    # The placements render under the run's effective
    # settings (issue #1439): a run that records a setting
    # re-renders the governed texts it places in the new
    # value's form, in the same act.
    files.update(
        skillplace.all_placements(
            plan.profiles,
            values={
                name: getattr(plan.posture, name)
                for name in scenarioprofile.SETTINGS
            },
        )
    )
    files.update(memberplace.all_member_placements(plan.profiles))
    return files
