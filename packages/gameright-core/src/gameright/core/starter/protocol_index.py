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


def _changelog_readme() -> str:
    """changelog/README.md as the starter lays it down: the
    scheme's local record (docs/adopting.md step 3) — the entry
    scheme and the version anchor, in the folder a reader of
    `changelog/` opens first. Create-once: the anchor moves at
    the project's own releases, by the project's own hand, so
    the text tells the adopter how the anchor is picked up and
    that keeping the record true is theirs."""
    return f"""# Changelog

This repo's release record, kept on GameRight's changelog
scheme. The tooling is `gameright doc changelog`; the full
mechanics spec is GameRight's own `changelog/README.md`.
This file is the scheme as this repo runs it — the local
record a reader of this folder finds first. Nothing reads
it: the commands work from the folder and `CHANGELOG.md`
alone, so this record is for the humans and agents who open
the folder.

## The scheme

- Every change lands as one entry file in
  `changelog/unreleased/`, named for the version it will
  release as (`<version>-<slug>.md`), carrying three header
  lines — `bump:` (the compatibility the change declares:
  `major` breaking, `minor` additive, `patch` a fix),
  `ship:` (whether the change affects the project's
  consumers), and `kind:` (its Keep a Changelog category —
  added, changed, deprecated, removed, fixed, or security,
  the group its summary stands under when a release assembles
  it) — a blank line, and a plain-words summary of the change.
- A release assembles the pending entries into
  `CHANGELOG.md` as one new version section, under the
  version the releaser names
  (`gameright doc changelog assemble --version M.m.p`),
  stamps the version
  files it discovers, and deletes the entry files.

## The version anchor

This project's version line starts at **{STARTING_VERSION}**
— the anchor the line starts from. The base the suggestion
reads stands in the newest version heading in
`CHANGELOG.md`, or, while the changelog has no version
heading yet, in the largest `v*` tag. This tree was laid
down before its first release, so the anchor is picked up
like this: give the tree its `CHANGELOG.md` (a title line is
enough — the first assembled section is appended to it), tag
the tree `v{STARTING_VERSION}` when the first release is
cut, and let the first entry carry `reset: {STARTING_VERSION}`
— the releaser then names exactly {STARTING_VERSION} at the
first assembly (`doc changelog assemble --version
{STARTING_VERSION}`), the entry's declaration agreeing with
the name, and every later release is named the same way,
against the newest heading the last one left. An entry's header is its first lines, one
declaration per line, then a blank line and the summary;
the first entry's header reads:

```
bump: patch
ship: yes
kind: added
reset: {STARTING_VERSION}
```

The anchor moves only when the line restarts. A restart is
declared by a `reset:` entry; when one is declared, update
this record in the same change, so the record and the line
never disagree. This file is create-once: the starter wrote
it at lay-down and never compares or replaces it — keeping
it true is the project's, like the record it describes.
"""
