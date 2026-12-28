from __future__ import annotations
from gameright.core.found import _root, _routes_data
from .axes import AXIS_NAMES, PRESET_BLURBS, RouteError, classify, nearest_text, validate_vector, vector_text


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
    from gameright.core.surfaceconfig import (
        configured_protocol_sets,
        inherits_map,
    )

    sets = configured_protocol_sets(data or {})
    if sets:
        inherited = inherits_map(data or {})
        ctx.out.line(
            "Configured protocol sets, derived from the declared "
            "setup (design/routes.yaml):"
        )
        for name in sorted(sets):
            note = (
                f" (inherits {inherited[name]})"
                if name in inherited
                else ""
            )
            ctx.out.line(f"  {name}{note} — {', '.join(sets[name])}.")
        fields["protocol_sets"] = len(sets)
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
