from __future__ import annotations
from datetime import date
from .. import (
    cisetup,
    enginefact,
    memberplace,
    platformfact,
    routegen,
    scenarioprofile,
    skillplace,
)
from .constants import CHANGELOG_README_REL, SETUP_NOTES_REL
from .plan import _Plan
from .changelog_readme import _changelog_readme


def _setup_notes(plan: _Plan) -> str:
    """SETUP_NOTES.md as the starter lays it down: the setup
    record's skeleton (docs/adopting.md's closing section),
    with the first section pre-filled from this run's own
    facts — the one part of the record the starter can write
    honestly, because it is the run's own work. The other two
    sections are the adopter's, and start as prompts."""
    if plan.modules:
        module_line = ", ".join(f"`{name}`" for name in plan.modules)
    else:
        module_line = "none — the minimal core only"
    if plan.code_roots:
        roots_line = (
            ", ".join(f"`{root}`" for root in plan.code_roots)
            + " (declared in `design/routes.yaml`)"
        )
    else:
        roots_line = "none declared — the checkers' default roots apply"
    surfaces_line = ", ".join(f"`{name}`" for name in plan.surfaces)
    if plan.cloud:
        operating_line = """- The operating layer: `protocol/maintenance.md`, the
  Maintenance constitution (the chartered cutter role, its
  job table of goal statements, and the per-job report
  format), and `design/prove_rules.yaml` — the prove
  umbrella's selection declared as this tree's own data,
  with the default selection written out in full."""
    else:
        operating_line = """- The operating layer: `design/prove_rules.yaml` — the prove
  umbrella's selection declared as this tree's own data,
  with the default selection written out in full."""
    routes_block = ""
    if plan.routes or plan.profiles:
        route_names = ", ".join(f"`{route.name}`" for route in plan.routes)
        routes_block = (
            f"\n- Agent routes: {route_names} (declared in "
            "`design/routes.yaml`, boot section); one protocol "
            "file per route under `protocol/route-<route>.md`."
        )
        if plan.cloud:
            routes_block += (
                " The Cloud route carries the Maintenance "
                "constitution as its maintenance charter."
            )
        for profile in plan.profiles:
            rides = (
                f"the {profile.route} route" if profile.route
                else "its own capability vector"
            )
            if profile.human:
                routes_block += (
                    f"\n- Human operator profile: `{profile.name}` "
                    f"(rides {rides}) — its operator doc is "
                    f"`protocol/operator-{profile.name}.md`, the "
                    "route's steps in operator voice"
                )
            else:
                routes_block += (
                    f"\n- Agent profile: `{profile.name}` (rides "
                    f"{rides}) — its setup doc is "
                    f"`protocol/agent-{profile.name}-setup.md`"
                )
            if profile.files:
                paths = ", ".join(f"`{path}`" for path, _what in profile.files)
                routes_block += (
                    f", and its incorporation files were laid "
                    f"down as frames at {paths}"
                )
            routes_block += "."
    platform_section = (
        "\n## Platform\n\n"
        + platformfact.render_block(
            platformfact.detect_platform(), date.today().isoformat())
        + "\n"
    )
    scenario_line = ""
    skipped_block = """- <A surface the project has no use for yet, a tier not
  taken, a module not selected — each named with its reason.
  A recorded skip is a decision; a silent one is a hole the
  next session falls into. The starter skipped nothing it was
  asked to lay down; the project's own skips start here.>"""
    scenario_section = ""
    if plan.scenario:
        profile = scenarioprofile.PROFILES[plan.scenario]
        scenario_line = (
            f"\n- Scenario: the `{plan.scenario}` profile — "
            f"{profile.title.lower()} (docs/setup.md states "
            "the profiles' shapes; the machine-kept block "
            "under \"Scenario\" below is the data the tools "
            "read back)."
        )
        if plan.scenario == "solo":
            skipped_block = """- The coordination layer, by the solo profile's shape:
  no status-packet discipline, no claims or decisions
  registers, and none of the coordination starter modules
  (`sessions`, `worker`, `automation`) — one operator works
  in this repo, so the machinery that keeps simultaneous
  workers checked has nothing to check. A recorded skip,
  not an omission: if the repo's shape changes, re-run the
  starter naming `--scenario shared`."""
    if plan.posture_named:
        scenario_line += (
            f"\n- Posture: source control "
            f"`{plan.posture.source_control}`, read-only "
            f"{'on' if plan.posture.read_only else 'off'}, "
            "understand-web-search "
            f"{'on' if plan.posture.understand_web_search else 'off'} "
            "(issues #944, #1439; the machine-kept block "
            "under \"Scenario\" below is the data the "
            "governed surfaces read back)."
        )
    if plan.scenario or plan.posture_named:
        scenario_section = (
            "\n## Scenario\n\n"
            + scenarioprofile.render_block(
                plan.scenario, date.today().isoformat(),
                plan.posture if plan.posture_named else None)
            + "\n"
        )
    engine_line = ""
    engine_section = ""
    if plan.engine:
        engine_line = (
            f"\n- Engine: `{plan.engine}` — the tree's declared "
            "engine fact (the machine-kept block under "
            "\"Engine\" below is the data the tools read "
            "back; surfaces whose behaviour differs by "
            "engine read it to say which engine they took)."
        )
        engine_section = (
            "\n## Engine\n\n"
            + enginefact.render_block(
                plan.engine, date.today().isoformat())
            + "\n"
        )
    return f"""# Setup notes

The setup's record of itself — what was configured, what was
deliberately skipped and why, and any layout seams found.
Written as the setup lands and kept current by whoever
changes it; the spoken form of this file is the report a
setup session gives at the end of its work.

This file is **create-once**: `gameright setup starter`
wrote it at lay-down and will never compare, overwrite or
refuse over it on a re-run — `--force` included. Its content
is the project's from here.

## What was configured

Laid down by `gameright setup starter` on {date.today().isoformat()}:

- The minimal core: the `AGENTS.md` router section, the
  design index, `design/overview.md`,
  `design/constraints.md`, the first topic door
  (`design/{plan.topic}.md`), `design/routes.yaml`, the code
  map, the tunables facade, the refs and benchmarks
  conventions, and the core protocol docs.
{operating_line}
- Actor surfaces: {surfaces_line}.{routes_block}
- Code roots: {roots_line}.
- Opt-in modules: {module_line}.{scenario_line}{engine_line}
- Generated surfaces, through their owning commands: the
  roadmap (`doc roadmap init`, rendered by `doc roadmap
  render`), the start-here task and the task index
  (`doc task new`), and the CI wiring (`setup ci`).
- The changelog scheme: `changelog/unreleased/` for the
  entries, and `changelog/README.md` — the scheme's local
  record, create-once like this file.
- The run's finishing checks (`prove load-graph`,
  `doc code-map check`, `doc task check`,
  `doc roadmap check`, `setup ci --check`): <their verdicts,
  copied from the run's output by the session that ran it>.

<What the project configures from here — surfaces adopted,
declarations made, the GameRight version in use — is added
to this section as it lands.>

## What was deliberately skipped, and why

{skipped_block}

## Layout seams found

- <Where the repo's shape and the kit's assumptions met
  awkwardly, and how each was answered: declared, moved, or
  left standing on purpose. A fresh tree has none yet; the
  project's start here.>
{platform_section}{scenario_section}{engine_section}
## Proof record

<!-- gameright-proof:start -->
Not yet recorded. The first session runs the closing
checks in full (docs/adopting.md, "Check your adoption"),
then `gameright setup proof --record` writes this block:
each check's verdict and input fingerprint, kept by the
tool between these markers. Returning sessions run
`gameright setup proof --check` first and re-run only
the steps it names — a proved step whose inputs have
not changed is not run again.
<!-- gameright-proof:end -->
"""


def _create_once_files(plan: _Plan) -> dict[str, str]:
    """The create-once files (issue #234): rendered like the
    authored files, but the run treats them by the create-once
    discipline — written only when absent, never compared,
    never overwritten, never a conflict."""
    return {
        CHANGELOG_README_REL: _changelog_readme(),
        SETUP_NOTES_REL: _setup_notes(plan),
    }
