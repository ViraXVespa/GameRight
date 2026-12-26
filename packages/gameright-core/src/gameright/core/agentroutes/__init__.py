"""Agent routes: the capability model behind ``gameright doc routes``.

A route is a capability vector, not an agent's name (issue
#557). Four capabilities, each a small closed vocabulary:

- ``reach`` — where the agent runs relative to the user's
  machine: ``local`` (the user's own environment), ``hosted``
  (a provider workspace) or ``none`` (a chat surface with no
  environment at all).
- ``code`` — its code access: ``write`` (edits the checkout
  directly), ``propose`` (branches and pull requests it cannot
  land itself), ``emit`` (artefacts a human or another agent
  applies) or ``none``.
- ``execution`` — ``full`` (runs the project's tools itself),
  ``host-mediated`` (a human or host runs what it emits and
  pastes results back) or ``none``.
- ``persistence`` — ``workspace`` (a durable checkout between
  sessions) or ``session`` (the conversation only).

Three presets name the vectors the harness ships language
for — Local, Cloud and Web (see PRESETS). A project declares
its routes in ``design/routes.yaml``, under the boot section:
a preset by name (an empty entry), or a custom route as its
four values; an agent profile rides a route, or declares its
own vector. The declaration's reader is routedecl.py; the
model in prose is docs/routes.md.

This module is the model and the read itself: render a tree's
declared routes and profiles, and classify a described agent
against the presets — an exact match takes the preset; no
match is a custom vector, reported with its nearest preset.
"""
from __future__ import annotations

from gameright.core.found import _root, _routes_data

AXES: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("reach", ("local", "hosted", "none")),
    ("code", ("write", "propose", "emit", "none")),
    ("execution", ("full", "host-mediated", "none")),
    ("persistence", ("workspace", "session")),
)
AXIS_NAMES: tuple[str, ...] = tuple(axis for axis, _ in AXES)

PRESETS: dict[str, dict[str, str]] = {
    "local": {"reach": "local", "code": "write",
              "execution": "full", "persistence": "workspace"},
    "cloud": {"reach": "hosted", "code": "propose",
              "execution": "full", "persistence": "workspace"},
    "web": {"reach": "none", "code": "emit",
            "execution": "host-mediated", "persistence": "session"},
}

PRESET_BLURBS: dict[str, str] = {
    "local": "runs in your own environment, edits the checkout itself, "
             "runs the project's tools, and keeps its workspace between "
             "sessions (Grok Build, Claude Code)",
    "cloud": "runs in a hosted workspace with repo access — it branches "
             "and opens pull requests but does not land them itself "
             "(Muse, Grok Bot)",
    "web": "a chat surface with no environment of its own — it emits "
           "artefacts for a human or another agent to apply, and "
           "remembers only the conversation",
}


class RouteError(ValueError):
    """A route declaration or classification the model refuses."""


def vector_text(vector: dict[str, str]) -> str:
    """A vector as one plain-words line, axes in model order."""
    return ", ".join(f"{axis} {vector[axis]}" for axis in AXIS_NAMES)


def validate_vector(raw: dict, where: str) -> dict[str, str]:
    """A capability set checked against the closed vocabularies
    — all four axes, no others, each value in its set — or a
    RouteError naming the problem in plain words."""
    for key in raw:
        if key not in AXIS_NAMES:
            raise RouteError(
                f"{where} carries {key!r}, which is not one of the "
                f"four capabilities ({', '.join(AXIS_NAMES)})"
            )
    missing = [axis for axis in AXIS_NAMES if axis not in raw]
    if missing:
        vocab = "; ".join(
            f"{axis} is one of {', '.join(values)}" for axis, values in AXES
        )
        raise RouteError(
            f"{where} does not declare {', '.join(missing)} — a custom "
            f"route declares all four capabilities: {vocab}"
        )
    vector: dict[str, str] = {}
    for axis, values in AXES:
        value = raw[axis]
        if value not in values:
            raise RouteError(
                f"{where}: {axis} is {value!r}, which is not one of "
                f"its values ({', '.join(values)})"
            )
        vector[axis] = value
    return vector


def classify(
    vector: dict[str, str],
) -> tuple[str | None, list[tuple[str, tuple[str, ...]]]]:
    """(the preset the vector is exactly, or None) and the
    nearest presets: (name, the axes it differs on) — every
    preset at the smallest distance, in preset order."""
    for name, preset in PRESETS.items():
        if preset == vector:
            return name, []
    distances = [
        (name, tuple(a for a in AXIS_NAMES if preset[a] != vector[a]))
        for name, preset in PRESETS.items()
    ]
    nearest = min(len(diff) for _, diff in distances)
    return None, [(n, d) for n, d in distances if len(d) == nearest]


def nearest_text(vector: dict[str, str]) -> str:
    """'nearest preset X (differs on a, b)' for a custom vector."""
    _exact, nearest = classify(vector)
    parts = [
        f"{name.capitalize()} (differs on {', '.join(diff)})"
        for name, diff in nearest
    ]
    noun = "preset" if len(parts) == 1 else "presets"
    return f"nearest {noun} " + " and ".join(parts)


def routes(ctx) -> tuple[str, dict]:
    """``gameright doc routes``: render a tree's declared routes
    and profiles; with all four capability answers, classify."""
    from gameright.core.routedecl import declared_routes

    root = _root(ctx)
    data, problem = _routes_data(root)
    if problem:
        ctx.out.line(problem)
        return "FAIL", {"error": "routes-unreadable"}
    try:
        declared, profiles = declared_routes(data or {})
    except RouteError as exc:
        ctx.out.line(str(exc))
        return "FAIL", {"error": "routes-declaration"}
    fields: dict = {
        "routes": len(declared), "profiles": len(profiles),
        "declared": bool(declared or profiles),
    }
    if data is None:
        ctx.out.line(
            "This tree has no design/routes.yaml, so it declares no "
            "agent routes or profiles."
        )
    elif not declared and not profiles:
        ctx.out.line(
            "This tree declares no agent routes or profiles: "
            "design/routes.yaml's boot section carries no routes."
        )
    if declared:
        ctx.out.line("Agent routes declared in design/routes.yaml (boot):")
        for route in declared:
            if route.preset:
                ctx.out.line(
                    f"  {route.name} — the {route.preset.capitalize()} "
                    f"preset: {vector_text(route.vector)}."
                )
            else:
                ctx.out.line(
                    f"  {route.name} — custom route: "
                    f"{vector_text(route.vector)}; "
                    f"{nearest_text(route.vector)}."
                )
    if profiles:
        ctx.out.line("Agent profiles declared:")
        for profile in profiles:
            if profile.human:
                # A human profile (issue #950): the operator is
                # a person, and the read says so in plain words
                # instead of classifying them as an agent.
                if profile.route:
                    ctx.out.line(
                        f"  {profile.name} — a human operator, "
                        f"working by hand on the {profile.route} "
                        f"route: {vector_text(profile.vector)}."
                    )
                else:
                    ctx.out.line(
                        f"  {profile.name} — a human operator, "
                        f"working by hand on its own vector: "
                        f"{vector_text(profile.vector)}; "
                        f"{nearest_text(profile.vector)}."
                    )
            elif profile.route:
                ctx.out.line(
                    f"  {profile.name} — rides the {profile.route} "
                    f"route: {vector_text(profile.vector)}."
                )
            else:
                ctx.out.line(
                    f"  {profile.name} — its own vector: "
                    f"{vector_text(profile.vector)}; "
                    f"{nearest_text(profile.vector)}."
                )
    answers = {
        axis: str(getattr(ctx.args, axis, "") or "") for axis in AXIS_NAMES
    }
    given = [axis for axis in AXIS_NAMES if answers[axis]]
    if given and len(given) < len(AXIS_NAMES):
        missing = [axis for axis in AXIS_NAMES if not answers[axis]]
        ctx.out.line(
            "Classifying an agent takes all four capability answers; "
            f"unanswered: {', '.join(missing)}. Nothing was classified."
        )
        return "FAIL", {"error": "classification-incomplete", **fields}
    if len(given) == len(AXIS_NAMES):
        try:
            vector = validate_vector(answers, "the classification answers")
        except RouteError as exc:
            ctx.out.line(str(exc))
            return "FAIL", {"error": "classification-refused", **fields}
        ctx.out.line(f"Classification — {vector_text(vector)}:")
        exact, _near = classify(vector)
        if exact:
            ctx.out.line(
                f"  That is the {exact.capitalize()} route, exactly: "
                f"it {PRESET_BLURBS[exact]}."
            )
            fields["classification"] = exact
        else:
            twin = next(
                (r for r in declared
                 if r.preset is None and r.vector == vector),
                None,
            )
            if twin is not None:
                ctx.out.line(
                    f"  No preset matches, and the vector is exactly "
                    f"this tree's declared route {twin.name!r} — a "
                    "custom route, already data."
                )
            else:
                ctx.out.line(
                    "  No preset matches: that is a custom vector. "
                    f"Its {nearest_text(vector)} — a custom route "
                    "reuses the nearest preset's language with the "
                    "differing capabilities substituted, and consumes "
                    "the nearest preset's bundled skills. Declare it "
                    "under boot.routes in design/routes.yaml to make "
                    "it data."
                )
            fields["classification"] = "custom"
    if not given:
        ctx.out.line(
            "The route model — the four capabilities, the presets, "
            "and how an agent is classified — is docs/routes.md in "
            "GameRight's documentation."
        )
    return "PASS", fields
