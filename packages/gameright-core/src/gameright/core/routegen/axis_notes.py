from __future__ import annotations
from gameright.core.agentroutes import (
    AXIS_NAMES,
    PRESET_BLURBS,
    classify,
    vector_text,
)
from gameright.core.routedecl import Profile, Route, declared_routes
from .local_body import _PRESET_BODIES, _PRESET_READ_WHEN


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
