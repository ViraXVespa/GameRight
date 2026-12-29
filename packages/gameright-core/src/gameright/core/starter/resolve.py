from __future__ import annotations
from pathlib import Path
from .. import (
    cisetup,
    enginefact,
    memberplace,
    platformfact,
    routegen,
    scenarioprofile,
    skillplace,
)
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
from .run import _Run
from .checks import _validate


def _starter_resolve(s: _Run) -> Found | None:
    """One stage of ``build_starter``; returns a refusal, or
    None to go on to the next stage."""

    s.root_path = Path(s.root)
    if not s.root_path.is_dir():
        return _missing_root(s.root_path, "a tree to lay the starter into")
    s.lines: list[str] = []
    s.fields: dict = {"topic": s.topic}


    s.plan_args = {
        "topic": s.topic,
        "surfaces": list(s.surfaces) or ["default"],
        "code_roots": list(s.code_roots),
        "modules": list(s.modules),
        "languages": list(s.languages),
        "machines": list(s.machines),
        "tool_areas": list(s.tool_areas),
        "routes": list(s.routes),
        "agents": list(s.agents),
        "scenario": s.scenario,
        "engine": s.engine,
        "source_control": s.source_control,
        "read_only": s.read_only,
        "understand_web_search": s.understand_web_search,
    }
    s.problem = _validate(s.plan_args)
    if s.problem:
        return s.fail("bad-arguments", s.problem)
    s.selected = list(s.plan_args["modules"])
    if "phases" in s.selected and "sessions" not in s.selected:
        s.selected.append("sessions")
        s.lines.append(
            "note: the phases module includes the sessions module; "
            "both are laid down."
        )

    # The scenario (issue #556): the effective profile is the
    # run's --scenario when named, else the profile the tree
    # already records in SETUP_NOTES.md's scenario block —
    # a recorded profile supplies the run's defaults until a
    # run names another. A block naming no profile refuses
    # plainly, before anything is written: the record is
    # the tools' data, and no run reads past it.
    s.recorded_scenario, s.scenario_problem = (
        scenarioprofile.recorded_scenario(s.root_path)
    )
    if s.scenario_problem:
        return s.fail("scenario-unreadable", s.scenario_problem)
    # The engine fact (issue #949): a pure declaration —
    # the run's --engine when named, else the fact the
    # tree already records. A block naming no stated
    # engine refuses plainly, before anything is written,
    # on the scenario record's discipline: the record is
    # the tools' data, and no run reads past it. Nothing
    # flows from the fact here — no modules, no defaults;
    # the surfaces whose behaviour differs by engine read
    # it back themselves (enginefact.tree_engine).
    s.recorded_engine, s.engine_problem = (
        enginefact.recorded_engine(s.root_path)
    )
    if s.engine_problem:
        return s.fail("engine-unreadable", s.engine_problem)
    if (
        s.engine is not None
        and s.recorded_engine is not None
        and s.engine != s.recorded_engine
    ):
        s.lines.append(
            f"note: this run changes the recorded engine from "
            f"{s.recorded_engine} to {s.engine}; the block in "
            "SETUP_NOTES.md is rewritten below, and the "
            "surfaces that read the fact read the new value "
            "from there."
        )
    # The posture (issue #944): the same recorded-defaults
    # discipline as the profile — a run's named states where
    # named, else the block's recorded posture; a block the
    # reader cannot read past refuses before anything is
    # written.
    s.recorded_posture, s.posture_problem = (
        scenarioprofile.recorded_posture(s.root_path)
    )
    if s.posture_problem:
        return s.fail("posture-unreadable", s.posture_problem)
    s.posture_named = (
        s.source_control is not None
        or s.read_only is not None
        or s.understand_web_search is not None
    )
    s.eff_posture = scenarioprofile.Posture(
        source_control=s.source_control or s.recorded_posture.source_control,
        read_only=(
            s.read_only == "true" if s.read_only is not None
            else s.recorded_posture.read_only
        ),
        understand_web_search=(
            s.understand_web_search == "true"
            if s.understand_web_search is not None
            else s.recorded_posture.understand_web_search
        ),
    )
    if s.posture_named and s.eff_posture != s.recorded_posture:
        s.lines.append(
            "note: this run records the posture as source "
            f"control {s.eff_posture.source_control}, read-only "
            f"{'on' if s.eff_posture.read_only else 'off'}, "
            "understand-web-search "
            f"{'on' if s.eff_posture.understand_web_search else 'off'}"
            + (
                f" (recorded until now: {s.recorded_posture.source_control}, "
                f"read-only {'on' if s.recorded_posture.read_only else 'off'}, "
                "understand-web-search "
                f"{'on' if s.recorded_posture.understand_web_search else 'off'})"
                if s.recorded_posture != scenarioprofile.DEFAULT_POSTURE
                else ""
            )
            + "; the governed surfaces read it back from the "
            "scenario block."
        )
    s.eff_scenario = s.scenario or s.recorded_scenario
    if (
        s.scenario is not None
        and s.recorded_scenario is not None
        and s.scenario != s.recorded_scenario
    ):
        s.lines.append(
            f"note: this run changes the recorded scenario from "
            f"{s.recorded_scenario} to {s.scenario}; the module set "
            "follows the new profile, so files the old profile's "
            "set rendered are refused over below if they differ "
            "— re-run with --force to replace them deliberately, "
            "the deliberate-change path every set change takes."
        )
    if s.eff_scenario:
        s.profile_defaults = [
            s.name
            for s.name in scenarioprofile.PROFILES[s.eff_scenario].modules
            if s.name not in s.selected
        ]
        if s.profile_defaults:
            s.selected += s.profile_defaults
            s.lines.append(
                f"note: the {s.eff_scenario} scenario profile lays "
                "its coordination modules by default ("
                + ", ".join(s.profile_defaults)
                + "); --module names more, and the profile's set "
                "stands while the profile stands."
            )
    # The platform (issue #2295): a run whose posture
    # generates CI refuses a platform with no stated runner
    # form before anything is written, rather than laying the
    # tree down and failing at generation. The platform is
    # the one the tree records, else the one this run would
    # record; a posture that stands CI down generates nothing
    # and refuses nothing.
    if s.eff_posture.source_control == "github":
        recorded = platformfact.recorded_platform(s.root_path)
        platform = recorded or platformfact.detect_platform()
        try:
            platformfact.runner_form(platform)
        except ValueError as exc:
            where = "records" if recorded else "runs on"
            return s.fail(
                "platform-no-runner-form",
                str(exc).replace("the tree records", f"this machine {where}", 1),
            )
    return None
