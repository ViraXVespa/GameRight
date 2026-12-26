from __future__ import annotations
from gameright.core.agentroutes import (
    AXIS_NAMES,
    PRESET_BLURBS,
    classify,
    vector_text,
)
from gameright.core.routedecl import Profile, Route, declared_routes
from .axis_notes import _AXIS_NOTES
from .local_operator_body import _OPERATOR_BODIES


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
