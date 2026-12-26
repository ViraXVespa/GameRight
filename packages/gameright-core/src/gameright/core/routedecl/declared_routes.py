from __future__ import annotations
from gameright.core.agentroutes import (
    AXIS_NAMES,
    PRESETS,
    RouteError,
    validate_vector,
    vector_text,
)
from .slug import FACT_KEYS, Profile, Route
from .skills_fact import _check_name, _profile_facts, _shape


def declared_routes(data: dict) -> tuple[list[Route], list[Profile]]:
    """The routes and profiles a parsed routes.yaml declares
    under its boot section, validated — or a RouteError."""
    boot = data.get("boot")
    if boot is None:
        return [], []
    if not isinstance(boot, dict):
        raise RouteError(
            f"design/routes.yaml's boot section must be a mapping, "
            f"not {_shape(boot)}"
        )
    raw_routes = boot.get("routes") or {}
    if not isinstance(raw_routes, dict):
        raise RouteError(
            f"boot.routes must be a mapping of route names to their "
            f"capabilities, not {_shape(raw_routes)}"
        )
    routes: list[Route] = []
    for name, entry in raw_routes.items():
        if not isinstance(entry, dict):
            raise RouteError(
                f"route {name!r} must be a mapping — empty for a "
                f"preset, or the four capabilities for a custom "
                f"route; it is {_shape(entry)}"
            )
        if name in PRESETS:
            if entry:
                raise RouteError(
                    f"route {name!r} is the {name.capitalize()} preset, "
                    f"whose capabilities are fixed "
                    f"({vector_text(PRESETS[name])}); a preset takes no "
                    "capability lines of its own — to vary them, "
                    "declare a custom route under another name"
                )
            routes.append(Route(name, dict(PRESETS[name]), name))
            continue
        _check_name(name, "route")
        routes.append(
            Route(name, validate_vector(entry, f"route {name!r}"), None)
        )
    by_name = {route.name: route for route in routes}
    raw_profiles = boot.get("profiles") or {}
    if not isinstance(raw_profiles, dict):
        raise RouteError(
            f"boot.profiles must be a mapping of profile names to "
            f"their routes, not {_shape(raw_profiles)}"
        )
    profiles: list[Profile] = []
    for name, entry in raw_profiles.items():
        _check_name(name, "profile")
        if not isinstance(entry, dict):
            raise RouteError(
                f"profile {name!r} must be a mapping — a route name, "
                f"or its own four capabilities; it is {_shape(entry)}"
            )
        for key in entry:
            if key != "route" and key not in AXIS_NAMES and key not in FACT_KEYS:
                raise RouteError(
                    f"profile {name!r} carries {key!r}, which is not "
                    "part of a profile declaration: a profile names a "
                    "route (or declares its own four capabilities), "
                    "and may carry the facts boot, files, allow, ask, "
                    "addendum, skills, operator, hooks, agents and mcp"
                )
        facts = _profile_facts(name, entry)
        if "route" in entry:
            if any(axis in entry for axis in AXIS_NAMES):
                raise RouteError(
                    f"profile {name!r} names a route and also declares "
                    "capabilities — one or the other"
                )
            target = entry["route"]
            if target in PRESETS:
                vector = dict(PRESETS[target])
            elif target in by_name:
                vector = dict(by_name[target].vector)
            else:
                raise RouteError(
                    f"profile {name!r} names the route {target!r}, "
                    "which is not a preset (local, cloud, web) and "
                    "which this tree does not declare under boot.routes"
                )
            profiles.append(Profile(name, target, vector, *facts))
        else:
            axes = {axis: entry[axis] for axis in AXIS_NAMES if axis in entry}
            vector = validate_vector(axes, f"profile {name!r}")
            profiles.append(Profile(name, None, vector, *facts))
    return routes, profiles
