from __future__ import annotations
from gameright.core.routedecl import Profile, Route, declared_routes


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
