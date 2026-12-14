"""The route declaration's reader: ``boot.routes`` and
``boot.profiles`` in a tree's design/routes.yaml, validated
against the capability model in agentroutes.py (issue #557).

The grammar, in the routes.yaml subset's block style:

    boot:
      routes:
        local:                # a preset: an empty entry
        review-tablet:        # a custom route: its four values
          reach: none
          code: emit
          execution: none
          persistence: session
      profiles:
        grok-build:           # a profile rides a route by name
          route: local

A preset entry takes no capability lines of its own — the
preset's vector is fixed harness data; varying it means
declaring a custom route under another name. A profile names
a route (a preset, or a route declared in the same boot
section), or declares its own four capabilities — never
both. Everything else about a profile (its incorporation
files, boot specifics, permissions) is declared with the
generation that renders it, not here.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from gameright.core.agentroutes import (
    AXIS_NAMES,
    PRESETS,
    RouteError,
    validate_vector,
    vector_text,
)

_SLUG = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")


@dataclass(frozen=True)
class Route:
    name: str
    vector: dict[str, str]
    preset: str | None  # the preset name when the entry IS a preset


@dataclass(frozen=True)
class Profile:
    name: str
    route: str | None  # the named route/preset it rides, if any
    vector: dict[str, str]


def _shape(value: object) -> str:
    if isinstance(value, dict):
        return "a mapping"
    if isinstance(value, list):
        return "a list"
    return f"the word {value!r}"


def _check_name(name: str, kind: str) -> None:
    if not _SLUG.fullmatch(name):
        raise RouteError(
            f"{kind} name {name!r} is not a slug (lowercase words "
            "joined by dashes) — route and profile names are data "
            "other files carry"
        )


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
            if key != "route" and key not in AXIS_NAMES:
                raise RouteError(
                    f"profile {name!r} carries {key!r}, which is not "
                    "part of a profile declaration: a profile names a "
                    "route, or declares its own four capabilities"
                )
        if "route" in entry:
            if len(entry) > 1:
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
            profiles.append(Profile(name, target, vector))
        else:
            vector = validate_vector(entry, f"profile {name!r}")
            profiles.append(Profile(name, None, vector))
    return routes, profiles
