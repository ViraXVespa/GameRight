from __future__ import annotations
from gameright.core.agentroutes import (
    AXIS_NAMES,
    PRESET_BLURBS,
    classify,
    vector_text,
)
from gameright.core.routedecl import Profile, Route, declared_routes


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


_COMMENT_PREFIX = {
    ".toml": "# ", ".yaml": "# ", ".yml": "# ", ".py": "# ",
    ".sh": "# ", ".js": "// ", ".ts": "// ",
}


def _suffix(path: str) -> str:
    return "." + path.rsplit(".", 1)[-1] if "." in path else ""
