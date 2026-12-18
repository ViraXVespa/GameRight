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
facts — lists of plain-words lines), ``addendum`` (a
fragment merged into the router file's starter section),
and ``skills`` (its skills placement, issue #947: the
directory the starter lays the bundled skills down under
for this profile's agent, in the placement form it names).
Three further facts denominate the typed pack members'
placements (issue #1003): ``hooks``, ``agents`` and
``mcp`` — each the directory the starter lays that type's
bundled artefacts down under for this profile, in the
placement form it names (``gameright.core.memberplace``
renders them). A profile receives a type's placements
only when its declaration carries that type's fact —
placement is declared, never inferred, for typed members
exactly as for skills. The facts live here because
design/routes.yaml is the one declaration home — the
generation (routegen.py) reads them from here and keeps
no second copy.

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


# The closed vocabulary of skills placement forms (issue
# #947): the shapes skillplace renders a bundled skill into
# at a profile's declared skills directory. One member
# today — the Agent Skills standard's folder form, which
# every agent the shipped profiles name documents as its
# own convention. A future agent whose documented
# convention genuinely differs joins the vocabulary as a
# second form; an unknown form is refused below, in plain
# words.
SKILLS_FORMS = ("folder",)


@dataclass(frozen=True)
class SkillsPlacement:
    """A profile's skills placement declaration (issue
    #947): where the starter lays the bundled skills for
    this profile's agent, in what form, and — where it
    differs from the profile's own route — which route's
    forms are placed."""

    dir: str
    form: str = "folder"
    route: str | None = None


# The closed operator vocabulary (issue #950): who a
# profile's generated files address. `agent` is the default —
# a profile that declares no operator is an agent profile,
# exactly as every declaration read before the value existed.
OPERATORS = ("agent", "human")


# The closed vocabularies of typed-member placement forms
# (issue #1003): the shapes memberplace renders a bundled
# hook, agent or mcp artefact into at a profile's declared
# directory for that type. One member each today — the
# folder form: one file per artefact under the directory
# (a JSON record per hook or server, an agent file per
# agent). A future shape whose convention genuinely
# differs joins the vocabulary as a second form; an
# unknown form is refused below, in plain words.
HOOK_FORMS = ("folder",)
AGENT_FORMS = ("folder",)
MCP_FORMS = ("folder",)

# The typed placement facts: fact key -> (member type, the
# forms its placement may name, the words its refusals use).
TYPED_PLACEMENT_FACTS = {
    "hooks": ("hook", HOOK_FORMS),
    "agents": ("agent", AGENT_FORMS),
    "mcp": ("mcp", MCP_FORMS),
}


@dataclass(frozen=True)
class TypedPlacement:
    """A profile's placement declaration for one typed
    member type (issue #1003): where the starter lays the
    bundled artefacts of that type for this profile's
    agent, and in what form."""

    dir: str
    form: str = "folder"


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
    # The skills placement (issue #947): where the starter
    # lays the bundled skills for this profile's agent, or
    # None — a profile receives placements only when its
    # declaration carries the fact.
    skills: SkillsPlacement | None = None
    # Who the profile's files address (issue #950): "agent"
    # or "human" — see OPERATORS. Last, so the facts tuple
    # _profile_facts returns keeps its S2 order before it.
    operator: str = "agent"
    # The typed-member placements (issue #1003): where the
    # starter lays the bundled hooks, agents and mcp
    # artefacts for this profile, or None per type — a
    # profile receives a type's placements only when its
    # declaration carries that type's fact.
    hooks: TypedPlacement | None = None
    agents: TypedPlacement | None = None
    mcp: TypedPlacement | None = None

    @property
    def human(self) -> bool:
        """The profile is a human operator's, not an agent's."""
        return self.operator == "human"


# The profile keys that are facts, not routing: everything a
# profile entry may carry beside `route` and the four axes.
FACT_KEYS = (
    "boot", "files", "allow", "ask", "addendum", "skills", "operator",
    "hooks", "agents", "mcp",
)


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


def _check_skills_dir(profile: str, path: str) -> None:
    """A skills placement directory: tree-relative, a
    directory (not a file), and free of the characters the
    subset grammar cannot carry as a mapping value."""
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
            f"profile {profile!r} declares the skills "
            f"placement directory {path!r}, which is not a "
            "plain tree-relative directory path (no leading "
            "slash, no trailing slash, no '..', no drive "
            "tricks) — placements are written under exactly "
            "this directory"
        )


def _skills_fact(name: str, entry: dict) -> SkillsPlacement | None:
    """A profile entry's skills placement fact, validated
    (issue #947). Absent, the profile receives no
    placements: placement is declared, never inferred from
    the agent's brand."""
    raw = entry.get("skills")
    if raw is None:
        return None
    if not isinstance(raw, dict):
        raise RouteError(
            f"profile {name!r}: skills must be a mapping — "
            f"dir, and optionally form and route; it is "
            f"{_shape(raw)}"
        )
    for key in raw:
        if key not in ("dir", "form", "route"):
            raise RouteError(
                f"profile {name!r}: the skills placement "
                f"carries {key!r}, which is not part of it — "
                "a placement names dir, and may name form "
                "and route"
            )
    directory = raw.get("dir")
    if not isinstance(directory, str) or not directory.strip():
        raise RouteError(
            f"profile {name!r}: the skills placement must "
            "name its dir — the tree-relative directory the "
            "bundled skills are laid down under for this "
            "profile's agent"
        )
    _check_skills_dir(name, directory)
    form = raw.get("form", "folder")
    if form not in SKILLS_FORMS:
        raise RouteError(
            f"profile {name!r}: the skills placement form "
            f"{form!r} is not a form the starter renders — "
            f"the forms are {', '.join(SKILLS_FORMS)}, the "
            "Agent Skills standard's shape, which every "
            "agent the shipped profiles name documents as "
            "its own convention"
        )
    route = raw.get("route")
    if route is not None and route not in PRESETS:
        raise RouteError(
            f"profile {name!r}: the skills placement route "
            f"{route!r} is not a route — the routes are "
            "local, cloud and web; omit the line to place "
            "the profile's own route's forms"
        )
    return SkillsPlacement(directory, form, route)


def _typed_fact(name: str, entry: dict, key: str) -> TypedPlacement | None:
    """A profile entry's placement fact for one typed
    member type (issue #1003), validated. Absent, the
    profile receives none of that type's placements:
    placement is declared, never inferred from the agent's
    brand — the skills placement's discipline, per type."""
    member_type, forms = TYPED_PLACEMENT_FACTS[key]
    raw = entry.get(key)
    if raw is None:
        return None
    if not isinstance(raw, dict):
        raise RouteError(
            f"profile {name!r}: {key} must be a mapping — dir, "
            f"and optionally form; it is {_shape(raw)}"
        )
    for sub in raw:
        if sub not in ("dir", "form"):
            raise RouteError(
                f"profile {name!r}: the {key} placement carries "
                f"{sub!r}, which is not part of it — a placement "
                "names dir, and may name form"
            )
    directory = raw.get("dir")
    if not isinstance(directory, str) or not directory.strip():
        raise RouteError(
            f"profile {name!r}: the {key} placement must name "
            f"its dir — the tree-relative directory the bundled "
            f"{member_type} artefacts are laid down under for "
            "this profile's agent"
        )
    bad = (
        directory.startswith("/")
        or directory.endswith("/")
        or ".." in directory.split("/")
        or ":" in directory
        or "\\" in directory
        or "//" in directory
        or directory[0] in "[{'\"#"
    )
    if bad:
        raise RouteError(
            f"profile {name!r} declares the {key} placement "
            f"directory {directory!r}, which is not a plain "
            "tree-relative directory path (no leading slash, "
            "no trailing slash, no '..', no drive tricks) — "
            "placements are written under exactly this directory"
        )
    form = raw.get("form", "folder")
    if form not in forms:
        raise RouteError(
            f"profile {name!r}: the {key} placement form "
            f"{form!r} is not a form the starter renders — the "
            f"forms are {', '.join(forms)}, one file per "
            f"bundled {member_type} artefact under the "
            "declared directory"
        )
    return TypedPlacement(directory, form)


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
        _skills_fact(name, entry),
        operator,
        _typed_fact(name, entry, "hooks"),
        _typed_fact(name, entry, "agents"),
        _typed_fact(name, entry, "mcp"),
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
