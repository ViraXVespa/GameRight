"""Route generation: the text ``setup starter`` renders from a
tree's route declaration (issue #557, slice S2).

The model and the declaration's reader are agentroutes.py and
routedecl.py (slice S1): a route is a capability vector, three
presets (Local, Cloud, Web) ship protocol language, and a
project declares its routes and agent profiles under the boot
section of design/routes.yaml. This module is the rendering
half: the presets' protocol text in generic capability
language, the per-profile setup doc and incorporation frames,
the router table's rows (with the *Recognize* column the demo's
path table carries), and the boot declaration block the
starter writes into design/routes.yaml.

Two disciplines from the design:

- **Route-general text lives here, agent-specific facts never
  do.** The presets' language is written once, from the demo's
  three protocol families (design/grok-build.md, BOT.md,
  design/web-session.md) with the brand text replaced by the
  capabilities that produced it. A profile's facts — its boot
  specifics, its incorporation files, its permissions — ride
  its declaration, and the renderers below take them as data.
- **A custom route reuses its nearest preset's language,**
  with the differing capabilities substituted and the
  substitution stated on the generated file's face — the same
  account `gameright doc routes` gives of a classification.

The shipped example profiles (EXAMPLE_PROFILES) are the design's
worked example: Grok Build and Grok Bot, whose demo files are
the template this programme generalizes, OpenCode, whose
demo addendum (`.opencode/AGENTS.md`) is the addendum shape's
evidence, and Claude, the second of the two shapes the Local
route's own text names. They are data in the declaration's own shape, read
through the same reader a tree's declaration is read through —
never a default: a tree receives a profile's files only when
the profile is named (`--agent`) or declared.

A profile may declare `operator: human` (issue #950): the
profile is a person operating the tree by hand, and what it
renders is an operator doc (`protocol/operator-<name>.md`)
in operator voice — second person, commands as things the
operator runs — generated from the same declaration, beside
the agent forms and leaving them unchanged. The operator
bodies below are step-parallel to the presets' bodies: the
same steps, in the voice of the person doing them, with
the agent-only machinery (claims, session handoffs) stated
as not applying instead of carried silently.
"""
from __future__ import annotations

from gameright.core.agentroutes import (
    AXIS_NAMES,
    PRESET_BLURBS,
    classify,
    vector_text,
)
from gameright.core.routedecl import Profile, Route, declared_routes

# ---------------------------------------------------------------------------
# the shipped example profiles — worked-example data, in the
# declaration's shape (routedecl reads them through the same
# grammar a tree's own declaration is read through)
# ---------------------------------------------------------------------------

EXAMPLE_PROFILES: dict[str, dict] = {
    "grok-build": {
        "route": "local",
        "boot": (
            "The user's first message names the command to run, or "
            "says the gather already refined the packet; work starts "
            "from that message, in the worktree the user opened"
        ),
        "files": {
            ".grok/config.toml": (
                "Grok's project config: the MCP server declaration "
                "and the permission allowlist Grok loads when the "
                "folder is trusted"
            ),
        },
        "skills": {"dir": ".grok/skills"},
        "allow": [
            "the same-system work the task names",
            "running the project's own tools and checks",
        ],
        "ask": [
            "a design decision",
            "a new cross-system owner",
            "replacing a named live module",
        ],
    },
    "claude": {
        "route": "local",
        "boot": (
            "The user's first message names the command to run, or "
            "says the gather already refined the packet; work starts "
            "from that message, in the worktree the user opened"
        ),
        "files": {
            "CLAUDE.md": (
                "Claude Code's project instruction file: the frame "
                "points a Claude Code session at this tree's "
                "AGENTS.md router and carries the profile's facts"
            ),
        },
        "skills": {"dir": ".claude/skills"},
        "agents": {"dir": ".claude/agents"},
        "allow": [
            "the same-system work the task names",
            "running the project's own tools and checks",
        ],
        "ask": [
            "a design decision",
            "a new cross-system owner",
            "replacing a named live module",
        ],
    },
    "grok-bot": {
        "route": "cloud",
        "boot": (
            "Read protocol/refactorer.md, run the project's status "
            "command, then open one job file: one flow, one branch, "
            "one pull request, then stop and report"
        ),
        "skills": {"dir": ".agents/skills"},
        "allow": [
            "git add, git commit and git push on its own bot/* branches",
            "opening the one pull request its flow produces",
        ],
        "ask": [
            "pushing the main branch",
            "merging a pull request",
            "force-pushing",
            "deletes outside the job's cluster",
        ],
    },
    "human-operator": {
        "route": "local",
        "operator": "human",
        "boot": (
            "You open the tree in your own environment and run "
            "the command the work names — you are the operator; "
            "no agent session stands between you and the tools"
        ),
        "allow": [
            "the same-system work the task names",
            "running the project's own tools and checks",
        ],
        "ask": [
            "a design decision that is the owner's, not yours",
        ],
    },
    "opencode": {
        "route": "local",
        "boot": (
            "The user opens the project in OpenCode; the session "
            "starts from the user's first message"
        ),
        "skills": {"dir": ".opencode/skills"},
        "agents": {"dir": ".opencode/agents"},
        "addendum": (
            "When using write or edit tools, always write the "
            "complete file content: never omit any section, function "
            "or line, never use placeholders or summaries in place "
            "of content, and write a file too large for one response "
            "in complete sequential chunks rather than leaving "
            "incomplete content."
        ),
    },
}


def example_profile(name: str) -> Profile | None:
    """A shipped example profile by name, validated through the
    declaration reader — or None when the name is not one."""
    entry = EXAMPLE_PROFILES.get(name)
    if entry is None:
        return None
    _routes, profiles = declared_routes({"boot": {"profiles": {name: entry}}})
    return profiles[0]


def example_names() -> list[str]:
    return sorted(EXAMPLE_PROFILES)


# ---------------------------------------------------------------------------
# the router table: the Recognize column, restored from the demo's
# path table — a capability test per row, so an agent that does
# not know its route's name can still find its row
# ---------------------------------------------------------------------------

_RECOGNIZE_BY_CODE = {
    "write": "You can write the checkout where you run",
    "propose": "You can branch and open pull requests, but cannot land them yourself",
    "emit": "You cannot write the repo — you hand over artefacts for someone else to apply",
    "none": "You cannot change the repo at all — you hand over judgement and text",
}


def recognize_text(vector: dict[str, str]) -> str:
    """The Recognize cell for a vector: the capability test the
    demo's table keys on — what the agent can do to the repo."""
    return _RECOGNIZE_BY_CODE[vector["code"]]


def route_row(route: Route) -> str:
    """One AGENTS.md router row for a declared route."""
    label = route.name.capitalize() if route.preset else route.name
    return (
        f"| A {label} agent | {recognize_text(route.vector)} | "
        f"`protocol/route-{route.name}.md` |"
    )


def profile_row(profile: Profile, route_files: set[str]) -> str:
    """One AGENTS.md router row for a declared profile: its route
    file first (when the route is declared), then its setup doc.
    A human profile's row names the human and starts from the
    operator doc instead (issue #950): the row is the one place
    the router speaks to the operator directly."""
    starts = []
    if profile.route and f"protocol/route-{profile.route}.md" in route_files:
        starts.append(f"`protocol/route-{profile.route}.md`")
    label = profile.route.capitalize() if profile.route else "custom vector"
    if profile.human:
        starts.append(f"`protocol/operator-{profile.name}.md`")
        return (
            f"| You, the human operator ({profile.name}, {label}) | "
            "You are working this tree by hand — no agent session "
            f"stands between you and its tools | {' then '.join(starts)} |"
        )
    starts.append(f"`protocol/agent-{profile.name}-setup.md`")
    return (
        f"| The {profile.name} agent ({label}) | It is set up as "
        f"{profile.name} by its human | {' then '.join(starts)} |"
    )


# ---------------------------------------------------------------------------
# the presets' protocol language — written once, in generic
# capability language, from the demo's three families
# ---------------------------------------------------------------------------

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
`protocol/refactorer.md` — size and clutter work runs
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

# What one capability value means for the protocol, stated as a
# substitution: a custom route's file carries the line for each
# axis on which it differs from the preset whose language it
# reuses, and the line governs over the preset text it replaces.
_AXIS_NOTES = {
    ("reach", "local"): "Reach is local: it runs in the user's own environment, with the user's credentials — the machine is the user's, and its state persists.",
    ("reach", "hosted"): "Reach is hosted: it runs in a provider workspace, not on the user's machine — nothing on the user's machine is reachable except through the workspace's own access.",
    ("reach", "none"): "Reach is none: it has no environment at all — nothing runs where it sits, and everything it produces is handed to a host.",
    ("code", "write"): "Code access is write: it edits the checkout directly, so branch discipline is its own to keep.",
    ("code", "propose"): "Code access is propose: it produces branches and pull requests it cannot land itself — a human or another agent merges.",
    ("code", "emit"): "Code access is emit: it produces artefacts — file bodies, scripts — that a human or another agent applies; it never touches the tree itself.",
    ("code", "none"): "Code access is none: it cannot produce changes at all — its output is judgement and text for others to act on.",
    ("execution", "full"): "Execution is full: it runs the project's tools and checks itself, and its reports rest on output it saw.",
    ("execution", "host-mediated"): "Execution is host-mediated: a human or host runs what it emits and pastes the results back — a pasted result is gates pass, not proved.",
    ("execution", "none"): "Execution is none: it runs nothing, and nothing it reports was produced by running anything — its claims rest on reading alone.",
    ("persistence", "workspace"): "Persistence is workspace: a durable checkout or disk survives between its sessions — the records kept there are its memory.",
    ("persistence", "session"): "Persistence is session: only the conversation survives — anything that must outlive it goes into an artefact someone saves.",
}


def route_doc(route: Route, riders: list[Profile]) -> tuple[str, str, str]:
    """(title, read_when, body) for protocol/route-<name>.md.

    A preset renders its own language. A custom route renders
    its nearest preset's language behind a head block that
    states the vector, the preset it reuses, and the
    substitution for every differing capability — the file
    says on its face that it is borrowed language, and where
    a substitution changes what the agent may do, the
    substitution governs."""
    if route.preset:
        title = f"Route: {route.preset.capitalize()}"
        read_when = _PRESET_READ_WHEN[route.preset]
        body = _PRESET_BODIES[route.preset]
    else:
        _exact, nearest = classify(route.vector)
        base_name, differing = nearest[0]
        subs = "\n".join(
            f"- {_AXIS_NOTES[(axis, route.vector[axis])]}" for axis in differing
        )
        head = (
            f"This route is a custom vector: {vector_text(route.vector)}. "
            f"No preset matches it exactly; its nearest preset is "
            f"{base_name.capitalize()}, and this file reuses that preset's "
            "language with the differing capabilities substituted. The "
            "substitutions are stated here, and where one changes what "
            "the agent may do, the substitution governs over the preset "
            "text below.\n\n"
            "## The substitutions\n\n"
            f"{subs}\n\n"
            "---\n\n"
            f"The {base_name.capitalize()} preset's language follows."
        )
        title = f"Route: {route.name}"
        read_when = (
            f"acting as a {route.name} agent — a custom route "
            f"({vector_text(route.vector)})"
        )
        body = head + "\n\n" + _PRESET_BODIES[base_name]
    if riders:
        names = ", ".join(f"`{p.name}`" for p in riders)
        body += (
            "\n\n## Profiles on this route\n\n"
            f"Declared profiles riding this route: {names}. A "
            "profile adds its own facts to this protocol — its "
            "boot specifics, incorporation files and permissions "
            "stand in its setup doc "
            f"(`protocol/agent-<name>-setup.md`) — and never "
            "restates this file."
        )
        humans = [p for p in riders if p.human]
        if humans:
            names = ", ".join(f"`{p.name}`" for p in humans)
            body += (
                f" The human operator profile(s) {names} ride "
                "this route too: their facts stand in their "
                "operator doc "
                "(`protocol/operator-<name>.md`), which renders "
                "this protocol's steps in operator voice."
            )
    return title, read_when, body


def route_covers(route: Route) -> str:
    """The protocol index's Covers line for a route file."""
    if route.preset:
        return {
            "local": "The Local route's protocol: boot, worktree and branch discipline, prove and finish for an agent in the user's own environment",
            "cloud": "The Cloud route's protocol: one job, one branch, one pull request — and the chartered maintenance role the route carries",
            "web": "The Web route's protocol: the startup read set, emit-and-paste-back, ask-don't-assume, for an agent with no repo access",
        }[route.preset]
    return (
        f"The {route.name} route's protocol: a custom vector's file — "
        "the nearest preset's language with the differing capabilities "
        "substituted, stated on its face"
    )


# ---------------------------------------------------------------------------
# the operator doc — a human profile's own file (issue #950):
# the route's steps in operator voice, generated from the same
# declaration. The bodies are step-parallel to the presets'
# bodies above: the same steps, in the voice of the person
# doing them — second person, commands as things the operator
# runs, and the agent-only machinery stated as not applying.
# ---------------------------------------------------------------------------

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
maintenance role: `protocol/refactorer.md`. The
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


def operator_doc(profile: Profile) -> tuple[str, str, str]:
    """(title, read_when, body) for protocol/operator-<name>.md,
    rendered from a human profile's declaration (issue #950).

    The body is the operator-voice form of the profile's
    route: a preset route renders its own operator language;
    a custom route (declared, or the profile's own vector)
    reuses its nearest preset's operator language behind the
    same substitution head the agent form carries. The
    profile's declared facts follow, in operator voice —
    boot as the start you run, allow as what you may do,
    ask as the calls that stay the owner's."""
    if profile.route and profile.route in _OPERATOR_BODIES:
        base_name = profile.route
        head = ""
    else:
        _exact, nearest = classify(profile.vector)
        base_name, differing = nearest[0]
        subs = "\n".join(
            f"- {_AXIS_NOTES[(axis, profile.vector[axis])]}"
            for axis in differing
        )
        route_name = profile.route or "its own capability vector"
        head = (
            f"Your route is a custom vector: "
            f"{vector_text(profile.vector)} (declared as "
            f"{route_name}). No preset matches it exactly; its "
            f"nearest preset is {base_name.capitalize()}, and "
            "this file reuses that preset's operator language "
            "with the differing capabilities substituted. The "
            "substitutions are stated here, and where one "
            "changes what you may do, the substitution governs "
            "over the preset text below.\n\n"
            "## The substitutions\n\n"
            f"{subs}\n\n"
            "---\n\n"
            f"The {base_name.capitalize()} preset's operator "
            "language follows.\n\n"
        )
    lines = [head + _OPERATOR_BODIES[base_name]]
    if profile.boot:
        lines += [
            "", "## Your start", "",
            "Your session starts from this (or the command it "
            "names) — you run it yourself:",
            "",
            f"> {profile.boot}",
        ]
    if profile.files:
        lines += [
            "", "## Files that stand for you", "",
            "The starter laid a frame at each of these paths, "
            "from this profile's declaration; the marked owner "
            "section of each frame is where the body in that "
            "file's own format goes:",
            "",
        ]
        lines += [f"- `{path}` — {what}" for path, what in profile.files]
    if profile.allow:
        lines += ["", "## What you may do without asking", ""]
        lines += [f"- {item}" for item in profile.allow]
    if profile.ask:
        lines += [
            "", "## What is not yours to decide alone", "",
            "These stay the owner's calls — ask first, even "
            "when nothing would stop you proceeding:",
            "",
        ]
        lines += [f"- {item}" for item in profile.ask]
    return (
        f"Operating as {profile.name}",
        f"working this tree by hand as the {profile.name} operator",
        "\n".join(lines),
    )


def operator_covers(profile: Profile) -> str:
    """The protocol index's Covers line for an operator doc."""
    rides = (
        f"the {profile.route} route's" if profile.route
        else "its own capability vector's"
    )
    return (
        f"Operating as the {profile.name} human operator: "
        f"{rides} steps in operator voice — what you run, "
        "what you may do, and what does not apply to a person "
        "working by hand"
    )


# ---------------------------------------------------------------------------
# the human-side setup doc — the GROK-BOT.md face: what to set up,
# what the agent may do, and the first message that starts it
# ---------------------------------------------------------------------------


def setup_doc(profile: Profile) -> tuple[str, str, str]:
    """(title, read_when, body) for protocol/agent-<name>-setup.md,
    rendered from the profile's declared facts. Product-specific
    setup steps are the owner's to record — the starter's frames
    carry prompts, never invented product content — so the doc
    states what the setup must produce from the facts, and leaves
    the product's own click-path as a marked prompt."""
    if profile.route and profile.route in PRESET_BLURBS:
        route_line = (
            f"the {profile.route.capitalize()} route — it "
            f"{PRESET_BLURBS[profile.route]}"
        )
    elif profile.route:
        route_line = (
            f"the {profile.route} route "
            f"({vector_text(profile.vector)})"
        )
    else:
        route_line = (
            f"its own capability vector ({vector_text(profile.vector)})"
        )
    lines = [
        f"Human setup for the {profile.name} agent. The agent reads "
        f"its route file and its charter or job source, not this "
        "file: this is the human's half — what to set up, what the "
        "agent may do, and the first message that starts it.",
        "",
        "## The agent",
        "",
        f"`{profile.name}` works on {route_line}. Its protocol is "
        "its route's file; this doc carries only the facts that "
        "are this agent's own.",
        "",
        "## Set up",
        "",
        "<The product's own setup steps — install, sign-in, the "
        "connectors and permissions screens — recorded here by "
        "the owner. The setup is complete when it has produced "
        "exactly the facts below: the incorporation files in "
        "place, the permissions set as declared, and the first "
        "message ready to send.>",
    ]
    if profile.files:
        lines += ["", "## Incorporation files", ""]
        lines.append(
            "The starter laid a frame at each of these paths, from "
            "this profile's declaration; the marked owner section "
            "of each frame is where the agent-specific body goes, "
            "in the file's own format:"
        )
        lines.append("")
        for path, what in profile.files:
            lines.append(f"- `{path}` — {what}")
    if profile.skills is not None:
        taken = profile.skills.route or profile.route
        forms_line = (
            f"the {taken} route's forms (a skill's variant for "
            "that route where one stands, else its base form)"
            if taken
            else "the base forms"
        )
        lines += ["", "## Placed skills", ""]
        lines.append(
            "The starter also laid GameRight's bundled skills "
            f"under `{profile.skills.dir}/` — one folder per "
            "skill, each holding a `SKILL.md` in this agent's "
            f"native form, taking {forms_line}. They are "
            "generated from the bundled store (the text of "
            "record is the bundled skill — "
            "`gameright doc skills <name>` prints it), never "
            "edited by hand: a bundled skill that advances is "
            "re-laid by re-running `gameright setup starter "
            "--force`, and `gameright setup starter --check` "
            "reads the placements against the store and names "
            "a stale one as drift."
        )
    if profile.allow:
        lines += ["", "## What it may do without asking", ""]
        lines += [f"- {item}" for item in profile.allow]
    if profile.ask:
        lines += ["", "## What it must ask for first", ""]
        lines += [f"- {item}" for item in profile.ask]
    if profile.boot:
        lines += [
            "", "## The first message", "",
            "The session starts from this message (or the command "
            "it names):",
            "",
            f"> {profile.boot}",
        ]
    return (
        f"Set up {profile.name}",
        f"setting up the {profile.name} agent, or changing what it may do",
        "\n".join(lines),
    )


# ---------------------------------------------------------------------------
# incorporation files: a frame at each path a profile declares —
# the declared facts, and a marked owner section for the
# agent-specific body the harness cannot know
# ---------------------------------------------------------------------------

_COMMENT_PREFIX = {
    ".toml": "# ", ".yaml": "# ", ".yml": "# ", ".py": "# ",
    ".sh": "# ", ".js": "// ", ".ts": "// ",
}


def _suffix(path: str) -> str:
    return "." + path.rsplit(".", 1)[-1] if "." in path else ""


def incorporation_text(profile: Profile, path: str, what: str) -> str:
    """The frame the starter writes at one declared incorporation
    path. A frame, not a finished config: the profile's declared
    facts stand in it, and the agent-specific body — the server
    declarations, hooks and settings in the file's own format —
    is the owner's marked section, the way every starter
    template carries prompts instead of invented content."""
    # A human profile's frames speak of the operator, not an
    # agent (issue #950); the claim-of-origin sentences above
    # the changed lines stay byte-identical in both voices —
    # the drift check's frame recognition reads them.
    specific = "operator-specific" if profile.human else "agent-specific"
    if _suffix(path) == ".md":
        lines = [
            f"# {what}",
            "",
            f"The {profile.name} profile's incorporation file, laid "
            "down by `gameright setup starter` from the profile "
            "declared in `design/routes.yaml` (boot.profiles). "
            "This file is a frame: the facts the profile declares "
            "stand below, and the marked owner section is where "
            f"the {specific} body goes.",
            "",
            "## The profile's facts",
            "",
        ]
        lines += _fact_lines(profile)
        lines += [
            "",
            f"## Owner section — the {specific} body",
            "",
            "<The content this file exists to carry, in the form "
            "its reader expects — written by the project, kept "
            "true by hand from here.>",
            "",
        ]
        return "\n".join(lines)
    prefix = _COMMENT_PREFIX.get(_suffix(path), "")
    lines = [
        f"{prefix}Laid down by `gameright setup starter` from the "
        f"{profile.name} profile declared in design/routes.yaml",
        f"{prefix}(boot.profiles). This file is a frame, not a "
        "finished config: the facts the profile declares stand",
        f"{prefix}below; the marked owner section is where the "
        f"{specific} body goes, in this file's own format.",
        prefix.rstrip(),
        f"{prefix}What this file is: {what}",
        prefix.rstrip(),
    ]
    facts = _fact_lines(profile)
    if facts:
        lines.append(f"{prefix}The profile's facts this file carries:")
        lines += [f"{prefix}  {line}" for line in facts]
        lines.append(prefix.rstrip())
    if profile.human:
        tail = [
            f"{prefix}<the config itself, in this file's own format — "
            "the server declarations, hooks and settings your",
            f"{prefix}tooling reads. The facts above are what it must "
            "encode.>",
        ]
    else:
        tail = [
            f"{prefix}<the config itself, in this file's own format — "
            "the server declarations, hooks and settings the agent's",
            f"{prefix}tooling reads. The facts above are what it must "
            "encode.>",
        ]
    lines += [
        f"{prefix}--- owner section: the {specific} body ---",
        *tail,
        "",
    ]
    return "\n".join(lines)


def _fact_lines(profile: Profile) -> list[str]:
    facts = []
    if profile.boot:
        facts.append(f"- Boot: {profile.boot}")
    if profile.allow:
        facts.append(
            "- May do without asking: " + "; ".join(profile.allow)
        )
    if profile.ask:
        facts.append("- Must ask first: " + "; ".join(profile.ask))
    return facts


def incorporation_files(profile: Profile) -> dict[str, str]:
    """Every incorporation file a profile declares, rendered."""
    return {
        path: incorporation_text(profile, path, what)
        for path, what in profile.files
    }


# ---------------------------------------------------------------------------
# the boot declaration block: routes and profiles as the starter
# writes them into design/routes.yaml — the subset shape
# routedecl reads back, so what is written is what is declared
# ---------------------------------------------------------------------------


def _yaml_scalar_out(value: str) -> str:
    """A scalar as the subset writer emits it: bare unless the
    parser would mishandle it (a leading bracket, brace, quote
    or comment mark, or an empty string), when it is quoted."""
    if value and not value.startswith(("[", "{", "#", '"', "'")):
        return value
    return '"' + value.replace('"', "'") + '"'


def boot_decl_lines(routes: list[Route], profiles: list[Profile]) -> list[str]:
    """The `routes:` / `profiles:` lines for the boot section, at
    boot's indent. A preset is an empty entry; a custom route is
    its four values; a profile is its route (or its four values)
    plus its declared facts, in declaration order."""
    lines: list[str] = []
    if routes:
        lines.append("  routes:")
        for route in routes:
            lines.append(f"    {route.name}:")
            if not route.preset:
                for axis in AXIS_NAMES:
                    lines.append(f"      {axis}: {route.vector[axis]}")
    if profiles:
        lines.append("  profiles:")
        for profile in profiles:
            lines.append(f"    {profile.name}:")
            if profile.route:
                lines.append(f"      route: {profile.route}")
            else:
                for axis in AXIS_NAMES:
                    lines.append(f"      {axis}: {profile.vector[axis]}")
            if profile.human:
                # Only the human value is written: agent is the
                # default, and writing it would drift every
                # standing declaration (issue #950).
                lines.append("      operator: human")
            if profile.boot:
                lines.append(f"      boot: {_yaml_scalar_out(profile.boot)}")
            if profile.files:
                lines.append("      files:")
                for path, what in profile.files:
                    lines.append(f"        {path}: {_yaml_scalar_out(what)}")
            if profile.skills is not None:
                lines.append("      skills:")
                lines.append(f"        dir: {profile.skills.dir}")
                lines.append(f"        form: {profile.skills.form}")
                if profile.skills.route is not None:
                    lines.append(f"        route: {profile.skills.route}")
            for key, items in (("allow", profile.allow), ("ask", profile.ask)):
                if items:
                    lines.append(f"      {key}:")
                    for item in items:
                        lines.append(f"        - {_yaml_scalar_out(item)}")
            if profile.addendum:
                lines.append(
                    f"      addendum: {_yaml_scalar_out(profile.addendum)}"
                )
    return lines
