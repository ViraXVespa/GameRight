from __future__ import annotations
from .. import (
    cisetup,
    enginefact,
    memberplace,
    platformfact,
    routegen,
    scenarioprofile,
    skillplace,
)
from ..agentroutes import PRESETS, RouteError
from ..found import (
    Found,
    _missing_root,
    _rel,
    _root,
    _tree_root_from,
    github_stand_down,
    read_only_stand_down,
    read_routes,
)
from ..registry import load_registry
from ..routedecl import Profile, Route, declared_routes
from ..doclayout import canonical_rel, relocate_rel, relocate_text, tree_path
from .constants import REQUIRED_COMMANDS
from .plan import _Plan
from .run import _Run


def _starter_declare(s: _Run) -> Found | None:
    """One stage of ``build_starter``; returns a refusal, or
    None to go on to the next stage."""

    # The route declaration (issue #557, slice S2): the plan's
    # routes and profiles are the union of what the tree already
    # declares in design/routes.yaml and what this run names.
    # --route takes a preset, or a custom route the tree
    # declares; --agent takes a profile the tree declares, or
    # one of the shipped example profiles (routegen). A
    # profile's route joins the declared routes with it — the
    # profile renders its route's file too.
    s.declared_in_tree: tuple[list[Route], list[Profile]] = ([], [])
    s.routes_file = tree_path(s.root_path, 'design/routes.yaml')
    if s.routes_file.is_file():
        s.data, s.problem = read_routes(s.routes_file)
        if s.problem:
            return s.fail("routes-unreadable", s.problem)
        try:
            s.declared_in_tree = declared_routes(s.data or {})
        except RouteError as exc:
            s.exc = exc
            return s.fail("routes-declaration", str(s.exc))
    s.eff_routes: list[Route] = list(s.declared_in_tree[0])
    s.eff_profiles: list[Profile] = list(s.declared_in_tree[1])
    s.route_names = {s.route.name for s.route in s.eff_routes}
    for s.name in dict.fromkeys(s.plan_args["routes"]):
        if s.name in s.route_names:
            continue
        if s.name in PRESETS:
            s.eff_routes.append(Route(s.name, dict(PRESETS[s.name]), s.name))
            s.route_names.add(s.name)
            continue
        return s.fail(
            "bad-arguments",
            f"--route {s.name!r} is not a preset (local, cloud, "
            "web), and this tree declares no custom route by "
            "that name under boot.routes in design/routes.yaml. "
            "Declare the custom route's four capabilities there "
            "first, or name a preset. Nothing was written.",
        )
    s.profile_names = {s.profile.name for s.profile in s.eff_profiles}
    for s.name in dict.fromkeys(s.plan_args["agents"]):
        if s.name in s.profile_names:
            continue
        s.example = routegen.example_profile(s.name)
        if s.example is None:
            return s.fail(
                "bad-arguments",
                f"--agent {s.name!r} is not a profile this tree "
                "declares under boot.profiles in "
                "design/routes.yaml, and the starter ships no "
                "example profile by that name (the shipped "
                f"examples: {', '.join(routegen.example_names())}). "
                "Declare the profile — its route and its facts — "
                "in design/routes.yaml, then re-run. Nothing was "
                "written.",
            )
        s.eff_profiles.append(s.example)
        s.profile_names.add(s.name)
    for s.profile in s.eff_profiles:
        if s.profile.route and s.profile.route not in s.route_names:
            if s.profile.route in PRESETS:
                s.eff_routes.append(Route(
                    s.profile.route, dict(PRESETS[s.profile.route]),
                    s.profile.route,
                ))
                s.route_names.add(s.profile.route)
            # A custom route a profile rides was validated with
            # the declaration it came from, so it stands declared.
    s.plan = _Plan(
        topic=s.topic, surfaces=s.plan_args["surfaces"],
        code_roots=s.plan_args["code_roots"], modules=s.selected,
        languages=s.plan_args["languages"], machines=s.plan_args["machines"],
        tool_areas=s.plan_args["tool_areas"],
        routes=s.eff_routes, profiles=s.eff_profiles,
        scenario=s.eff_scenario,
        engine=s.engine or s.recorded_engine,
        posture=s.eff_posture,
        posture_named=s.posture_named,
    )
    s.fields["scenario"] = s.eff_scenario or "none"
    s.fields["engine"] = s.engine or s.recorded_engine or "unrecorded"
    s.fields["source_control"] = s.eff_posture.source_control
    s.fields["read_only"] = s.eff_posture.read_only
    s.fields["understand_web_search"] = s.eff_posture.understand_web_search
    s.fields["modules"] = ",".join(s.selected) if s.selected else "none"
    s.fields["routes"] = (
        ",".join(s.route.name for s.route in s.eff_routes) if s.eff_routes else "none"
    )
    s.fields["profiles"] = (
        ",".join(p.name for p in s.eff_profiles) if s.eff_profiles else "none"
    )

    # The generators first: without the doc toolset the starter
    # cannot keep its no-static-copies rule, so refuse before
    # anything is read for comparison or written.
    if s.available is None:
        s.available = {s.c.id for s.c in load_registry().commands()}
    s.missing_commands = [s.c for s.c in REQUIRED_COMMANDS if s.c not in s.available]
    if s.missing_commands:
        return s.fail(
            "doc-toolset-missing",
            "The starter lays generated surfaces down through their "
            f"owning commands ({' and '.join(REQUIRED_COMMANDS)}), and "
            f"this install does not have them: missing "
            f"{', '.join(s.missing_commands)}. Install gameright-doc "
            "and re-run; nothing was written.",
        )
