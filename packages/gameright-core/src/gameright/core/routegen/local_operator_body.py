from __future__ import annotations


_LOCAL_OPERATOR_BODY = """You are the operator: a person working this tree by hand,
in your own environment — your shell, your credentials,
your checkout. You edit the checkout directly, run the
project's tools yourself, and the workspace is still here
when you come back. No agent session stands between you
and the work. This file is your protocol for work on the
Local route; the route's own file
(`protocol/route-local.md`) states the same steps for an
agent, and where the two disagree about who acts, this
file governs for you.

## Start

Start from the work in front of you: read `AGENTS.md`,
this file, `protocol/agent-protocol.md` and
`design/constraints.md`, then the door the work matches.
When a gather step has already refined a packet for the
work, the packet is your first read — do not re-derive
what it carries; where the packet and the code disagree,
trust the code and say so.

## Workspace and branches

Work in the worktree you opened, on a branch named for
the work. Never work on the main branch, except a fresh
start you open on a clean main — and leave main as soon
as the start is done. Never force-push.

## What you may touch

The full implementation the task names. Design decisions,
a new cross-system owner, and replacing a named live
module are the owner's calls: if that owner is not you,
ask first; if it is you, record the decision where the
tree keeps decisions before you proceed on it.

## Prove

State the intended outcome in one line before changing
behaviour, then run the cheapest check that can falsify
it (`protocol/prove.md`). Report gates passing as gates
passing — never as "proved"; what a check does not cover
is reported with the result.

## What does not apply to you

The agent machinery does not apply: no claims on work, no
session handoffs, no boot from another's message. You
start the work, you run it, you stop when it is done.

## Finish

Update the task file and the affected docs in the same
change, run the checks, commit and push the branch
yourself, and report: the changes, the evidence paths,
and the remaining limits."""


_CLOUD_OPERATOR_BODY = """You are the operator: a person working this tree through
a hosted workspace with repo access. You branch and open
pull requests yourself, but you never land them yourself
— a reviewer reviews and merges. You run the project's
tools in the workspace and the workspace is still here
when you come back. This file is your protocol for work
on the Cloud route; the route's own file
(`protocol/route-cloud.md`) states the same steps for an
agent, and where the two disagree about who acts, this
file governs for you.

## Start

Set the workspace up first (your profile's facts below
say what it must hold); then read `AGENTS.md`, this file,
and the charter or job source your work names; run the
project's status command; then open exactly one job. A
look with no job named is a status report, not a work
session — that discipline is yours to keep by hand.

## Workspace and branches

One hosted checkout. A fresh branch per flow, named for
the work, from the main branch's tip; one open pull
request at a time; a commit per coherent cluster. Never
push the main branch. Never merge a pull request — the
reviewer lands it. Never force-push.

## What you may touch

Only what the job or charter names. Work outside the
assignment — however adjacent, however easy — is a
report, not a change.

## The chartered maintenance role

Size and clutter work runs under the tree's chartered
maintenance role: `protocol/maintenance.md`. The
constitution binds whoever does the cutting, human or
agent — if you built it, you do not cut it.

## Prove

Run the checks the change's diff selects
(`protocol/prove.md`), from the diff against the pushed
tip. Report a red or skipped gate as red or skipped —
never as passing, never silently.

## What does not apply to you

The agent machinery does not apply: no claims on work, no
session handoffs. The one-job discipline above is a rule
you keep, not a session state a harness holds for you.

## Finish

The branch, the pull request, and the report the job's
format prescribes — then stop. One flow, one pull
request, one report."""


_WEB_OPERATOR_BODY = """You are the operator: a person working this tree through
a chat surface with no environment of its own. Nothing at
that surface can access or edit the repo: everything it
produces is an artefact you run or paste into the tree
yourself, and everything it learns about the tree arrives
the same way. It remembers only the conversation; you are
its hands. This file is your protocol for work on the Web
route; the route's own file (`protocol/route-web.md`)
states the same steps for an agent, and where the two
disagree about who acts, this file governs for you.

## Start

Have the startup set read whole, before anything is
emitted: `AGENTS.md`, this file,
`protocol/agent-protocol.md`, `design/constraints.md`,
the door the work matches, and the open task if one is
named. Nothing is generated from memory or from an older
session's reading: if a file's current text matters, you
paste it, or the work proceeds from what stands in the
conversation.

## How work moves

The default flow is discussion: design, review and
planning, with the docs treated as the living plan. An
emit happens only when you ask for one, and an emit is
one artefact set shaped so you run one thing: a single
script that makes the change and runs the checks the
change selects, printing its result lines, plus any file
bodies the script does not write. You run it and paste
the result back.

A pasted result is "gates pass", not "proved": say what
the result establishes and what it does not
(`protocol/prove.md`).

## Decide, do not assume

If the next step rests on an assumption the conversation
has not settled, settle it — ask, as many questions as
the work needs — before anything is emitted. An answered
question is cheap; an assumption pasted into the tree is
a defect with your name on it.

## Persistence

The conversation is the only memory at this surface.
Anything that must outlive it, you save into the tree
yourself — a task file, a doc edit, a report — never a
promise that the surface will remember.

## What does not apply to you

The agent machinery does not apply: no claims on work, no
session of your own to hand off. You are the persistence
and the execution this route lacks; the steps above are
how the two of you divide the work."""


_OPERATOR_BODIES = {
    "local": _LOCAL_OPERATOR_BODY,
    "cloud": _CLOUD_OPERATOR_BODY,
    "web": _WEB_OPERATOR_BODY,
}
