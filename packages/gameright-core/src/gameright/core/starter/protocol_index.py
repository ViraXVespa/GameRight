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
from .constants import PHASES, STARTING_VERSION, _title
from .plan import _Plan
from .classification_rows import _classification_rows
from .indexes import _standing_covers


def _protocol_index(plan: _Plan) -> str:
    """protocol/README.md in the prescribed shape: intro naming
    the root AGENTS.md as the entry point, the Doc | Covers |
    Status table (the root file's row included), the status
    key, and the classification map."""
    rows = [
        ("AGENTS.md", "The root router: actor paths, the boot set, the need-to-file table", "open"),
        ("protocol/agent-protocol.md", "The core working law: authority, scope, open questions, honest reporting", "open"),
        ("protocol/work-cycle.md", "The work cycle and the context-break rule", "open"),
        ("protocol/slice-cycle/1-understand.md", "The work cycle: 1. Understand (Gather)", "open"),
        ("protocol/slice-cycle/2-prepare-and-implement.md", "The work cycle: 2. Prepare and implement", "open"),
        ("protocol/slice-cycle/context-breaks.md", "The work cycle: context breaks", "open"),
        ("protocol/slice-cycle/permissions-and-questions.md", "The work cycle: permissions and questions", "open"),
        ("protocol/slice-cycle/3-verify.md", "The work cycle: 3. Verify", "open"),
        ("protocol/slice-cycle/4-finish.md", "The work cycle: 4. Finish", "open"),
        ("protocol/handoff.md", "Survey, handoff and resume: the required fields", "open"),
        ("protocol/pc-offload.md", "The local tool workflow: bounded reads, summaries, the staged script runner", "open"),
        ("protocol/surface-local.md", "The Local / Build surface path", "open"),
        ("protocol/surface-cloud.md", "The Cloud / Bot surface path", "open"),
        ("protocol/surface-web.md", "The Web surface path", "open"),
        ("protocol/web-phases.md", "The Web phases", "open"),
        ("protocol/prove.md", "The proof standard: the cheapest check that can falsify the claim", "open"),
        ("protocol/tools.md", "The tool facade: jobs, starting tools, ownership", "open"),
        ("protocol/doc-library.md", "Scripted document edits: the editors, idempotence, refusal before write", "open"),
        ("protocol/release.md", "The release procedure, on GameRight's changelog scheme", "open"),
    ]
    if plan.cloud:
        rows.append(("protocol/refactorer.md", "The Refactorer constitution: the Cloud route's maintenance charter — the chartered cutter role, its job table of goal statements, and the per-job report format", "open"))
    for route in plan.routes:
        rows.append((plan.route_file(route.name), routegen.route_covers(route), "open"))
    for profile in plan.profiles:
        if profile.human:
            rows.append((plan.operator_file(profile.name), routegen.operator_covers(profile), "open"))
        else:
            rows.append((f"protocol/agent-{profile.name}-setup.md", f"Setting up the {profile.name} agent: its incorporation files, permissions and first message — the human's half of the profile", "open"))
    for rel in plan.standing:
        rows.append((rel, _standing_covers(rel), "open"))
    if plan.has("graph"):
        rows.append(("protocol/load-graph.md", "The human sketch of the routing graph and its citation rules", "open"))
    for surface in plan.surfaces:
        if plan.has("sessions"):
            rows.append((plan.session_file(surface), f"The {surface} surface's entry: its boot set and write mechanics", "open"))
            if plan.has("phases"):
                for phase in PHASES:
                    rows.append((f"protocol/session-{surface}-{phase}.md", f"The {surface} surface's {phase} phase", "open"))
    if plan.has("worker"):
        rows.append(("protocol/worker.md", "The restricted worker's constitution: mandate, read set, pass", "open"))
        rows.append(("protocol/worker-jobs/README.md", "The worker job charters and their shape", "open"))
    for name in plan.languages:
        rows.append((f"protocol/language-{name}.md", f"The {_title(name)} language law: types, style, warnings", "open"))
    if plan.has("refactor"):
        rows.append(("protocol/refactor.md", "The split-and-move recipe for code and docs", "open"))
    for area in plan.tool_areas:
        rows.append((f"protocol/tools-{area}.md", f"The {_title(area)} tool catalogue", "open"))
    for name in plan.machines:
        rows.append((f"protocol/machine-{name}.md", f"Working on {_title(name)}: inventory, read summaries, write safely", "open"))
    if plan.has("media"):
        rows.append(("protocol/media-generation.md", "Isolation and review gates for generated media", "open"))
    if plan.has("coverage"):
        rows.append(("protocol/coverage.md", "The phase/acceptance checklist", "open"))
    if plan.has("freeze"):
        rows.append(("protocol/freeze.md", "Governance for a frozen or maintenance-only tree", "open"))
    if plan.has("automation"):
        rows.append(("protocol/automation.md", "Scheduled jobs and local-model automation: charters and failure reporting", "open"))
    if plan.has("skills"):
        rows.append(("protocol/skills.md", "How role workflows are packaged as reusable skills", "open"))
    table = "\n".join(f"| {doc} | {covers} | {status} |" for doc, covers, status in rows)
    classes = "\n".join(
        f"| {file} | {kind} | {kept} |" for file, kind, kept in _classification_rows(plan)
    )
    return f"""# Agent protocol

The index of `protocol/`: how agents work in and around this
repo — operating procedures, machine protocols, checklists,
standing working rules. The entry point is the root
`AGENTS.md`; this folder is where protocol detail grows, by
decisions, not by drift. What the project *is* lives in
`design/`; the two never mix in one file.

## Status key

A protocol doc's Status line carries its *lifecycle*, one of
a closed set: `settled` (decided and in force), `in build`
(decided, being built), `open` (questions still the owner's
to answer). A doc's *kind* — procedure, checklist, standing
rule — is a separate axis, stated in its Covers line here;
which folder a doc lives in is decided by what it governs,
never by either axis. The vocabulary is declared here and in
`design/README.md` and nowhere else.

| Doc | Covers | Status |
|---|---|---|
{table}

## What is authored, generated, tool-maintained, create-once, CI-derived

Every file the starter laid down, classified — so nobody
hand-edits a generated file or waits for a tool to maintain
an authored one:

| File | Class | Kept by |
|---|---|---|
{classes}

The starter (`gameright setup starter`) laid this system
down; everything in it is the project's to edit from here.
"""
