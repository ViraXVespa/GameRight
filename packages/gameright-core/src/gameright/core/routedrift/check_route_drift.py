from __future__ import annotations
from pathlib import Path
from .. import memberplace, scenarioprofile, skillplace
from ..agentroutes import PRESETS, RouteError
from ..found import Found, _clip, _missing_root, read_routes
from ..routedecl import Profile, Route, declared_routes
from ..routestanding import (
    _frame_head,
    _leftover_line,
    _member_leftover_line,
    _placement_leftover_line,
    _route_lines,
    _standing_leftovers,
    _standing_member_leftovers,
    _standing_placement_leftovers,
)
from ..skillplace import PlacementError
from ..skills import SkillError
from ..starter import (
    AGENTS_REL,
    STARTER_BEGIN,
    STARTER_END,
    _Plan,
    _agents_section,
    _maintenance_doc,
    _route_files,
)
from ..doclayout import relocate_rel, relocate_text, tree_path
from .routes_rel import MAINTENANCE_REL, ROUTES_REL, _agents_section_drift, _effective_routes, _undeclared
from .rendered_files_drift import _rendered_files_drift


def check_route_drift(root) -> Found:
    """The drift read over a tree's generated route surfaces.

    Writes nothing. PASS when every surface the declaration
    renders stands current and nothing starter-owned stands
    unrendered; FAIL naming the first defect class otherwise;
    INFO with the plain statement when the tree declares no
    routes or profiles and nothing of the family stands.
    """
    root_path = Path(root)
    if not root_path.is_dir():
        return _missing_root(root_path, "a tree to check the route files in")

    routes_file = tree_path(root_path, ROUTES_REL)
    data: dict | None = None
    declared: list[Route] = []
    profiles: list[Profile] = []
    if routes_file.is_file():
        data, problem = read_routes(routes_file)
        if problem:
            return Found(
                lines=[problem],
                status="FAIL",
                fields={"error": "routes-unreadable", "declared": False},
            )
        try:
            declared, profiles = declared_routes(data or {})
        except RouteError as exc:
            return Found(
                lines=[str(exc)],
                status="FAIL",
                fields={"error": "routes-declaration", "declared": False},
            )

    _early = _undeclared(root_path, data, declared, profiles)
    if _early is not None:
        return _early

    routes = _effective_routes(declared, profiles)
    # The expected placements render under the tree's
    # recorded posture and settings (issue #1439): a
    # governed text's placed form is the form its tree's
    # values shape, so the audit renders under the same
    # values the starter laid down — never the defaults
    # in their place.
    posture, posture_problem = scenarioprofile.recorded_posture(root_path)
    if posture_problem is not None:
        return Found(
            lines=[posture_problem],
            status="FAIL",
            fields={"error": "posture-unreadable", "declared": True},
        )
    plan = _Plan(
        topic="first-topic", surfaces=["default"], code_roots=[],
        modules=[], languages=[], machines=[], tool_areas=[],
        routes=routes, profiles=profiles, posture=posture,
    )
    try:
        expected: dict[str, str] = dict(_route_files(plan))
        origins = skillplace.placement_origins(profiles)
        member_origins = memberplace.member_placement_origins(profiles)
    except (SkillError, PlacementError) as exc:
        return Found(
            lines=[
                f"The bundled skills cannot be placed for the "
                f"declared profiles: {exc} Nothing was written."
            ],
            status="FAIL",
            fields={"error": "skills-placement", "declared": True},
        )
    why: dict[str, str] = {}
    for route in routes:
        why[f"protocol/route-{route.name}.md"] = (
            f"the {route.name} route's protocol"
        )
    for profile in profiles:
        if profile.human:
            why[f"protocol/operator-{profile.name}.md"] = (
                f"the {profile.name} profile's operator doc"
            )
        else:
            why[f"protocol/agent-{profile.name}-setup.md"] = (
                f"the {profile.name} profile's setup doc"
            )
        for path, _what in profile.files:
            why[path] = f"a frame for the {profile.name} profile"
    for rel, (profile_name, skill_name) in origins.items():
        why[rel] = (
            f"the {profile_name} profile's placed skill {skill_name}"
        )
    for rel, (profile_name, member_label) in member_origins.items():
        why[rel] = (
            f"the {profile_name} profile's placed {member_label}"
        )
    if plan.cloud:
        expected[MAINTENANCE_REL] = _maintenance_doc()
        why[MAINTENANCE_REL] = "the Cloud route's maintenance charter"
    frame_paths = {
        path for profile in profiles for path, _what in profile.files
    }
    # The layout: rendered paths and the paths they name follow
    # where this tree keeps its documentation folders.
    expected = {
        relocate_rel(root_path, rel): relocate_text(root_path, text)
        for rel, text in expected.items()
    }
    why = {relocate_rel(root_path, rel): w for rel, w in why.items()}

    lines: list[str] = []
    counts = {"current": 0, "drifted": 0, "missing": 0, "leftover": 0}
    first_error: str | None = None

    def record(kind: str, slug: str) -> None:
        nonlocal first_error
        counts[kind] += 1
        if kind != "current" and first_error is None:
            first_error = slug

    route_names = ", ".join(route.name for route in routes)
    profile_names = ", ".join(profile.name for profile in profiles)
    lines.append(
        "Declaration (design/routes.yaml, boot): "
        f"routes {route_names or 'none'}; "
        f"profiles {profile_names or 'none'}."
    )

    # The AGENTS.md starter section's route-derived lines.
    canonical_lines = _route_lines(relocate_text(root_path, _agents_section(plan)))
    agents_path = root_path / AGENTS_REL
    _agents_section_drift(root_path, agents_path, canonical_lines, lines, record)

    _rendered_files_drift(root_path, expected, frame_paths, profiles, why, lines, record)

    for rel, profile in _standing_leftovers(root_path, expected):
        lines.append(_leftover_line(rel, profile))
        record("leftover", "route-surface-leftover")

    for rel, profile in _standing_placement_leftovers(root_path, expected):
        lines.append(_placement_leftover_line(rel, profile))
        record("leftover", "route-surface-leftover")

    for rel, profile in _standing_member_leftovers(root_path, expected):
        lines.append(_member_leftover_line(rel, profile))
        record("leftover", "route-surface-leftover")

    fields: dict = {
        "declared": True,
        "routes": len(routes),
        "profiles": len(profiles),
        **counts,
    }
    if first_error is not None:
        return Found(
            lines=lines, status="FAIL",
            fields={**fields, "error": first_error},
        )
    return Found(lines=lines, status="PASS", fields=fields)
