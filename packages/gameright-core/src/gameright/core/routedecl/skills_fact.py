from __future__ import annotations
from gameright.core.agentroutes import (
    AXIS_NAMES,
    PRESETS,
    RouteError,
    validate_vector,
    vector_text,
)
from .slug import OPERATORS, SKILLS_FORMS, SkillsPlacement, TYPED_PLACEMENT_FACTS, TypedPlacement, _SLUG, _check_file_path, _check_skills_dir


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
