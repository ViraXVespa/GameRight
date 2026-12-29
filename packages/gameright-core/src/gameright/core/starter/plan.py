from __future__ import annotations
from gameright.core import protocolsrc
from .. import (
    cisetup,
    enginefact,
    memberplace,
    platformfact,
    routegen,
    scenarioprofile,
    skillplace,
)
from ..routedecl import Profile, Route, declared_routes
from .constants import STARTER_BEGIN, STARTER_END


# ---------------------------------------------------------------------------
# the plan: what a lay-down writes, as data before it touches the tree
# ---------------------------------------------------------------------------


class _Plan:
    """One lay-down's facts: the recorded answers and selections
    every template is rendered from."""

    def __init__(self, *, topic: str, surfaces: list[str], code_roots: list[str],
                 modules: list[str], languages: list[str], machines: list[str],
                 tool_areas: list[str],
                 routes: list[Route] | None = None,
                 profiles: list[Profile] | None = None,
                 scenario: str | None = None,
                 engine: str | None = None,
                 posture: scenarioprofile.Posture = scenarioprofile.DEFAULT_POSTURE,
                 posture_named: bool = False):
        self.topic = topic
        self.surfaces = surfaces
        self.code_roots = code_roots
        self.modules = modules
        self.languages = languages
        self.machines = machines
        self.tool_areas = tool_areas
        self.routes = routes or []
        self.profiles = profiles or []
        # The effective scenario profile (issue #556): the
        # run's --scenario when named, else the profile the
        # tree already records; None is no profile — the
        # plain shape, exactly as before profiles existed.
        self.scenario = scenario
        # The tree's engine fact (issue #949): the run's
        # --engine when named, else the engine the tree
        # already records; None is no fact — the surfaces
        # read the tree's content, exactly as before the
        # record existed. The fact renders into the notes
        # frame only; it drives no defaults.
        self.engine = engine
        # The effective posture (issue #944): the run's
        # named states where named, else the tree's recorded
        # posture; posture_named says the run named at least
        # one of the two keys, which is what makes the run a
        # posture-recording (or posture-changing) act.
        self.posture = posture
        self.posture_named = posture_named
        # Route-family files already standing in the tree that
        # this declaration does not render (issue #557 S2):
        # build_starter fills this in before the index renders,
        # so the protocol index stays truthful about them.
        self.standing: tuple[str, ...] = ()

    def has(self, module: str) -> bool:
        return module in self.modules

    @property
    def cloud(self) -> bool:
        """The Cloud preset is among the declared routes — the
        trigger for the Maintenance charter (issue #557 S2): the
        constitution is the Cloud route's maintenance charter,
        laid down only for trees that declare the route."""
        return any(route.preset == "cloud" for route in self.routes)

    def route_file(self, name: str) -> str:
        return f"protocol/route-{name}.md"

    def operator_file(self, name: str) -> str:
        """A human profile's operator doc (issue #950)."""
        return f"protocol/operator-{name}.md"

    def session_file(self, surface: str) -> str:
        return f"protocol/session-{surface}.md"


def _agents_section(plan: _Plan) -> str:
    """The starter's marked section of the root AGENTS.md: the
    actor/path table, the boot set, the Need → File table, and
    the two folders' pointer in the prescribed three sentences."""
    rows = [
        "| Any agent, on the default path | No route or surface "
        "names you | `protocol/work-cycle.md` |"
    ]
    for surface in plan.surfaces:
        target = plan.session_file(surface) if plan.has("sessions") else "protocol/work-cycle.md"
        rows.append(
            f"| The {surface} surface | The session was opened as "
            f"the {surface} surface | `{target}` |"
        )
    route_files = {plan.route_file(route.name) for route in plan.routes}
    for route in plan.routes:
        rows.append(routegen.route_row(route))
    for profile in plan.profiles:
        rows.append(routegen.profile_row(profile, route_files))
    if plan.cloud:
        rows.append(
            "| The Maintenance (size and clutter work only) | It is "
            "chartered for a size or clutter job under the Cloud "
            "route | `protocol/maintenance.md` |"
        )
    paths = "\n".join(rows)
    addenda = "".join(
        f"\n**{profile.name} addendum.** {profile.addendum}\n"
        for profile in plan.profiles
        if profile.addendum
    )
    unsure = (
        "\nIf no row matches you, ask — and until you are told, "
        "work as the Web route would: hand over artefacts, do not "
        "touch the tree.\n"
        if plan.routes else ""
    )
    owner_line = protocolsrc.ownership_line(protocolsrc.DEFAULT_OWNER)
    return f"""{STARTER_BEGIN}
{owner_line}
Inside a settled design an agent decides freely; anything unsettled is asked first and waits for the answer. This applies to every surface, including desks.

## Working in this repo — the design/protocol system

| Who is acting | Recognize | Start from |
|---|---|---|
{paths}
{addenda}{unsure}
Boot with this file, your path file, `protocol/agent-protocol.md`
and `design/constraints.md` — nothing else until a route sends
you further. The human topic index is `design/README.md`; it is
not a boot file, and its tables are not read "for context".

| Need | File |
|---|---|
| The plan and its progress | `design/roadmap.yaml` (rendered as `ROADMAP.md`) |
| What the project is | `design/README.md`, then the door it names |
| How work is done here | `protocol/README.md` |
| Which files a system owns | `design/code-map.md` |
| The numbers | `design/tunables.md` |
| Open work | `design/tasks/` |

`design/` holds the settled designs for the project itself —
what it is, how its parts are shaped, and why. `protocol/`
holds how agents work in and around the repo — procedures,
checklists, standing rules. The two never mix in one file: a
doc that does both is two docs waiting to be split. Agent
navigation is `design/routes.yaml` alone — a door's Job table
may name its own siblings, and nothing else names doc paths;
there is no "see also".
{STARTER_END}"""
