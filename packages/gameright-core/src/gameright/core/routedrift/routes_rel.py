from __future__ import annotations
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
from ..starter import (
    AGENTS_REL,
    STARTER_BEGIN,
    STARTER_END,
    _Plan,
    _agents_section,
    _maintenance_doc,
    _route_files,
)


ROUTES_REL = "design/routes.yaml"


MAINTENANCE_REL = "protocol/maintenance.md"


def _effective_routes(
    routes: list[Route], profiles: list[Profile]
) -> list[Route]:
    """The routes a lay-down renders files for: the declared
    routes, plus the preset route of any profile that rides
    one not itself declared — the starter's own rule (a
    profile's route joins the declared routes with it)."""
    effective = list(routes)
    names = {route.name for route in effective}
    for profile in profiles:
        if (
            profile.route
            and profile.route not in names
            and profile.route in PRESETS
        ):
            effective.append(
                Route(profile.route, dict(PRESETS[profile.route]), profile.route)
            )
            names.add(profile.route)
    return effective


def _undeclared(root_path, data, declared, profiles):
    if not declared and not profiles:
        leftovers = _standing_leftovers(root_path, {})
        placement_leftovers = _standing_placement_leftovers(root_path, {})
        member_leftovers = _standing_member_leftovers(root_path, {})
        if not leftovers and not placement_leftovers and not member_leftovers:
            if data is None:
                statement = (
                    "This tree has no design/routes.yaml, so it "
                    "declares no agent routes or profiles, and no "
                    "generated route files stand in it. Nothing "
                    "was judged."
                )
            else:
                statement = (
                    "This tree declares no agent routes or "
                    "profiles: design/routes.yaml's boot section "
                    "carries no routes, and no generated route "
                    "files stand in it. Nothing was judged."
                )
            return Found(
                lines=[statement],
                status="INFO",
                fields={
                    "declared": False, "routes": 0, "profiles": 0,
                    "current": 0, "drifted": 0, "missing": 0, "leftover": 0,
                },
            )
        lines = [
            "This tree declares no agent routes or profiles, but "
            "starter-owned route files stand in it:"
        ]
        for rel, profile in leftovers:
            lines.append(_leftover_line(rel, profile))
        for rel, profile in placement_leftovers:
            lines.append(_placement_leftover_line(rel, profile))
        for rel, profile in member_leftovers:
            lines.append(_member_leftover_line(rel, profile))
        return Found(
            lines=lines,
            status="FAIL",
            fields={
                "declared": False, "routes": 0, "profiles": 0,
                "current": 0, "drifted": 0, "missing": 0,
                "leftover": (
                    len(leftovers)
                    + len(placement_leftovers)
                    + len(member_leftovers)
                ),
                "error": "route-surface-leftover",
            },
        )
    return None


def _agents_section_drift(root_path, agents_path, canonical_lines, lines, record):
    if not agents_path.is_file():
        lines.append(
            f"No file at {AGENTS_REL} under {root_path} — the "
            "starter section carrying the router table is not "
            "standing. Run `gameright setup starter` to lay it "
            "down. Nothing was written."
        )
        record("missing", "route-surface-missing")
    else:
        text = agents_path.read_bytes().decode("utf-8", errors="replace")
        begin = text.find(STARTER_BEGIN)
        end = text.find(STARTER_END)
        if begin < 0 or end < begin:
            lines.append(
                f"{AGENTS_REL} carries no starter section (the "
                f"{STARTER_BEGIN} markers are absent), so the "
                "router rows the declaration renders are not "
                "standing. Run `gameright setup starter` — it "
                "appends its section without touching the rest "
                "of the file. Nothing was written."
            )
            record("drifted", "route-surface-stale")
        else:
            section = text[begin:end + len(STARTER_END)]
            standing_lines = _route_lines(section)
            if standing_lines == canonical_lines:
                lines.append(
                    f"{AGENTS_REL}: the starter section carries "
                    "the router rows the declaration renders — "
                    "current."
                )
                record("current", "")
            else:
                detail: list[str] = []
                for line in canonical_lines:
                    if line not in standing_lines:
                        detail.append(
                            f"the row {_clip(line)} is missing"
                        )
                        break
                for line in standing_lines:
                    if line not in canonical_lines:
                        detail.append(
                            f"the row {_clip(line)} stands but "
                            "the declaration renders no such row"
                        )
                        break
                lines.append(
                    f"{AGENTS_REL}: the starter section's router "
                    "rows differ from the rows the declaration "
                    "renders — " + "; ".join(detail) + ". Re-run "
                    "`gameright setup starter` to rewrite its own "
                    "marked section in place. Nothing was written."
                )
                record("drifted", "route-surface-stale")
