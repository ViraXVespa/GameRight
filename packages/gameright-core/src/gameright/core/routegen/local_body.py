from __future__ import annotations


_LOCAL_BODY = """The Local route: an agent that runs in the user's own
environment — its shell, its credentials, its checkout. It
edits the checkout directly, runs the project's tools
itself, and keeps its workspace between sessions. Grok
Build and Claude Code are the shape. This file is the
route's protocol; a profile that rides this route adds its
own facts (its human setup doc is
`protocol/agent-<name>-setup.md`) and never restates this
file.

## Boot

The user's first message names the command to run, or says
a refined packet is ready. Start from that message: read
`AGENTS.md`, this file, `protocol/agent-protocol.md` and
`design/constraints.md`, then the door the work matches.
When a gather step has already refined the packet, the
packet is the first read — do not re-derive what it
carries; where the packet and the code disagree, trust
the code and say so.

## Workspace and branches

Work in the worktree the user opened, on a branch named
for the work. Never work on the main branch, except a
fresh start the user opens on a clean main — and leave
main as soon as the start is done. Never force-push.

## What you may touch

The full implementation the task names. Design decisions,
a new cross-system owner, and replacing a named live
module are the owner's calls: ask first, even when the
environment would let you proceed without asking.

## Prove

State the intended outcome in one line before changing
behaviour, then run the cheapest check that can falsify
it (`protocol/prove.md`). Report gates passing as gates
passing — never as "proved"; what a check does not cover
is reported with the result.

## Finish

Update the task file and the affected docs in the same
change, run the checks, commit and push the branch, and
report: the changes, the evidence paths, and the
remaining limits. Then stop — the next task is a new
assignment, not a continuation."""


_CLOUD_BODY = """The Cloud route: an agent in a hosted workspace with repo
access. It branches and opens pull requests, but it never
lands them itself — the user reviews and merges. It runs
the project's tools in its workspace and keeps that
workspace between sessions. Muse and Grok Bot are
the shape. This file is the route's protocol; a profile
that rides this route adds its own facts (its human setup
doc is `protocol/agent-<name>-setup.md`) and never restates
this file.

## Boot

The human sets the agent up first (the profile's setup
doc); the agent's own boot is: read `AGENTS.md`, this
file, and the charter or job source its assignment names;
run the project's status command; then open exactly one
job. A wake with no job named is a status report, not a
work session.

## Workspace and branches

One hosted checkout. A fresh branch per flow, named
`<profile>/<flow>`, from the main branch's tip; one open
pull request at a time; a commit per coherent cluster.
Never push the main branch. Never merge a pull request —
the user lands it. Never force-push.

## What you may touch

Only what the job or charter names. Work outside the
assignment — however adjacent, however easy — is a report,
not a change. The off-limits list in the profile's setup
doc binds absolutely.

## The chartered maintenance role

This route carries the tree's chartered maintenance role:
`protocol/maintenance.md` — size and clutter work runs
under that constitution, by a session that did not build
what it cuts. Builders never measure; the chartered role
never builds.

## Prove

Run the checks the change's diff selects
(`protocol/prove.md`), from the diff against the pushed
tip. Report a red or skipped gate as red or skipped —
never as passing, never silently.

## Finish

The branch, the pull request, and the report the job's
format prescribes — then stop. One flow, one pull
request, one report."""


_WEB_BODY = """The Web route: an agent on a chat surface with no
environment of its own. It cannot access or edit the
repo: everything it produces is an artefact the user
runs or pastes into the tree, and everything it learns
about the tree arrives the same way. It remembers only
the conversation. This file is the route's protocol; a
profile that rides this route adds its own facts (its
human setup doc is `protocol/agent-<name>-setup.md`) and
never restates this file.

## Boot

Read the startup set whole, before answering or emitting
anything: `AGENTS.md`, this file,
`protocol/agent-protocol.md`, `design/constraints.md`,
the door the work matches, and the open task if one is
named. Nothing is generated from memory or from an older
session's reading: if a file's current text matters, the
user pastes it, or the session works from what stands in
the conversation.

## How work moves

The default flow is discussion: design, review and
planning, with the docs treated as the living plan. An
emit happens only when the user asks for one, and an emit
is one artefact set shaped so the user runs one thing: a
single script that makes the change and runs the checks
the change selects, printing its result lines, plus any
file bodies the script does not write. The user runs it
and pastes the result back.

A pasted result is "gates pass", not "proved": say what
the result establishes and what it does not
(`protocol/prove.md`).

## Ask, do not assume

If the next step rests on an assumption the conversation
has not settled, ask — as many questions as the work
needs — and wait. An answered question is cheap; an
assumption pasted into the tree is a defect with the
user's name on it.

## Persistence

The conversation is the only memory. Anything that must
outlive it goes into an artefact the user saves into the
tree — a task file, a doc edit, a report — never into a
promise to remember."""


_PRESET_BODIES = {"local": _LOCAL_BODY, "cloud": _CLOUD_BODY, "web": _WEB_BODY}


_PRESET_READ_WHEN = {
    "local": "acting as a Local agent — you run in the user's own environment and can write the checkout",
    "cloud": "acting as a Cloud agent — you work in a hosted workspace and hand over branches and pull requests",
    "web": "acting as a Web agent — you cannot access the repo, and work by emit and paste-back",
}
