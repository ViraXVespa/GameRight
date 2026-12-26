"""The route drift check: ``gameright setup starter --check``
(issue #557, slice S3).

The starter renders a tree's agent-facing route files from the
declaration under the boot section of design/routes.yaml
(slice S2): one ``protocol/route-<route>.md`` per route, one
``protocol/agent-<profile>-setup.md`` per agent profile (a
human profile's ``protocol/operator-<profile>.md`` instead,
issue #950), a frame at
each incorporation path a profile declares, the placed skills
a profile's skills placement renders (issue #947 — whole
renderings, compared by their bytes, and found as leftovers
by the claim of origin in their provenance comment), the
Refactorer constitution when a Cloud-preset route is
declared, and the router rows those declarations add inside
the AGENTS.md starter section. This module is the audit the
design's §3
names for them — the declaration-vs-files read, in the shape
of the repo's other generated-surface checks (``setup ci
--check`` is the neighbour): re-derive what the starter would
render for the tree's declared routes and profiles, compare
it against what stands on disk, and name every surface, in
plain words, as one of

- **current** — the file (or, for a frame, its facts head) is
  what the declaration renders;
- **drifted** — it stands, but differs from the render: the
  declaration moved, the generating version moved, or a hand
  edited the generated part;
- **missing** — the declaration renders it and it is not
  there;
- **leftover** — it stands, starter-owned by its path family
  or carrying a starter frame, but the declaration renders no
  such file: the route, profile or file that rendered it is
  no longer declared. (Slice S2's lay-down reports the same
  set as *left standing*; this check is that accounting as a
  standing read, not a lay-down side effect.)

Two scoping rules, both from the design: **a frame is
compared by its facts head only** (the owner section below
the marker is the project's, written by hand — judging it
would report every filled-in frame as drift forever; a
frame whose marker is gone is drifted), and **the AGENTS.md
surface is the section's route-derived lines** (the whole
section renders from plan facts beyond the declaration,
which a declaration-only read cannot re-derive; the rest of
the section is the lay-down's compare-before-write business,
as the design assigns it). The standing-surface readers
(frame heads, the section's route lines, the leftover scan)
live in routestanding.py, with the rules stated there.

A tree that declares no routes or profiles gets the plain
statement of that fact and an INFO verdict — never a vacuous
pass over surfaces it never claimed. If route-family files
stand anyway, they are leftovers and the read fails on them:
an undeclared tree with the family's files standing is drift,
not emptiness.
"""
from __future__ import annotations

from pathlib import Path

from . import memberplace, scenarioprofile, skillplace
from .agentroutes import PRESETS, RouteError
from .found import Found, _clip, _missing_root, read_routes
from .routedecl import Profile, Route, declared_routes
from .routestanding import (
    _frame_head,
    _leftover_line,
    _member_leftover_line,
    _placement_leftover_line,
    _route_lines,
    _standing_leftovers,
    _standing_member_leftovers,
    _standing_placement_leftovers,
)
from .skillplace import PlacementError
from .skills import SkillError
from .starter import (
    AGENTS_REL,
    STARTER_BEGIN,
    STARTER_END,
    _Plan,
    _agents_section,
    _refactorer_doc,
    _route_files,
)
from .doclayout import relocate_rel, relocate_text, tree_path

ROUTES_REL = "design/routes.yaml"
REFACTORER_REL = "protocol/refactorer.md"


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
        expected[REFACTORER_REL] = _refactorer_doc()
        why[REFACTORER_REL] = "the Cloud route's maintenance charter"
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

    # The rendered files themselves.
    for rel in sorted(expected):
        path = root_path / rel
        if not path.is_file():
            lines.append(
                f"No file at {rel} under {root_path} — the "
                f"declaration renders it ({why[rel]}). Run "
                "`gameright setup starter` to lay it down. "
                "Nothing was written."
            )
            record("missing", "route-surface-missing")
            continue
        rendered = expected[rel]
        standing_bytes = path.read_bytes()
        if rel in frame_paths:
            profile_name = next(
                profile.name
                for profile in profiles
                if any(path_rel == rel for path_rel, _w in profile.files)
            )
            rendered_head = _frame_head(rendered)
            standing_head = _frame_head(
                standing_bytes.decode("utf-8", errors="replace")
            )
            if standing_head is None:
                lines.append(
                    f"{rel} is declared as the {profile_name} "
                    "profile's incorporation file, but the frame "
                    "the starter lays down is not standing there "
                    "— the file carries no owner-section marker. "
                    "Restore the frame by re-running "
                    "`gameright setup starter --force`, or take "
                    "the file out of the profile's declaration. "
                    "Nothing was written."
                )
                record("drifted", "route-surface-stale")
            elif rendered_head is not None and standing_head == rendered_head:
                lines.append(
                    f"{rel}: the frame's facts head matches the "
                    f"{profile_name} profile's declaration — "
                    "current (the owner section below the marker "
                    "is the project's and is not judged)."
                )
                record("current", "")
            else:
                lines.append(
                    f"{rel}: the frame's facts head differs from "
                    f"what the {profile_name} profile's "
                    "declaration renders (the owner section below "
                    "the marker is the project's and is not "
                    "judged). Bring the head back to the declared "
                    "facts, or change the declaration in "
                    "design/routes.yaml. Nothing was written."
                )
                record("drifted", "route-surface-stale")
            continue
        if standing_bytes == rendered.encode("utf-8"):
            lines.append(
                f"{rel} is what the declaration renders — current."
            )
            record("current", "")
        else:
            lines.append(
                f"{rel} differs from what the declaration "
                "renders: the declaration moved since it was "
                "written, the generating version moved, or the "
                "file was edited by hand. The starter never "
                "overwrites silently — merge by hand, or re-run "
                "`gameright setup starter --force` to replace "
                "it deliberately. Nothing was written."
            )
            record("drifted", "route-surface-stale")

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
