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
          boot: The user's first message names the command
          files:
            .grok/config.toml: Grok's project config
          allow:
            - the same-system work the task names
          ask:
            - a design decision
          addendum: Always write complete files.

A preset entry takes no capability lines of its own — the
preset's vector is fixed harness data; varying it means
declaring a custom route under another name. A profile names
a route (a preset, or a route declared in the same boot
section), or declares its own four capabilities — never
both. Beside its route, a profile declares its facts — the
facts slice S2's generation renders from: ``boot`` (the
command or first message that starts it), ``files`` (its
incorporation files: a mapping of tree-relative path to
what the file is), ``allow`` / ``ask`` (its permission
facts — lists of plain-words lines), and ``addendum`` (a
fragment merged into the router file's starter section).
The facts live here because design/routes.yaml is the one
declaration home — the generation (routegen.py) reads
them from here and keeps no second copy.

One fact is not about the agent but about who the profile's
files address (issue #950): ``operator`` — ``agent`` (the
default; absent means agent) or ``human``. A human profile
is a person operating the tree by hand: its generated file
is an operator doc in operator voice, not an agent setup
doc. The vocabulary is OPERATORS, validated here like every
other closed set in the declaration.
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


# The closed operator vocabulary (issue #950): who a
# profile's generated files address. `agent` is the default —
# a profile that declares no operator is an agent profile,
# exactly as every declaration read before the value existed.
OPERATORS = ("agent", "human")


@dataclass(frozen=True)
class Profile:
    name: str
    route: str | None  # the named route/preset it rides, if any
    vector: dict[str, str]
    # The generation facts (slice S2): what the starter renders
    # from. All optional — a profile that declares none is the
    # S1 shape, a route and nothing else.
    boot: str | None = None
    files: tuple[tuple[str, str], ...] = ()
    allow: tuple[str, ...] = ()
    ask: tuple[str, ...] = ()
    addendum: str | None = None
    # Who the profile's files address (issue #950): "agent"
    # or "human" — see OPERATORS. Last, so the facts tuple
    # _profile_facts returns keeps its S2 order before it.
    operator: str = "agent"

    @property
    def human(self) -> bool:
        """The profile is a human operator's, not an agent's."""
        return self.operator == "human"


# The profile keys that are facts, not routing: everything a
# profile entry may carry beside `route` and the four axes.
FACT_KEYS = ("boot", "files", "allow", "ask", "addendum", "operator")


def _check_file_path(profile: str, path: str) -> None:
    """An incorporation file's path: tree-relative, a file (not
    a folder), and free of the characters the subset grammar
    cannot carry as a mapping key."""
    bad = (
        not path
        or path.startswith("/")
        or path.endswith("/")
        or ".." in path.split("/")
        or ":" in path
        or "\\" in path
        or "//" in path
        or path[0] in "[{'\"#"
    )
    if bad:
        raise RouteError(
            f"profile {profile!r} declares the incorporation "
            f"file {path!r}, which is not a plain tree-relative "
            "file path (no leading slash, no '..', no drive "
            "tricks) — it is written at exactly this path"
        )


def _profile_facts(name: str, entry: dict):
    """A profile entry's generation facts, validated."""
    operator = entry.get("operator", "agent")
    if operator not in OPERATORS:
        raise RouteError(
            f"profile {name!r}: operator is {operator!r}, which is "
            f"not one of its values ({', '.join(OPERATORS)}) — a "
            "profile's files address an agent, or a human "
            "operator working the tree by hand; omit the line "
            "for an agent profile"
        )
    boot = entry.get("boot")
    if boot is not None and not isinstance(boot, str):
        raise RouteError(
            f"profile {name!r}: boot must be one line of text — "
            f"the command or first message that starts it; it "
            f"is {_shape(boot)}"
        )
    addendum = entry.get("addendum")
    if addendum is not None and not isinstance(addendum, str):
        raise RouteError(
            f"profile {name!r}: addendum must be one line of "
            f"text — the fragment merged into the router file; "
            f"it is {_shape(addendum)}"
        )
    raw_files = entry.get("files") or {}
    if not isinstance(raw_files, dict):
        raise RouteError(
            f"profile {name!r}: files must be a mapping of "
            f"tree-relative paths to what each file is, not "
            f"{_shape(raw_files)}"
        )
    files: list[tuple[str, str]] = []
    for path, what in raw_files.items():
        _check_file_path(name, path)
        if not isinstance(what, str) or not what.strip():
            raise RouteError(
                f"profile {name!r}: the incorporation file "
                f"{path!r} must say what it is, in one line — "
                "the generated frame and the setup doc both "
                "carry that line"
            )
        files.append((path, what))
    lists: dict[str, tuple[str, ...]] = {}
    for key in ("allow", "ask"):
        raw = entry.get(key) or []
        if not isinstance(raw, list) or not all(
            isinstance(item, str) for item in raw
        ):
            raise RouteError(
                f"profile {name!r}: {key} must be a list of "
                "plain-words lines — what the agent may do "
                "without asking, or must ask for first"
            )
        lists[key] = tuple(raw)
    return (
        boot, tuple(files), lists["allow"], lists["ask"], addendum,
        operator,
    )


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
            if key != "route" and key not in AXIS_NAMES and key not in FACT_KEYS:
                raise RouteError(
                    f"profile {name!r} carries {key!r}, which is not "
                    "part of a profile declaration: a profile names a "
                    "route (or declares its own four capabilities), "
                    "and may carry the facts boot, files, allow, ask, "
                    "addendum and operator"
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
