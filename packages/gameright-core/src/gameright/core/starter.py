"""``gameright setup starter``: lay down the design/protocol starter.

The design-documentation system (docs/doc.md) was, until this
command, prose prescription plus à-la-carte surfaces an adopter
authored by hand — issue #139's gap 1: "no lay-down starter
exists." This command is the lay-down. It writes the minimal
core the #139 proposal specifies (approved by Vira, 2026-12-09)
into a target tree:

- the slim root ``AGENTS.md`` router section (merged into an
  existing root file between markers, never blindly replaced);
- the two indexes, in the shapes docs/doc.md prescribes —
  ``design/README.md`` (human topic index, explicitly not a
  boot file) and ``protocol/README.md``;
- the first design docs: overview, constraints, one topic door;
- ``design/routes.yaml``, the routing skeleton, preserving the
  demo's role taxonomy (boot / requires / indexes / doors /
  gates / recipes / worker jobs / skills / human / exemptions /
  conflicts / boot maxima / fetch bans) in the block style the
  routes subset parser reads — and written in the carried form
  (issue #1232): every door states its jobs, filled where its
  doc divides into parts and stated empty with its reason
  where it does not, and the standing jobs stand in the
  skeleton's worker jobs section when their charter is laid
  down with the run;
- the code map, the tunables facade, the refs and benchmarks
  conventions, and the core protocol docs (working law, work
  cycle, handoff, prove, tools, doc library, release);
- the Refactorer constitution, ``protocol/refactorer.md`` —
  the operating layer the demo's BOT.md chartered and the
  harness audit found missing (issue #274): the chartered
  cutter role (builders never measure), its job table stated
  as goal statements with the serving tools named — in prose
  and as a machine-readable data block in the routes /
  prove-rules subset shape, for the job loop that routes by
  it — and the per-job report format. Since the agent-routes
  programme (issue #557, slice S2) the constitution is the
  Cloud route's maintenance charter: it is laid down only
  when the tree declares the cloud route — a tree that does
  not declare Cloud receives no Refactorer fixture;
- the agent routes and profiles the run is given
  (``--route`` / ``--agent``, issue #557 slice S2): one
  ``protocol/route-<route>.md`` per declared route, rendered
  from the route model (routegen.py) in generic capability
  language; per profile, its incorporation files (a frame at
  each declared path) and its human-side setup doc,
  ``protocol/agent-<name>-setup.md`` — or, for a profile
  declaring ``operator: human`` (issue #950), its operator
  doc ``protocol/operator-<name>.md`` in operator voice;
  the routes and profiles are recorded under the boot
  section of ``design/routes.yaml``, the one declaration
  home the readers (routedecl.py) validate;
- the usage scenario the run is given (``--scenario``,
  issue #556): one of the profiles docs/setup.md states
  (``shared`` — several people and agents work in the repo
  at once; ``solo`` — one operator). The profile is a plan
  input like the routes: the shared profile lays its
  coordination modules (``sessions``, ``worker``,
  ``automation``) by default, the solo profile pre-fills
  the coordination layer's deliberate skips, and the
  profile is recorded in ``SETUP_NOTES.md`` as data — a
  machine-kept block between the ``gameright-scenario``
  markers (scenarioprofile.py) that ``setup proof``'s
  closing set and ``setup ci``'s check set read back. A
  recorded profile supplies the run's defaults until a
  run names another; naming another is the profile
  change — the module set changes with it, so the change
  takes the deliberate path every set change takes (the
  differing files refused over, ``--force`` replacing
  them), the block is rewritten in the run that lands
  it, and the change re-opens exactly the setup steps
  the new profile's set adds or drops. A run that names
  no scenario on a tree that records none lays down
  exactly the plain shape — the profile is never assumed;
- the engine the run names (``--engine``, issue #949):
  one of the stated engines (``godot``, ``other``,
  ``none``), recorded in ``SETUP_NOTES.md`` as data — a
  machine-kept block between the ``gameright-engine``
  markers (enginefact.py), beside the scenario block, in
  the platform fact's form (platformfact.py, issue #946).
  The fact carries no module set and opens no steps: it
  is the tree's declaration of which engine it serves,
  read by the surfaces whose behaviour differs by engine
  so they can say which engine they took — the recorded
  fact when one stands, the tree-content detection (a
  ``project.godot`` at the root) when none does. A run
  that names no engine records none and assumes none;
- ``design/prove_rules.yaml``, the prove umbrella's
  selection declared as the tree's own data (issue #277),
  with the default selection written out in full, so the
  selection a tree runs is the selection it can read;
- the changelog scheme's directory, ``changelog/unreleased/``,
  its local record ``changelog/README.md``, and the setup's
  own record, ``SETUP_NOTES.md`` — the two create-once files,
  governed by the fourth discipline below.

Plus the opt-in modules of #139's menu, each individually
selectable with ``--module``: nothing unselected is written,
routed, or indexed.

Five disciplines govern the whole run:

- **Generated files come from their owning commands, never
  from static starter text.** The roadmap is created by
  ``gameright doc roadmap init`` and rendered by its
  ``render``; the task surface by ``gameright doc task new``
  (which is also what creates ``design/tasks/`` and its
  generated index); the CI wiring by ``gameright setup ci``
  (called directly — same package). The dispatches go through
  the CLI itself, the path a user takes, exactly as
  ``setup ci``'s auto-render runner dispatches its renders.
  Because the starter orchestrates the doc toolset's
  generators, it refuses in plain words, before writing
  anything, when that toolset is not installed.
- **No silent overwrite.** Every authored file is compared
  before anything is written: a file that already exists with
  different content is a plain-words refusal naming all of
  them (``--force`` overwrites deliberately). ``AGENTS.md``
  is the one merge: the starter owns a marked section inside
  it and appends or (with ``--force``) replaces only that
  section. The root ``README.md`` is likewise only ever
  merged — the roadmap markers are added when absent, its
  prose is never the starter's to rewrite.
- **Two files are create-once, never managed** (issue #234).
  ``changelog/README.md`` (the changelog scheme's local
  record: the entry scheme and the version anchor) and
  ``SETUP_NOTES.md`` (the setup's record of itself) both
  exist to be edited by the adopter after lay-down — the
  notes record the actual setup; the anchor moves at the
  project's own releases. So they stand outside the
  comparison above entirely: written only when absent,
  reported by name when present, and never compared,
  overwritten or refused over on any re-run — ``--force``
  does not reach them either. The starter's ownership of
  them ends at their creation; its closing accounting checks
  their presence, never their content.
- **An existing design corpus is classified before anything
  is proposed.** A tree whose ``design/`` or ``protocol/``
  already holds docs the starter did not write is not a
  lay-down candidate: the run refuses and points at
  ``--classify``, which prints the classification worksheet
  (current path, routes role, header status, functional
  class, proposed destination) and writes nothing. That is
  #139's migration rule: worksheet first, moves later, by
  hand, with the worksheet in view.
- **The starter creates its own root** (issue #567). Root
  resolution demands a project marker, and this command is
  the one that creates the markers: run bare in an empty
  directory — the documented clean case — no root resolves
  from the working directory's ancestors, so the working
  directory itself is the root and the run says so on its
  face. Every other command keeps the plain no-root
  refusal; the fallback is this handler's alone, it is the
  caller's own directory (never an invented parent — the
  #137 lesson stands), and it changes only where the
  lay-down anchors, never what it writes.

The run finishes by proving its own work: the prescribed
checks (``prove load-graph``, ``doc code-map check``,
``doc task check``, ``doc roadmap check``, ``setup ci
--check``) run over the laid-down tree and their verdicts are
reported; a starter whose output fails its own checkers has
failed, whatever it wrote. The CI wiring is generated by
``setup ci`` and includes the load-graph and task jobs
(the surfaces cisetup grew for this), so the routing check
runs in CI from day one — the demo's checker had no automated
trigger, and its enforcement was prose (issue #141).

Status vocabulary, per docs/doc.md and issue #141's lesson:
kind and lifecycle are separate axes, each a closed set
declared in the folder indexes — kinds in the doc headers
(``current plan`` / ``index`` / ``record`` for design,
``protocol`` by folder for protocol), lifecycle
(``settled`` / ``in build`` / ``open``) in the indexes'
tables and the protocol docs' Status lines. Templates carry
prompts, never invented project content: placeholders name
the decisions the owner still has to make.
"""
from __future__ import annotations

from gameright.core import protocolsrc

import io
import re
import tempfile
from datetime import date
from pathlib import Path

from . import (
    cisetup,
    enginefact,
    memberplace,
    platformfact,
    routegen,
    scenarioprofile,
    skillplace,
)
from .agentroutes import PRESETS, RouteError
from .found import (
    Found,
    _missing_root,
    _rel,
    _root,
    _tree_root_from,
    github_stand_down,
    read_only_stand_down,
    read_routes,
)
from .registry import load_registry
from .routedecl import Profile, Route, declared_routes
from .skillplace import PlacementError
from .skills import SkillError
from .doclayout import canonical_rel, relocate_rel, relocate_text, tree_path

# The commands the starter orchestrates: the roadmap and task
# generators. Without them the starter cannot keep its
# no-static-copies rule, so their absence is a refusal, not a
# degraded run.
REQUIRED_COMMANDS = ("doc roadmap", "doc task")

STARTER_BEGIN = "<!-- gameright-starter:begin -->"
STARTER_END = "<!-- gameright-starter:end -->"
ROADMAP_BEGIN = "<!-- roadmap:begin -->"
ROADMAP_END = "<!-- roadmap:end -->"

AGENTS_REL = "AGENTS.md"
README_REL = "README.md"
UNRELEASED_REL = "changelog/unreleased"
CHANGELOG_README_REL = "changelog/README.md"
SETUP_NOTES_REL = "SETUP_NOTES.md"

# The version a new project's line starts at — the anchor the
# laid-down changelog/README.md records. The house's new lines
# begin at 0.1.0: GameRight's own restart did, and the game
# versions from it.
STARTING_VERSION = "0.1.0"

# The starter task: the one piece of work every adopting tree
# genuinely has. Creating it through `doc task new` is also
# what materialises design/tasks/ and its generated index —
# the starter writes no task file by hand.
STARTER_TASK_ID = "start-here"
STARTER_TASK_TITLE = (
    "Make the starter yours: answer the overview, constraints "
    "and first-topic prompts"
)

# Doc folders whose contents are not the lay-down's business:
# task files belong to the task command, refs are per-task
# evidence, changelog notes belong to the changelog scheme.
# (prove load-graph exempts the same three.)
CORPUS_EXEMPT_PREFIXES = ("design/tasks/", "design/refs/", "design/changelog/")

KEBAB_RE = re.compile(r"[a-z0-9][a-z0-9-]*$")

# The opt-in module menu (issue #139's table): name -> the
# one-line description the refusal for an unknown name lists.
MODULES = {
    "graph": "protocol/load-graph.md — the human sketch of the routing graph and its citation rules",
    "sessions": "protocol/session-<surface>.md — one entry doc per recorded agent surface",
    "phases": "phase siblings for each session doc (discuss / plan / implement / verify); includes sessions",
    "worker": "protocol/worker.md + protocol/worker-jobs/ — a restricted worker's constitution and job charters",
    "language": "protocol/language-<name>.md — one language-law doc per --language",
    "refactor": "protocol/refactor.md — the code/doc split-and-move recipe",
    "tools-code-map": "design/tools-code-map.md — a second code map for the project's own tools",
    "tool-catalogues": "protocol/tools-<area>.md — one tool job catalogue per --tool-area",
    "machine": "protocol/machine-<name>.md — one machine/runner protocol per --machine",
    "media": "protocol/media-generation.md — isolation and review gates for generated media",
    "coverage": "protocol/coverage.md — a phase/acceptance checklist separate from constraints",
    "freeze": "protocol/freeze.md — governance for a frozen or maintenance-only tree",
    "archives": "design/archives.md — the catalogue of historical builds/artifacts by pinned commit",
    "automation": "protocol/automation.md — the protocol for scheduled jobs and local-model automation",
    "skills": "protocol/skills.md — how role workflows are packaged as reusable skills",
}

# Modules whose files are named from a parameter: module ->
# (arg name, the files' naming pattern in words). Selecting one
# without its parameter is a plain-words refusal before writing.
MODULE_PARAMS = {
    "language": ("language", "one protocol/language-<name>.md per language"),
    "machine": ("machine", "one protocol/machine-<name>.md per machine"),
    "tool-catalogues": ("tool-area", "one protocol/tools-<area>.md per tool area"),
}

PHASES = ("discuss", "plan", "implement", "verify")


def _title(slug: str) -> str:
    return slug.replace("-", " ").capitalize()


# The Decided record every protocol doc ends with — the shape
# docs/doc.md prescribes. gameright.doc.scaffold's protocol doc
# ends with the same record and imports it from here, so the
# wording lives in one place.
_DECIDED_SECTION = (
    "\n"
    "## Decided\n"
    "\n"
    "- <YYYY-MM-DD> — <the decision this doc rests on, and who "
    "made it. Delete this section if the doc rests on no dated "
    "owner decision.>\n"
)


def _protocol_doc(title: str, read_when: str, body: str) -> str:
    """A protocol doc in the prescribed shape (docs/doc.md): title,
    Status line carrying the lifecycle, Read when, plain-words
    body, and the Decided record the doc rests on."""
    return (
        f"# {title}\n"
        "\n"
        "Status: open — decided by <the project owner>, <YYYY-MM-DD>\n"
        f"Read when: {read_when}\n"
        "\n"
        f"{body.rstrip()}\n"
        + _DECIDED_SECTION
    )


def _design_doc(title: str, read_when: str, body: str, *, kind: str = "current plan",
                code: str | None = None) -> str:
    """A design doc with the demo's header: kind in the Status
    line, the Read when trigger, the optional Code trace line."""
    lines = [f"# {title}", "", f"Status: {kind}", f"Read when: {read_when}"]
    if code is not None:
        lines.append(f"Code: {code}")
    lines += ["", body.rstrip(), ""]
    return "\n".join(lines)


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
        trigger for the Refactorer charter (issue #557 S2): the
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
            "| The Refactorer (size and clutter work only) | It is "
            "chartered for a size or clutter job under the Cloud "
            "route | `protocol/refactorer.md` |"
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


def _routes_text(plan: _Plan) -> str:
    """The routes.yaml skeleton: the demo's role taxonomy in the
    block style the subset parser reads, with the plan's recorded
    facts filled in. The map is written in the carried form
    (issue #1232): every door states its jobs — filled where the
    door's doc divides into parts, stated empty with its reason
    where it does not — and the standing jobs stand in the
    worker_jobs section when their charter is laid down with
    the run. Only fields a GameRight checker or command
    reads — or that name a file it existence-checks — are
    declared; the rest of the demo's machinery (verification
    attachments and the like) is deliberately not copied as
    decorative YAML."""
    out: list[str] = [
        "# The routing graph: agent navigation for this tree's design",
        "# and protocol docs — who reads what, when. Machine-readable",
        "# truth; the human sketch is the `graph` starter module's",
        "# protocol doc. Written by `gameright setup starter`; kept",
        "# by hand from here.",
        "version: 1",
        "",
    ]
    if plan.code_roots:
        roots = ", ".join(plan.code_roots)
        out += [
            "# Where the project's own code lives: the live set the",
            "# code map, the file caps and the lint group read.",
            f"code_roots: [{roots}]",
            "",
        ]
    out += [
        "boot:",
        "  owner: the project owner",
        "  agents: AGENTS.md",
        "  paths:",
        "    default: protocol/work-cycle.md",
    ]
    for surface in plan.surfaces:
        if plan.has("sessions"):
            out.append(f"    {surface}: {plan.session_file(surface)}")
    if plan.routes or plan.profiles:
        out += [
            "  # The agent routes and profiles this tree works",
            "  # under (issue #557): a route is a capability",
            "  # vector — a preset by name, a custom route as its",
            "  # four values; a profile rides a route and declares",
            "  # its facts. The model is the routes page of",
            "  # GameRight's own documentation; the read",
            "  # `gameright doc routes` renders this declaration.",
        ]
        out += routegen.boot_decl_lines(plan.routes, plan.profiles)
    out += [
        "",
        "requires:",
        "  default:",
        "    - protocol/agent-protocol.md",
        "    - design/constraints.md",
        "",
        "indexes:",
        "  topics: design/README.md",
        "  protocol: protocol/README.md",
        "  live: design/code-map.md",
        "  numbers: design/tunables.md",
        "  benchmarks: state/benchmarks/README.md",
    ]
    if plan.has("graph"):
        out.append("  graph: protocol/load-graph.md")
    if plan.has("tools-code-map"):
        out.append("  tools_live: design/tools-code-map.md")
    if plan.has("archives"):
        out.append("  archives: design/archives.md")
    out += [
        "",
        "# doors: one per design doc — the doc is the room, and",
        "# the door is how the tools name it. jobs: every door",
        "# carries its own — a job names a part of the door's",
        "# system and the doc that carries that part (the door's",
        "# own doc, or the part's own file), and door.job is the",
        "# address the tools resolve: the packet, the verdict",
        "# and the batch key on it. A door whose doc is one",
        "# indivisible body states jobs: {} with its reason at",
        "# its entry, rather than inventing parts.",
        "doors:",
        "  overview:",
        "    file: design/overview.md",
        '    read_when: "project purpose, scope, principles, non-goals"',
        "    # jobs: none — one body, read whole — its questions are answered in place, not divided into jobs.",
        "    jobs: {}",
        f"  {plan.topic}:",
        f"    file: design/{plan.topic}.md",
        f'    read_when: "<the triggers for {_title(plan.topic)} — the owner replaces these with the real ones>"',
        "    # jobs: none — a frame, not yet a design — its jobs are the owner's to name as the design takes shape.",
        "    jobs: {}",
        "",
        "gates:",
        "  agent_protocol:",
        "    file: protocol/agent-protocol.md",
        "    when: starting_or_resuming_work",
        "  prove:",
        "    file: protocol/prove.md",
        "    when: choose_run_or_report_a_proof",
        "  tools:",
        "    file: protocol/tools.md",
        "    when: pick_run_add_or_document_a_tool",
        "  doc_library:",
        "    file: protocol/doc-library.md",
        "    when: scripted_doc_or_map_edit",
        "  handoff:",
        "    file: protocol/handoff.md",
        "    when: survey_handoff_or_resume",
        "  release:",
        "    file: protocol/release.md",
        "    when: ship_or_release_a_version",
    ]
    if plan.cloud:
        out += [
            "  refactorer:",
            "    file: protocol/refactorer.md",
            "    when: size_or_clutter_work_is_assigned_or_reported",
        ]
    module_gates: list[tuple[str, str, str]] = []
    if plan.has("refactor"):
        module_gates.append(("refactor", "protocol/refactor.md", "splitting_or_moving_code"))
    if plan.has("worker"):
        module_gates.append(("worker", "protocol/worker.md", "a_restricted_worker_is_running"))
    for name in plan.languages:
        module_gates.append((f"language_{name}", f"protocol/language-{name}.md", f"editing_{name}_code"))
    for name in plan.machines:
        module_gates.append((f"machine_{name}", f"protocol/machine-{name}.md", f"work_runs_on_{name}"))
    if plan.has("media"):
        module_gates.append(("media_generation", "protocol/media-generation.md", "generating_or_reviewing_media"))
    if plan.has("coverage"):
        module_gates.append(("coverage", "protocol/coverage.md", "judging_phase_or_release_acceptance"))
    if plan.has("freeze"):
        module_gates.append(("freeze", "protocol/freeze.md", "this_tree_is_frozen_or_maintenance_only"))
    if plan.has("automation"):
        module_gates.append(("automation", "protocol/automation.md", "a_scheduled_job_or_local_model_runs"))
    if plan.has("skills"):
        module_gates.append(("skills", "protocol/skills.md", "packaging_a_role_workflow_as_a_skill"))
    for gate, file, when in module_gates:
        out += [f"  {gate}:", f"    file: {file}", f"    when: {when}"]
    out += [
        "",
        "recipes: {}",
    ]
    if plan.cloud:
        # The constitution is laid down with this run, so its
        # charter stands in the tree and the standing jobs stand
        # in the map against it — rendered from REFACTORER_JOBS,
        # the same source the constitution's own tables render
        # from, so the map and the charter cannot disagree.
        out += [
            "# worker_jobs: the standing maintenance jobs — the",
            "# sweeps that keep this tree's shape honest, run as",
            "# chartered jobs by a session that did not build what",
            "# it cuts, and never building. Each names its charter",
            "# doc; a job's goal and its tools stand stated in",
            "# the charter. Named by their function, as one",
            "# standing-jobs class.",
            "worker_jobs:",
            *(
                f"  {job_id}: protocol/refactorer.md"
                for job_id, _goal, _tools in REFACTORER_JOBS
            ),
        ]
    else:
        # No cloud route: no constitution is laid down, so no
        # charter stands in the tree for the standing jobs to
        # name — and the skeleton declares no doc the tree does
        # not carry. The section states its reason instead of
        # standing silently empty.
        out += [
            "# worker_jobs: the standing maintenance jobs stand",
            "# here when their charter does — the charter is the",
            "# cloud route's lay-down, and this tree declares no",
            "# cloud route, so no charter stands for them to name.",
            "worker_jobs: {}",
        ]
    out += [
        "skills: {}",
        "",
        "human:",
        "  - README.md",
        "",
        "exempt:",
        "  - design/changelog/",
        "  - design/refs/",
        "  - design/tasks/",
        "",
        "# The three buckets below are enforced by the routing",
        "# check (the prove group's graph check) when declared",
        "# (issue #187): an absent or empty bucket is",
        "# not judged. conflicts_with names doors, jobs, gates or",
        "# routed docs that must never be read together — a pair",
        "# whose read_when triggers share a content token fails.",
        "# boot_max caps what one boot path may send its reader to:",
        "# each entry lists the boot doc itself, the agents file,",
        "# and every doc that path's boot may open. fetch_ban bans",
        "# phrases in the named doc.",
        "conflicts_with: {}",
        "boot_max: {}",
        "fetch_ban: {}",
        "# Byte budgets for the boot files, enforced by the",
        "# same check when declared: a per-file cap for",
        "# every boot_max file (or its name in unbudgeted), and",
        "# summed caps for sets of files read together.",
        "# boot_budgets:",
        "#   files:",
        "#     AGENTS.md: 4000",
        "#   sets: {}",
        "#   unbudgeted: []",
        "",
    ]
    return "\n".join(out)


def _design_index(plan: _Plan) -> str:
    """design/README.md in the prescribed shape: intro, the
    two-axis status key, house rules, the foundation table, the
    When → File topic table, and the boundary section."""
    extra_foundation = ""
    if plan.has("tools-code-map"):
        extra_foundation += (
            "| design/tools-code-map.md | The second code map: the "
            "project's own tools, one row per system |\n"
        )
    if plan.has("archives"):
        extra_foundation += (
            "| design/archives.md | The catalogue of historical "
            "builds and artifacts, by pinned commit |\n"
        )
    return f"""# Design index

Status: index

The human index of `design/`: what the project is — its settled
designs, its plan, its numbers. This file is the topic index
only: it is not a boot file, and no session opens its tables
"for context". Agents are routed by `AGENTS.md` and
`design/routes.yaml`; this index is for humans and for topic
discovery.

## Status key

Two axes, kept separate — a doc's *kind* (what it is) and its
*lifecycle* (where it stands). Neither is free text: both
vocabularies are closed, declared here and in
`protocol/README.md` and nowhere else, so a new word is a
deliberate amendment to this key, never a drift.

Kinds (the `Status:` header in a design doc): `current plan`
(a design the project is building to), `index` (a front door
like this one), `record` (a measured or decided record of
what happened).

Lifecycle (the Status column in this index's tables):
`settled` (decided and in force), `in build` (decided, being
built), `open` (questions still the owner's to answer).

## House rules

- One concern per file. A design doc that grows a procedure —
  how agents build, run or check the thing — splits that part
  into `protocol/`; the two folders never mix in one file.
- An unmade owner decision stays an open question in the doc,
  never an agent-filled assumption.
- Numbers live in `design/tunables.md`, not in prose.
- Every design doc is routed in `design/routes.yaml`, and the
  routing is checked (`gameright prove load-graph`) — in CI,
  not by memory.
- The code map is patched in the same change as the code it
  maps.

## Foundation documents

| Doc | What it is |
|---|---|
| design/overview.md | The project's purpose, scope, principles and open questions |
| design/constraints.md | The hard constraints a change may not cross |
| design/routes.yaml | The routing graph: the machine-readable map of these docs |
| design/code-map.md | One row per system, naming its live files |
| design/tunables.md | The numbers layer |
| design/roadmap.yaml | The plan (the source; rendered as `ROADMAP.md`) |
| design/tasks/ | One file per open task, with a generated index |
| state/benchmarks/README.md | Measured records and their provenance rules |
| design/refs/README.md | The task-reference convention |
{extra_foundation}
## Topics

| When the work is about… | File |
|---|---|
| project purpose, scope, principles | design/overview.md |
| <the triggers for {_title(plan.topic)} — the owner replaces these> | design/{plan.topic}.md |

## What does not live here

- `protocol/` — how agents work: procedures, checklists,
  standing rules. Its own index is `protocol/README.md`.
- `changelog/` — the release record: one entry per change
  under `changelog/unreleased/`, assembled into the record by
  `gameright doc changelog`. A record, not design.
- `ROADMAP.md` and `roadmap-badge.json` — generated from
  `design/roadmap.yaml` by `gameright doc roadmap render`;
  never edited by hand.
- <Any neighbouring doc system the project already keeps — a
  legacy `docs/` tree, a decisions log — named here by the
  owner, with the path a note takes to be promoted into
  `design/` when it earns one.>
"""


def _classification_rows(plan: _Plan) -> list[tuple[str, str, str]]:
    """(file, class, kept by) for every file the starter lays
    down — the authored / generated / tool-maintained /
    CI-derived map the protocol index carries."""
    rows = [
        ("AGENTS.md (the starter section)", "authored", "the project; the section by `setup starter`"),
        ("README.md (the roadmap markers)", "authored", "the project; the block between the markers by `doc roadmap render`"),
        ("design/README.md", "authored", "the project"),
        ("design/overview.md", "authored", "the project"),
        ("design/constraints.md", "authored", "the project"),
        ("design/routes.yaml", "authored", "the project, in the same change as the docs it routes"),
        ("design/prove_rules.yaml", "authored", "the project, in the same change as the checks it retunes"),
        (f"design/{plan.topic}.md", "authored", "the project"),
        ("design/code-map.md", "tool-maintained", "new system rows written into the table; membership by `doc code-map patch`, in the same change as the code"),
        ("design/tunables.md", "tool-maintained", "`doc tunable set/add`, one row at a time"),
        ("design/refs/README.md", "authored", "the project"),
        ("state/benchmarks/README.md", "authored", "the project; the records it indexes are measured, not written from memory"),
        ("design/roadmap.yaml", "tool-maintained", "`doc roadmap` (init / pillar / milestone / add / set)"),
        ("ROADMAP.md", "generated", "`doc roadmap render` — never edited by hand"),
        ("roadmap-badge.json", "generated", "`doc roadmap render` — never edited by hand"),
        ("design/tasks/<id>.md", "tool-maintained", "`doc task new/update/done`"),
        ("design/tasks/README.md (the index block)", "generated", "`doc task` — the block between its markers"),
        ("protocol/README.md", "authored", "the project"),
        ("protocol/*.md", "authored", "the project"),
        ("changelog/unreleased/<entry>.md", "authored", "whoever makes the change the entry records"),
        ("CHANGELOG.md", "generated", "`doc changelog assemble`, at release time"),
        ("changelog/README.md", "create-once", "`setup starter` writes it once, at lay-down; the project owns it from then on — never compared or replaced on re-runs"),
        ("SETUP_NOTES.md", "create-once", "`setup starter` writes the skeleton once, at lay-down; the project keeps it as the setup's record"),
        (".github/workflows/gameright.yml", "tool-maintained", "`setup ci` generates it; the project owns it thereafter"),
        ("the checks' verdicts", "CI-derived", "the workflows above, on every pull request"),
    ]
    if plan.cloud:
        rows.append((
            "protocol/refactorer.md", "authored",
            "the project — amended by decision, never by drift; its job table's data block is the part a job loop reads",
        ))
    for route in plan.routes:
        rows.append((
            plan.route_file(route.name), "authored",
            "the project; rendered by `setup starter` from the route declaration in `design/routes.yaml`",
        ))
    for profile in plan.profiles:
        doc_rel = (
            plan.operator_file(profile.name) if profile.human
            else f"protocol/agent-{profile.name}-setup.md"
        )
        rows.append((
            doc_rel, "authored",
            "the project; rendered by `setup starter` from the profile declaration in `design/routes.yaml`",
        ))
        for path, _what in profile.files:
            rows.append((
                path, "authored",
                f"the project; the frame by `setup starter` from the {profile.name} profile declaration — its owner section is the project's to complete",
            ))
    return rows


def _standing_covers(rel: str) -> str:
    """The protocol index's Covers line for a route-family file
    left standing by an earlier declaration (issue #557 S2):
    the file exists, so the index names it — marked as standing
    outside the current declaration, so the tree's own load
    graph stays truthful until the owner deletes it or declares
    the route or profile that renders it again."""
    if rel == "protocol/refactorer.md":
        return ("The Refactorer constitution — left standing: "
                "the current declaration does not render it")
    name = rel.removeprefix("protocol/").removesuffix(".md")
    if name.startswith("route-"):
        return (f"The {name[len('route-'):]} route's protocol — "
                "left standing: the current declaration does not "
                "render it")
    if name.startswith("agent-") and name.endswith("-setup"):
        return (f"Setting up the {name[len('agent-'):-len('-setup')]} "
                "agent — left standing: the current declaration "
                "does not render it")
    if name.startswith("operator-"):
        return (f"Operating as the {name[len('operator-'):]} human "
                "operator — left standing: the current declaration "
                "does not render it")
    if name.startswith("session-"):
        return (f"The {name[len('session-'):]} surface's session "
                "entry — left standing: the current selection "
                "does not render it")
    if name == "worker":
        return ("The restricted worker's constitution — left "
                "standing: the current selection does not render it")
    if name == "automation":
        return ("Scheduled jobs and local-model automation — left "
                "standing: the current selection does not render it")
    return ("A protocol doc — left standing: the current "
            "selection does not render it")


def _state_index() -> str:
    """state/README.md: the front page of the current-state folder."""
    return (
        "# State\n\n"
        "Where this project stands now, and where that differs from "
        "the design of record, plus benchmark results. A state page "
        "describes the present; it is not a history of changes.\n\n"
        "- `design/` holds the settled record: what the project is and why.\n"
        "- `protocol/` holds agent procedures, step by step.\n"
        "- `docs/` holds the human-readable manuals.\n"
    )


def _protocol_index(plan: _Plan) -> str:
    """protocol/README.md in the prescribed shape: intro naming
    the root AGENTS.md as the entry point, the Doc | Covers |
    Status table (the root file's row included), the status
    key, and the classification map."""
    rows = [
        ("AGENTS.md", "The root router: actor paths, the boot set, the need-to-file table", "open"),
        ("protocol/agent-protocol.md", "The core working law: authority, scope, open questions, honest reporting", "open"),
        ("protocol/work-cycle.md", "The work cycle and the context-break rule", "open"),
        ("protocol/slice-cycle/1-understand.md", "The work cycle: 1. Understand (Gather)", "open"),
        ("protocol/slice-cycle/2-prepare-and-implement.md", "The work cycle: 2. Prepare and implement", "open"),
        ("protocol/slice-cycle/context-breaks.md", "The work cycle: context breaks", "open"),
        ("protocol/slice-cycle/permissions-and-questions.md", "The work cycle: permissions and questions", "open"),
        ("protocol/slice-cycle/3-verify.md", "The work cycle: 3. Verify", "open"),
        ("protocol/slice-cycle/4-finish.md", "The work cycle: 4. Finish", "open"),
        ("protocol/handoff.md", "Survey, handoff and resume: the required fields", "open"),
        ("protocol/pc-offload.md", "The local tool workflow: bounded reads, summaries, the staged script runner", "open"),
        ("protocol/surface-local.md", "The Local / Build surface path", "open"),
        ("protocol/surface-cloud.md", "The Cloud / Bot surface path", "open"),
        ("protocol/surface-web.md", "The Web surface path", "open"),
        ("protocol/web-phases.md", "The Web phases", "open"),
        ("protocol/prove.md", "The proof standard: the cheapest check that can falsify the claim", "open"),
        ("protocol/tools.md", "The tool facade: jobs, starting tools, ownership", "open"),
        ("protocol/doc-library.md", "Scripted document edits: the editors, idempotence, refusal before write", "open"),
        ("protocol/release.md", "The release procedure, on GameRight's changelog scheme", "open"),
    ]
    if plan.cloud:
        rows.append(("protocol/refactorer.md", "The Refactorer constitution: the Cloud route's maintenance charter — the chartered cutter role, its job table of goal statements, and the per-job report format", "open"))
    for route in plan.routes:
        rows.append((plan.route_file(route.name), routegen.route_covers(route), "open"))
    for profile in plan.profiles:
        if profile.human:
            rows.append((plan.operator_file(profile.name), routegen.operator_covers(profile), "open"))
        else:
            rows.append((f"protocol/agent-{profile.name}-setup.md", f"Setting up the {profile.name} agent: its incorporation files, permissions and first message — the human's half of the profile", "open"))
    for rel in plan.standing:
        rows.append((rel, _standing_covers(rel), "open"))
    if plan.has("graph"):
        rows.append(("protocol/load-graph.md", "The human sketch of the routing graph and its citation rules", "open"))
    for surface in plan.surfaces:
        if plan.has("sessions"):
            rows.append((plan.session_file(surface), f"The {surface} surface's entry: its boot set and write mechanics", "open"))
            if plan.has("phases"):
                for phase in PHASES:
                    rows.append((f"protocol/session-{surface}-{phase}.md", f"The {surface} surface's {phase} phase", "open"))
    if plan.has("worker"):
        rows.append(("protocol/worker.md", "The restricted worker's constitution: mandate, read set, pass", "open"))
        rows.append(("protocol/worker-jobs/README.md", "The worker job charters and their shape", "open"))
    for name in plan.languages:
        rows.append((f"protocol/language-{name}.md", f"The {_title(name)} language law: types, style, warnings", "open"))
    if plan.has("refactor"):
        rows.append(("protocol/refactor.md", "The split-and-move recipe for code and docs", "open"))
    for area in plan.tool_areas:
        rows.append((f"protocol/tools-{area}.md", f"The {_title(area)} tool catalogue", "open"))
    for name in plan.machines:
        rows.append((f"protocol/machine-{name}.md", f"Working on {_title(name)}: inventory, read summaries, write safely", "open"))
    if plan.has("media"):
        rows.append(("protocol/media-generation.md", "Isolation and review gates for generated media", "open"))
    if plan.has("coverage"):
        rows.append(("protocol/coverage.md", "The phase/acceptance checklist", "open"))
    if plan.has("freeze"):
        rows.append(("protocol/freeze.md", "Governance for a frozen or maintenance-only tree", "open"))
    if plan.has("automation"):
        rows.append(("protocol/automation.md", "Scheduled jobs and local-model automation: charters and failure reporting", "open"))
    if plan.has("skills"):
        rows.append(("protocol/skills.md", "How role workflows are packaged as reusable skills", "open"))
    table = "\n".join(f"| {doc} | {covers} | {status} |" for doc, covers, status in rows)
    classes = "\n".join(
        f"| {file} | {kind} | {kept} |" for file, kind, kept in _classification_rows(plan)
    )
    return f"""# Agent protocol

The index of `protocol/`: how agents work in and around this
repo — operating procedures, machine protocols, checklists,
standing working rules. The entry point is the root
`AGENTS.md`; this folder is where protocol detail grows, by
decisions, not by drift. What the project *is* lives in
`design/`; the two never mix in one file.

## Status key

A protocol doc's Status line carries its *lifecycle*, one of
a closed set: `settled` (decided and in force), `in build`
(decided, being built), `open` (questions still the owner's
to answer). A doc's *kind* — procedure, checklist, standing
rule — is a separate axis, stated in its Covers line here;
which folder a doc lives in is decided by what it governs,
never by either axis. The vocabulary is declared here and in
`design/README.md` and nowhere else.

| Doc | Covers | Status |
|---|---|---|
{table}

## What is authored, generated, tool-maintained, create-once, CI-derived

Every file the starter laid down, classified — so nobody
hand-edits a generated file or waits for a tool to maintain
an authored one:

| File | Class | Kept by |
|---|---|---|
{classes}

The starter (`gameright setup starter`) laid this system
down; everything in it is the project's to edit from here.
"""


def _changelog_readme() -> str:
    """changelog/README.md as the starter lays it down: the
    scheme's local record (docs/adopting.md step 3) — the entry
    scheme and the version anchor, in the folder a reader of
    `changelog/` opens first. Create-once: the anchor moves at
    the project's own releases, by the project's own hand, so
    the text tells the adopter how the anchor is picked up and
    that keeping the record true is theirs."""
    return f"""# Changelog

This repo's release record, kept on GameRight's changelog
scheme. The tooling is `gameright doc changelog`; the full
mechanics spec is GameRight's own `changelog/README.md`.
This file is the scheme as this repo runs it — the local
record a reader of this folder finds first. Nothing reads
it: the commands work from the folder and `CHANGELOG.md`
alone, so this record is for the humans and agents who open
the folder.

## The scheme

- Every change lands as one entry file in
  `changelog/unreleased/`, named for the version it will
  release as (`<version>-<slug>.md`), carrying three header
  lines — `bump:` (the compatibility the change declares:
  `major` breaking, `minor` additive, `patch` a fix),
  `ship:` (whether the change affects the project's
  consumers), and `kind:` (its Keep a Changelog category —
  added, changed, deprecated, removed, fixed, or security,
  the group its summary stands under when a release assembles
  it) — a blank line, and a plain-words summary of the change.
- A release assembles the pending entries into
  `CHANGELOG.md` as one new version section, under the
  version the releaser names
  (`gameright doc changelog assemble --version M.m.p`),
  stamps the version
  files it discovers, and deletes the entry files.

## The version anchor

This project's version line starts at **{STARTING_VERSION}**
— the anchor the line starts from. The base the suggestion
reads stands in the newest version heading in
`CHANGELOG.md`, or, while the changelog has no version
heading yet, in the largest `v*` tag. This tree was laid
down before its first release, so the anchor is picked up
like this: give the tree its `CHANGELOG.md` (a title line is
enough — the first assembled section is appended to it), tag
the tree `v{STARTING_VERSION}` when the first release is
cut, and let the first entry carry `reset: {STARTING_VERSION}`
— the releaser then names exactly {STARTING_VERSION} at the
first assembly (`doc changelog assemble --version
{STARTING_VERSION}`), the entry's declaration agreeing with
the name, and every later release is named the same way,
against the newest heading the last one left. An entry's header is its first lines, one
declaration per line, then a blank line and the summary;
the first entry's header reads:

```
bump: patch
ship: yes
kind: added
reset: {STARTING_VERSION}
```

The anchor moves only when the line restarts. A restart is
declared by a `reset:` entry; when one is declared, update
this record in the same change, so the record and the line
never disagree. This file is create-once: the starter wrote
it at lay-down and never compares or replaces it — keeping
it true is the project's, like the record it describes.
"""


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
        operating_line = """- The operating layer: `protocol/refactorer.md`, the
  Refactorer constitution (the chartered cutter role, its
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
                " The Cloud route carries the Refactorer "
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


# The Refactorer's job table (issue #274): the jobs the
# constitution charters, each stated as a goal — the outcome
# sentence that stands true when the job is done — with the
# commands that serve it named under it. The constitution
# renders this table twice from this one source: as prose for
# the reader, and as a data block in the routes / prove-rules
# subset shape for the job loop that routes by it (the loop
# is issue #275's work; the table it reads is laid down
# here). One source, two renderings, so the two can never
# disagree. Job ids are stable: a tree's reports and records
# name jobs by them, so an id, once laid down, is not renamed
# lightly.
REFACTORER_JOBS: tuple[tuple[str, str, tuple[str, ...]], ...] = (
    (
        "size-sweep",
        "Every live source file stands under the ship floor this repo "
        "declares, and every file in the sweep band has been split "
        "wherever whole functions could move without changing behaviour.",
        (
            "gameright prove file-cap",
            "gameright prove script-cap",
            "gameright lint split",
            "gameright look facade",
        ),
    ),
    (
        "extract",
        "Every duplicate the dupes check names has one owner, or stands "
        "confessed in the dupes allowlist with a written why, and the "
        "receiving owner stands under the floor with the moved code "
        "inside it.",
        (
            "gameright prove dupes",
            "gameright prove extract",
            "gameright prove unused",
            "gameright lint split",
        ),
    ),
    (
        "relocate",
        "Every file lives in the folder its owning system claims, and "
        "the code map, the routes and every reference name the tree "
        "as it now stands.",
        (
            "gameright lint move",
            "gameright doc code-map patch",
            "gameright doc code-map check",
        ),
    ),
    (
        "docs-sweep",
        "Every doc stands under the byte budget of its tier, and every "
        "standing rule has exactly one canonical home, with pointers — "
        "never copies — everywhere else.",
        (
            "gameright prove docs-size",
            "gameright prove load-graph",
            "gameright doc patch",
        ),
    ),
    (
        "warnscan",
        "The saved baseline names every warning the tree carries, and "
        "the work leaves no new warning against it — fixed warnings "
        "are reported as fixed, never silently dropped.",
        ("gameright prove warnscan",),
    ),
)


def _job_table_prose() -> str:
    """The job table as the constitution's reader meets it: one
    row per job — the id, the goal statement, the serving
    tools."""
    return "\n".join(
        f"| {job_id} | {goal} | {', '.join(f'`{tool}`' for tool in tools)} |"
        for job_id, goal, tools in REFACTORER_JOBS
    )


def _job_table_data() -> str:
    """The same table as data, in the subset shape
    `gameright.core.found.parse_routes` reads (the shape
    design/routes.yaml and design/prove_rules.yaml are written
    in): a `jobs` mapping of job id to its goal and tools. This
    is the block a job loop parses out of the constitution —
    the prose table above it is for humans, and the two are
    rendered from the same source so they cannot drift."""
    lines = ["jobs:"]
    for job_id, goal, tools in REFACTORER_JOBS:
        lines.append(f"  {job_id}:")
        lines.append(f"    goal: {goal}")
        lines.append(f"    tools: [{', '.join(tools)}]")
    return "\n".join(lines)


def _refactorer_doc() -> str:
    """The Refactorer constitution (issue #274): the demo's
    BOT.md, carried into the starter as this repo's own
    charter — the chartered cutter role and its separation
    from building, the job table of goal statements, the caps
    doctrine, the proof discipline, the hard stops, and the
    per-job report format. Written as the adopting repo's
    constitution, addressed to whatever agent works there —
    not as a description of GameRight."""
    return _protocol_doc(
        "Refactorer constitution",
        "chartered as this repo's Refactorer; assigning, running or reporting size and clutter work",
        f"""The charter of this repo's Refactorer: the one role
that owns size and clutter here. This constitution is the
maintenance charter the Cloud route carries
(`protocol/route-cloud.md`) — the demo harness kept it as
its BOT.md, with the role named Grok Bot, the Refactorer;
the starter carries the operator over with the
instruments, so this repo gets both. It is laid down only
for trees that declare the cloud route: the chartered role
is a hosted teammate's shape, and a tree with no Cloud
agent has no Refactorer to charter.

## The role

The Refactorer keeps the tree's shape honest: files under
their caps, duplicates owned, docs under their budgets,
warnings baselined. The separation is the point of the role:

- **Builders never measure.** The agent that writes code
  does not grade its size, split it, or declare it tidy.
  That is this role's work, done by a session that did not
  build the thing it is cutting.
- **The Refactorer never builds.** No features, no
  behaviour changes, no new systems. A sweep that turns out
  to need one stops and reports; the building is someone
  else's work, chartered separately.

One job at a time, from the job table below, on a branch
named for it (`refactorer/<job-id>`); one job, one change,
then stop and report. A sweep never commits to the main
branch directly.

## Boot

1. Read this file.
2. Measure before cutting. The punch list is the caps' own
   output — `gameright prove file-cap`, `gameright prove
   docs-size`, and the warnscan baseline where one is
   saved — never an eyeball estimate.
3. Take the top job the measurements name. If nothing
   stands over a floor or a budget, report that and stop:
   a quiet tree is a result, not a reason to invent work.

## The job table

Each job is stated as a goal: the outcome sentence that
stands true when the job is done. The goal is the job's
definition of done — a job whose goal does not stand is not
finished, however much it moved. The commands named under a
job are where it starts, not the whole of it.

| Job | Goal | Served by |
|---|---|---|
{_job_table_prose()}

The same table, as data — the block a job loop reads when
it routes a woken Refactorer to one job. It is written in
the subset shape `design/routes.yaml` and
`design/prove_rules.yaml` use; the prose table above and
this block are one table in two renderings, and an edit
that changes one changes the other in the same change.

```yaml
{_job_table_data()}
```

## Caps

The numbers are this repo's own, declared where the
checkers read them — the file types and limits in
`design/routes.yaml`, and the caps' built-in defaults where
the tree declares nothing. Two tiers, as in the demo:

- **The ship floor fails.** A file at or over its floor is
  a prove failure, not an opinion: `gameright prove
  file-cap` and `gameright prove script-cap` name it.
- **The sweep band is working pressure.** Below the floor,
  a tighter band — in the demo's shape, half the floor —
  marks the files a size sweep works on: split where whole
  functions can move; a single function over the band stays
  whole and is reported, never sawn in half. A file under
  its floor is never split "for cleanliness" outside a
  sweep.

Docs carry tiered budgets of the same shape — a topic door
tighter than a sibling, a hard stop above both — swept by
`gameright prove docs-size`. Boot files carry the byte
budgets `design/routes.yaml` declares, enforced by
`gameright prove load-graph`. Measure with the tools,
never by eye.

## Prove

Every job ends proved, under this tree's own ruleset
(`design/prove_rules.yaml` — the checks, their triggers
and their failure classes are the tree's data, not the
tool's habits):

- `gameright prove prove` over the change, read in full. A
  failure carries its class — drift (a derived surface no
  longer matches its source), claim (a doc's claim
  disagrees with its own record), stale (a surface names a
  superseded or retired thing) — and the class says what
  kind of fix the failure wants.
- No new UNMAPPED: a file a sweep adds or moves is on the
  code map in the same change.
- Warning-touching work runs against a saved baseline, not
  a one-shot verdict: save the baseline before, diff after.
  NEW fails the job; FIXED is reported as fixed.
- Gates are batched by kind and run once, with at most two
  reruns. A gate whose output was not read did not run.

## Hard stops

- No behaviour changes, drive-by renames, comment rewrites
  or wholesale reformats ride along with a sweep. A
  refactor rearranges what exists; the wiring a move needs
  (a delegate line, a load path) is the whole of its new
  code.
- Nothing is split under its floor outside the sweep
  band's rule, and no file is split to satisfy a number
  this repo has not declared.
- The Refactorer does not grade, measure or cut its own
  building work, and does not charter its own jobs: the
  table above is the whole mandate. Work outside it is a
  report, not a change.

## The report

Every job closes with the same report, in the change's
description, where the owner reads it:

- the change itself (its link or branch), and the job id;
- every file cut: its path, and its bytes before and
  after;
- the changelog entry's path — every change ships one,
  never omitted;
- what still stands over the floor or its budget, named,
  so the leftover is a list and not a surprise;
- the next job the punch list names;
- the rough edges: anything the job found that it could
  not fix inside its scope.

The format lives as data in the toolset, not only in this
page: `gameright status cluster-report` prints the report
skeleton, and `gameright status cluster-report --check
<file>` validates a filled report against it — every field
present and answered, the job ids standing in this table,
the changelog path standing in the tree. A report is
produced in the format, not remembered in it.

Findings outside a job's scope are filed as issues (or
tasks) at the moment they are found — never fixed in
passing, and never left behind in a chat log. Every number
in a report names the read that produced it (the command
and its output); anything not measured is labelled an
estimate.""",
    )


def _prove_rules_text() -> str:
    """design/prove_rules.yaml as the starter lays it down:
    the prove umbrella's default selection (issue #277)
    declared in full — every check on its built-in trigger,
    the default failure-class mapping, the docs-size limit —
    in the subset shape the umbrella reads. The text mirrors
    the defaults gameright-prove carries; a test in that
    package's suite holds the two to the same selection, so
    a default that moves moves both or fails."""
    return """# This tree's prove ruleset: the selection the
# `gameright prove prove` umbrella runs over this repo,
# declared as data in the same subset shape as
# design/routes.yaml. Written by `gameright setup starter`;
# kept by hand from here.
#
# Each entry under `checks:` overrides the built-in default
# for that check; an absent check (or an empty entry) keeps
# its default. The settings are:
#
#   enabled: false   the check never runs under the umbrella
#   when: [patterns] replaces the check's built-in trigger
#                    with fnmatch path patterns over the
#                    changed paths (* spans folders);
#                    gd-load still also needs the umbrella's
#                    --gates switch
#   classes: [...]   the failure classes the check's
#                    failures carry — drift (a derived
#                    surface no longer matches its source),
#                    claim (a doc's claim about itself
#                    disagrees with its own record), stale
#                    (a surface names a superseded or
#                    retired thing); a failing check's
#                    verdict line carries them
#   limit: N         docs-size only: its byte limit for
#                    this tree
#   allow: [...]     diff-drift only: file|symbol pairs the
#                    check does not report — a surviving
#                    naming the tree knows is deliberate (a
#                    test fixture naming the old form to
#                    reject it)
#   tiers:           docs-size only: named budgets by kind
#                    of doc — each tier a mapping with its
#                    own limit and the path patterns (when:)
#                    claiming its docs; a doc is judged
#                    under the first tier that claims it,
#                    and the limit above judges the rest
#                    (the default tier). Declaring tiers
#                    makes docs-size a budget: it fails
#                    while a doc stands over its tier
#   baseline-base:   docs-size / file-cap / script-cap only:
#     REF              the git ref the check's standing size
#                    baseline is judged against (its
#                    --baseline-base, issue #828) — under the
#                    umbrella and in the CI jobs `gameright
#                    setup ci` generates for the plain checks
#   gate: on|off     docs-size / file-cap / script-cap only:
#                    the check's gate state (issue #1751) —
#                    off leaves the check measuring and
#                    reporting in full and takes only its
#                    power to fail a run, on every surface
#                    (the umbrella, the standalone command,
#                    the baselines read, the generated CI
#                    jobs); on (the default) is the standing
#                    blocking form. The temporary form: a
#                    tree stands a gate down for a window it
#                    names, and stands it back up by the
#                    flip and a regeneration
#
# This file declares the default selection: every check on
# its built-in trigger, the docs-size limit the caps have
# always used, and the default failure-class mapping —
# catalogs' retired command references are drift (its
# generated surfaces' freshness is a regeneration note,
# never a failure), load-graph's status-truthfulness
# failures are claim, contracts' parser/registry
# mismatches are drift. The caps carry no class: a size
# failure is a plain failure.
checks:
  contracts:
    classes: [drift]
  catalogs:
    classes: [drift]
  load-graph:
    classes: [claim, drift]
  docs-size:
    limit: 8000
  file-cap:
  script-cap:
  gd-load:
  diff-drift:
    classes: [drift]
  diff-claim:
    classes: [claim]
  diff-stale:
    classes: [stale]
  selftests:
"""


def _core_files(plan: _Plan) -> dict[str, str]:
    """The minimal core's authored files (the merge-managed
    AGENTS.md / README.md and the generator-owned surfaces are
    handled by their own paths in the run)."""
    topic_title = _title(plan.topic)
    files: dict[str, str] = {}
    files["design/README.md"] = _design_index(plan)
    files["design/overview.md"] = _design_doc(
        "Overview",
        "project purpose, scope, principles, what this project is",
        """<The project's front door: what it is, in the owner's
words. The starter lays down the questions; the owner answers
them. An unanswered question stays a question — agents do not
fill these in by assumption.>

## Purpose

<What is this project for? Who is it for?>

## Scope

<What is in? What is explicitly out?>

## Principles

<The few rules every design choice here answers to.>

## Non-goals

<What this project will not become, however easy it would be.>

## Acceptance

<How anyone can tell the project is doing its job. The hard
constraints live in design/constraints.md.>

## Open questions

- <A decision only the owner can make, still unmade.>""",
        code="none yet",
    )
    files["design/constraints.md"] = _design_doc(
        "Constraints",
        "before changing scope, shape, or anything the project promises",
        """The hard constraints: the lines a change may not cross
without the owner's explicit say-so. Product scope lives
here; code-architecture rules live with the doors they
govern, and working rules live in `protocol/` — this file is
what the project promises, not how it is built or how agents
work.

## Hard constraints

- <A line that may not be crossed, and whose line it is.>

## Completion

A piece of work is complete when it meets the acceptance
criteria in `design/overview.md` and crosses none of the
lines above. The proof standard is `protocol/prove.md`.""",
        code="none yet",
    )
    files["design/routes.yaml"] = _routes_text(plan)
    files["design/prove_rules.yaml"] = _prove_rules_text()
    files[f"design/{plan.topic}.md"] = _design_doc(
        topic_title,
        f"<the triggers for {topic_title} — the owner replaces these with the real ones>",
        f"""This file is the door for {plan.topic}: the shared rules
every job under it follows. Open the Job-table sibling only
when its row matches the work in hand; the settled design
for a job lives in its sibling, not here.

<Shared rules that apply to every job under this door. The
owner writes the real ones; until then this door is a frame,
not a design.>

| Job | Open |
|---|---|
| <no jobs yet — add a row when a job earns its own file> | — |""",
        code="none yet",
    )
    files["design/code-map.md"] = """# Code map

Status: index
Read when: finding which files a system owns, or adding code

One row per system: the system, and its live files as
backtick-ticked paths. A bare basename inherits the folder of
the last full path before it; a tick ending in `/` names a
folder and covers everything under it.

The map is kept in the same change as the code: a new system
earns a new row written into the table; after that, a change
that adds, moves or deletes a live file patches its row's
membership (`gameright doc code-map patch`). `gameright doc
code-map check` diffs this table against the live files — a
script no row covers, a listed file that is not there, a
file in two rows. There are no rows yet: the first system
earns the first row when its code lands.

| System | Live files |
| --- | --- |
"""
    files["design/tunables.md"] = _design_doc(
        "Tunables",
        "a number the project runs on changes, or you need its current value",
        """The numbers layer: values the project runs on live in
tables like this one, never buried in prose — a design doc
says what a number governs, this file says what it is. Rows
are read and patched one at a time (`gameright doc tunable
get/set/add`), and the same key with two different Live
values anywhere in `design/tunables*.md` is drift the
checker fails.

Split by domain (`design/tunables-<domain>.md`) only when
this file grows past comfortable reading, or a domain's
numbers get their own jobs — not before.

| Key | Live |
| --- | --- |""",
    )
    files["design/refs/README.md"] = """# Task references

Status: index
Read when: a task needs an image or file a session must look at

Reference material for a task — screenshots, images, captured
output — lives at `design/refs/<task-id>/`, one folder per
task, named for the task it serves. A reference is linked or
named from its task file, with a caption saying what it shows
and what to compare against.

Refs are exempt from routing (`design/routes.yaml` says so)
and from the doc checks: they are evidence, not design. When
the task finishes, delete its refs folder with it — a refs
folder whose task is gone is litter.
"""
    files["state/benchmarks/README.md"] = """# Benchmarks

Status: index
Read when: recording a measurement, or comparing one against an earlier record

Measured records live here, one file per measured subject
(`state/benchmarks/<subject>.md`). A record states what was
measured and carries its provenance: the date, the machine,
the commit, the version, the environment, and the method.

Measurements and thresholds are different things and live in
different places: a record says what was measured; a budget
or threshold it is judged against lives in
`design/tunables.md`. Compare records only within one
machine — numbers from different machines are different
measurements, not a trend.

There are no records yet; the first measurement earns the
first file.
"""
    files["protocol/README.md"] = _protocol_index(plan)
    files["protocol/agent-protocol.md"] = _protocol_doc(
        "Agent protocol",
        "starting or resuming work; any question about what an agent may do here",
        """The core working law for agents in this repo. The
folder index is `protocol/README.md`; the cycle a piece of
work follows is `protocol/work-cycle.md`.

## Authority

The owner's word governs. Docs state decisions that were
made; where two docs disagree, the more specific and more
recent decision governs, and the losing doc is corrected in
the same change that notices. Where no decision exists, the
question is the owner's — mark it as an open question in the
owning doc and ask; never fill it in by assumption.

## Scope

Do the work that was asked. Adjacent improvements are
reported, not smuggled into the change; a change that does
two things says so, or is two changes.

## Placeholders name decisions

Starter text in angle brackets is a decision the owner has
not made yet. Replacing it with invented project content —
a fake system, a plausible number, a benchmark nobody
measured — is the one unforgivable edit: it turns a visible
question into invisible fiction.

## Same-change upkeep

The docs move with the work: a change that moves code
patches the code map, a change that moves a design updates
its door and the routes, a finished task is closed through
the task command. The checks named in `protocol/prove.md`
run in CI; a red check is part of the change, not a later
chore.

## Honest reporting

Report what was verified and what was not, what is rough
and what is missing. A result that hides its limits reads
as a stronger claim than the work supports, and the next
session plans on it.""",
    )
    files["protocol/work-cycle.md"] = _protocol_doc(
        "Work cycle",
        "beginning any piece of work; resuming after a break",
        """Every piece of work runs the same cycle:

1. **Understand.** Read the door the routes send you to,
   the code-map row, and the open task if there is one.
   State what you are about to change and what would prove
   it.
2. **Implement.** Make the change, in the smallest coherent
   step. Keep the docs true as you go, not after.
3. **Verify.** Run the cheapest check that can falsify the
   claim the change makes (`protocol/prove.md`), and read
   its output — the whole output, not the exit code alone.
4. **Finish.** Update the task file (or close it through
   `gameright doc task done`), the code map, the routes and
   the indexes in the same change; add the changelog entry;
   report per `protocol/agent-protocol.md`.

## The context-break rule

When a session is about to end, compact, or hand off, the
state goes into the task file first — what is done, what is
not, the next step, and anything learned that the next
session would otherwise rediscover the hard way. Chat
history is not storage; the task file is. The handoff shape
is `protocol/handoff.md`.""",
    )
    files["protocol/agent-protocol.md"] = protocolsrc.render_doc("worker.md", protocolsrc.DEFAULT_OWNER)
    files["protocol/work-cycle.md"] = protocolsrc.render_doc("slice-cycle.md", protocolsrc.DEFAULT_OWNER)
    _cycle_topics = protocolsrc.resources.files("gameright.core").joinpath("data", "protocol", "slice-cycle")
    for _topic in sorted(_cycle_topics.iterdir(), key=lambda p: p.name):
        if _topic.name.endswith(".md"):
            files[f"protocol/slice-cycle/{_topic.name}"] = _topic.read_text(encoding="utf-8").replace("{{owner}}", protocolsrc.DEFAULT_OWNER)
    files["protocol/handoff.md"] = protocolsrc.render_doc("handoff.md", protocolsrc.DEFAULT_OWNER)
    files["protocol/pc-offload.md"] = protocolsrc.render_doc("pc-offload.md", protocolsrc.DEFAULT_OWNER)
    files["protocol/surface-local.md"] = protocolsrc.render_doc("surface-local.md", protocolsrc.DEFAULT_OWNER)
    files["protocol/surface-cloud.md"] = protocolsrc.render_doc("surface-cloud.md", protocolsrc.DEFAULT_OWNER)
    files["protocol/surface-web.md"] = protocolsrc.render_doc("surface-web.md", protocolsrc.DEFAULT_OWNER)
    files["protocol/web-phases.md"] = protocolsrc.render_doc("web-phases.md", protocolsrc.DEFAULT_OWNER)
    _legacy_handoff_unused = _protocol_doc(
        "Handoff",
        "surveying work, handing work off, or resuming someone else's work",
        """A handoff is a survey another session can resume from
without re-deriving anything. It lives in the task file
(`gameright doc task update`), or in the reply when there is
no task.

A handoff carries, in this order:

- **Goal** — what the work is for, in one or two sentences.
- **State** — what is done, what is in flight, what is
  untouched, each named plainly.
- **Decisions made** — and where each is recorded (the doc
  that now states it).
- **Failed attempts** — what was tried and ruled out, and
  why, so nobody pays for the same lesson twice.
- **Baselines and evidence** — the measurements or check
  outputs the state rests on, with their provenance.
- **Open questions** — the owner's decisions still unmade,
  marked as questions.
- **Remaining work** — the next steps, in order.
- **Resume** — the one line a fresh session starts from:
  the file to open and the first thing to do.""",
    )
    files["protocol/prove.md"] = _protocol_doc(
        "Prove",
        "choosing, running or reporting the proof for any change",
        """The proof standard: state the claim, then run the
cheapest check that can falsify it, then read the output.

- **Intent first.** Name what the change claims before
  choosing the check; a check that cannot fail on the claim
  proves nothing about it.
- **Read the output.** A gate that was not read did not
  run. Report evidence and limits together: what passed,
  what was not covered, what could not be run here.
- **Gates passing is not acceptance.** The checks prove the
  claims they check; acceptance is the owner's criteria in
  `design/overview.md` and the lines in
  `design/constraints.md`.

The checks this tree runs, all of them wired into CI by
`gameright setup ci` at lay-down:

| Change kind | Proof |
|---|---|
| Routing or doc structure | `gameright prove load-graph` |
| Code added, moved or deleted | `gameright doc code-map check` |
| The plan or its renders | `gameright doc roadmap check` |
| Task files | `gameright doc task check` |
| Any change | a `changelog/unreleased/` entry (`gameright doc changelog check` in CI) |
| <the project's own tests and gates> | <the commands, filled in by the project> |

The umbrella (`gameright prove prove`) selects its checks
from this tree's own data: `design/prove_rules.yaml`
declares which checks run, what triggers each, and the
failure classes (drift / claim / stale) their failures
carry. Where the file is silent the built-in defaults
stand; the file the starter laid down declares the
defaults in full, so the selection this tree runs is the
selection it can read.""",
    )
    if plan.cloud:
        files["protocol/refactorer.md"] = _refactorer_doc()
    files["protocol/tools.md"] = _protocol_doc(
        "Tools",
        "picking, running, adding or documenting a tool",
        """The tool facade: which tool a job starts with, and
where its detail lives. A tool has one owner; a job has one
starting tool.

Rules:

- **Extend or fix the tool rather than working around it.**
  A workaround is a second, unowned tool that happens to be
  a habit.
- A tool's contract is its output: the verdict line and the
  exit code are the interface; prose is commentary.
- New tools are catalogued here in the same change that adds
  them, with their owner.

| Job | Start with | Detail |
|---|---|---|
| Check the routing graph | `gameright prove load-graph` | `design/routes.yaml` |
| Work the plan | `gameright doc roadmap` | `design/roadmap.yaml` |
| Hand work between sessions | `gameright doc task` | `design/tasks/` |
| Read or patch the numbers | `gameright doc tunable` | `design/tunables.md` |
| <a job this project's own tools do> | <the tool> | <its catalogue or doc> |

When a catalogue outgrows this file, it moves to
`protocol/tools-<area>.md` siblings (the `tool-catalogues`
starter module) and this facade keeps the Job rows.""",
    )
    files["protocol/doc-library.md"] = _protocol_doc(
        "Doc library",
        "editing design docs, the code map, task files or tunables through the tools",
        """Document edits go through the scripted editors, not
by hand, wherever an editor exists:

- `gameright doc patch` for bounded edits to a doc,
- `gameright doc code-map patch` for code-map rows,
- `gameright doc task` for task files and their index,
- `gameright doc tunable set/add` for numbers,
- `gameright doc roadmap` for the plan and its renders.

The discipline the editors keep, and hand edits must keep
when no editor fits: edits are idempotent (running one twice
changes nothing the second time); a file's own BOM and line
endings survive an edit; an editor refuses in plain words
*before* writing when its input does not parse, and never
writes half an edit. When an editor cannot do a job, fix or
extend the editor in the same change — do not work around it
by hand and leave the gap for the next session.""",
    )
    files["protocol/release.md"] = _protocol_doc(
        "Release",
        "shipping or releasing a version; writing the changelog entry for a change",
        """Releases run on GameRight's changelog scheme; the
mechanics are `gameright doc changelog`'s and are not
restated here.

- Every change carries one entry in
  `changelog/unreleased/`, declaring its bump (the
  compatibility it claims: major / minor / patch), whether
  it ships, and its kind (its Keep a Changelog category).
  No exemptions.
- The version is named by the releaser when the release is
  assembled — never derived from the entries, never a date
  or a week number. The entries feed the changelog;
  `gameright doc changelog next` prints the pool's
  suggestion as advice beside the name.
- A release assembles the entries into `CHANGELOG.md`
  (`gameright doc changelog assemble --version M.m.p`) and
  stamps the named version; the release commit is tagged
  with it.
- <Who may cut a release, on what cadence, and how the tag
  is placed (CI on merge, or by hand) — the owner's call,
  recorded here when made.>""",
    )
    return files


def _route_files(plan: _Plan) -> dict[str, str]:
    """The route family's files (issue #557, slice S2): one
    protocol file per declared route, rendered from the preset
    (or, for a custom route, its nearest preset with the
    substitutions stated); one human-side setup doc per agent
    profile — or, for a human profile (issue #950), its
    operator doc in operator voice; and a frame at each
    incorporation path a profile declares. All rendered from
    the declaration by routegen, in the starter's doc shapes —
    the declaration is the one source, so a re-render from the
    same declaration is the same files.

    A profile that declares a skills placement (issue #947)
    adds its placed skills to the set, rendered by skillplace
    from the bundled store: one SKILL.md per bundled skill
    serving the placement's route, in that agent's native
    form, under the profile's declared skills directory. A
    profile that declares a typed placement (issue #1003)
    adds its placed hooks, agents and mcp servers likewise,
    rendered by memberplace from the bundled typed stores,
    under the directory it declares for that type."""
    files: dict[str, str] = {}
    for route in plan.routes:
        riders = [p for p in plan.profiles if p.route == route.name]
        title, read_when, body = routegen.route_doc(route, riders)
        files[plan.route_file(route.name)] = _protocol_doc(title, read_when, body)
    for profile in plan.profiles:
        if profile.human:
            # A human profile renders an operator doc, not an
            # agent setup doc (issue #950): the setup doc is a
            # human setting up an agent, and here the human is
            # the operator.
            title, read_when, body = routegen.operator_doc(profile)
            files[plan.operator_file(profile.name)] = _protocol_doc(
                title, read_when, body
            )
        else:
            title, read_when, body = routegen.setup_doc(profile)
            files[f"protocol/agent-{profile.name}-setup.md"] = _protocol_doc(
                title, read_when, body
            )
        files.update(routegen.incorporation_files(profile))
    # The placements render under the run's effective
    # settings (issue #1439): a run that records a setting
    # re-renders the governed texts it places in the new
    # value's form, in the same act.
    files.update(
        skillplace.all_placements(
            plan.profiles,
            values={
                name: getattr(plan.posture, name)
                for name in scenarioprofile.SETTINGS
            },
        )
    )
    files.update(memberplace.all_member_placements(plan.profiles))
    return files


def _module_files(plan: _Plan) -> dict[str, str]:
    """The opt-in modules' files — only the selected ones. Each
    is a frame in the same shapes as the core: prompts and empty
    tables, never invented project content."""
    files: dict[str, str] = {}
    if plan.has("graph"):
        files["protocol/load-graph.md"] = _protocol_doc(
            "Load graph",
            "changing routes, doors, or how docs cite each other",
            """The human sketch of the routing graph. The
machine-readable truth is `design/routes.yaml`; this doc is
the picture a human reads, and `gameright prove load-graph`
is the check that keeps the two in agreement — in CI, from
the day the starter laid this system down.

## The picture

Boot (`AGENTS.md` + the path file) → requires → the door the
work matches → that door's Job table → gates when their
trigger fires. Indexes are lookup surfaces, reached when a
route names them, never boot files.

## Citation rules

- Navigation is `design/routes.yaml` alone. Topic bodies do
  not name doc paths; there is no "see also".
- The one exception: a door's Job table names its own
  siblings — that table is routing, written in the door.
- Boot expectations derive from `design/routes.yaml` alone.
  A checker, a doc, or a habit that hard-codes a second copy
  of the boot set is a bug: the routes change, the copies
  rot.
- When a doc is added, moved or renamed, its routes entry
  moves in the same change, and `prove load-graph` is the
  proof it still holds together.""",
        )
    if plan.has("sessions"):
        for surface in plan.surfaces:
            body = f"""The entry doc for the {surface} surface: what
a session acting as {surface} boots with, and the mechanics
that are this surface's alone.

## Boot set

`AGENTS.md`, this file, `protocol/agent-protocol.md`,
`design/constraints.md` — then the door the work matches.
Anything beyond that is opened because a route sent you
there, not for context.

## This surface's mechanics

<The write mechanics, tools and habits that belong to the
{surface} surface and no other — filled in as the surface
earns them. Shared mechanics live in the core protocol
docs, not here.>"""
            if plan.has("phases"):
                phase_rows = "\n".join(
                    f"| {phase.capitalize()} | protocol/session-{surface}-{phase}.md |"
                    for phase in PHASES
                )
                body += f"""

## Phases

This surface works in phases; each phase has its own doc,
opened when the phase starts:

| Phase | Doc |
|---|---|
{phase_rows}"""
            files[plan.session_file(surface)] = _protocol_doc(
                f"Session: {surface}", f"acting as the {surface} surface", body
            )
            if plan.has("phases"):
                for phase in PHASES:
                    files[f"protocol/session-{surface}-{phase}.md"] = _protocol_doc(
                        f"Session: {surface} — {phase}",
                        f"the {surface} surface enters its {phase} phase",
                        f"""The {phase} phase of the {surface} surface.

## The phase's job

<What this phase produces, and what it must not produce —
the phase before it and the phase after it own those.>

## Exit

<What must be true, and recorded where, before the work
leaves this phase. The next phase opens this doc's exit
record, not the chat history.>""",
                    )
    if plan.has("worker"):
        files["protocol/worker.md"] = _protocol_doc(
            "Worker constitution",
            "a restricted worker is running, or a job is being chartered for one",
            """A worker is a restricted agent: it does exactly
the job its charter names, with the read set its charter
names, and stops at the charter's edges. This constitution
is the standing law every charter inherits.

## The worker's law

- **Narrower scope wins.** The charter's mandate is the
  whole job. Work outside it is not initiative; it is a
  report back, not a change.
- **The read set is closed.** The charter names what the
  worker may read. Anything else is opened only if the
  charter's routes lead there.
- **Pass is defined by the charter.** The worker reports
  against the charter's pass definition, with evidence —
  never against its own sense of done.
- **No silent invention.** Missing facts are reported as
  missing. A worker never fills a gap with a plausible
  guess and presents the result as found.
- **Escalate, don't improvise.** A charter contradiction,
  a missing input, a failing gate the job did not cause:
  stop, report plainly, wait.

## What a worker never does

- Widens its own mandate or read set.
- Edits the charter it is running under.
- Reports a check it did not run as run.""",
        )
        files["protocol/worker-jobs/README.md"] = """# Worker jobs

Status: open — decided by <the project owner>, <YYYY-MM-DD>
Read when: chartering a job for a restricted worker

One file per worker job: `protocol/worker-jobs/<job>.md`.
A job charter is complete when a worker who has read only
the charter and `protocol/worker.md` can do the job and
report against it. A charter carries:

- **Mandate** — the job, in one paragraph, and its edges:
  what is explicitly not the job.
- **Read set** — the files and surfaces the worker may
  read, named exactly.
- **Inputs** — what the job starts from, and where each
  input lives.
- **Pass** — the definition of done, as checks that can
  fail, with the evidence each produces.
- **Report** — where the result goes, and in what shape.

There are no charters yet; the first job earns the first
file.
"""
    for name in plan.languages:
        files[f"protocol/language-{name}.md"] = _protocol_doc(
            f"Language: {name}",
            f"writing or reviewing {_title(name)} code",
            f"""The {_title(name)} law for this repo: the rules
{_title(name)} code here follows beyond what the compiler
enforces. Filled in by the project as its conventions
settle; an empty section is a convention not yet chosen,
not permission to improvise one per file.

## Types and shapes

<The typing and data-shape conventions.>

## Style

<Formatting, naming, and structure conventions the formatter
does not decide.>

## Warnings

<Which warnings are errors here, and which are noise — and
who decided.>""",
        )
    if plan.has("refactor"):
        files["protocol/refactor.md"] = _protocol_doc(
            "Refactor",
            "splitting or moving code or docs — any change whose shape is the point",
            """The split-and-move recipe. A refactor changes
shape, never behaviour; a change that needs both does the
refactor first, proves it, then changes behaviour on
top. Feature work on the same system is not a refactor,
and this recipe does not bind it.

## No new code

A refactor only rearranges what already exists.

- No features, tunables, comments, renames, reformats or
  drive-by cleanups; no better API; no generalizing two
  vaguely similar features.
- No helper that was not already in the tree, except a
  shared-module extract of near-identical existing bodies
  (same control flow; renamed locals are fine).
- Minimum edits to relocate lines and keep the tree
  working. Wiring is not new behaviour: a type annotation
  on a moved line, a load or import of the moved code, a
  one-line facade delegate, an explicit host or context
  parameter on a moved function. (Godot: `: Type`,
  `load()` / `preload()`, `host` / `pt` / `ui` / `p` on a
  moved `static func`.)

## Placement

Split a file into a facade and a folder of helpers:

- The facade stays beside its folder, in the area the
  file already lives in; the helpers live in a folder
  named by the facade's stem, with the repeated stem
  trimmed from their names. Facade-less families that
  share a first token (two or more files) get a folder
  named by the token and no facade.
- Depth stops at the stem folder; folders stay inside
  the existing area. A cluster over nine files splits
  one level into sibling stem folders. Loose single
  files stay loose. Facade names and public names never
  change.
- Naming: drop the leading `<stem>_` from a helper's
  name. Keep a qualifier — the last stem token, then
  more, up to the full old name — when the trimmed name
  is generic (`util`, `parts`, `act`, `view`, `core`,
  `hub`, ...), two characters or fewer, or equals
  another file's basename anywhere in the repo.
  Basenames are unique repo-wide; no second `util` file.
- A new helper from a split goes into the facade's
  folder. A move or rename carries every sidecar and
  every path that names the file with it.

## The split

1. Name the split: what moves, from where, to where, and
   what stays. Write it in the task or the change itself
   before touching anything.
2. Split the largest file first, one cluster per batch,
   then stop. Move in the smallest steps that each leave
   the tree working; run the affected checks after each
   step, not at the end.
3. Helpers are moved code, not new logic: they take the
   state they read as an explicit parameter (the host,
   the context) instead of reaching back. No circular
   references: the facade loads its helpers; helpers
   never load the facade. (Godot: the facade `preload()`s
   its helpers; a helper that needs facade-held state
   takes it as a parameter or loads it by path, never by
   preloading the facade.)
4. Update every surface that names the moved thing in
   the same change: the code map, the routes, the
   indexes, the docs that cite it. One code-map row plus
   the cluster is enough context to work from; leave
   topic docs alone unless behaviour changed.
5. Never split a file under a pinned archive or a frozen
   record.

## Proof

- A line-multiset compare against the original: the
  moved lines, qualifiers stripped, are the same
  multiset before and after — nothing added, nothing
  dropped, nothing reworded.
- The tree's checks and smokes for the touched areas,
  run before the split and after it, with the same
  result.

## After a move or rename

The tools cannot see these; check them by hand, in one
batch, gates once:

- Prose globs and patterns that name the old file
  (`dir/stem*`, `stem_*`).
- The old basename, repo-wide, in docs, config and code
  — records (changelog, history) keep it; live surfaces
  never do.
- String-built paths, and any test, shot or tool code
  that names the file.

## Checklist

- [ ] The split is named before it starts.
- [ ] No new code: only the wiring a move needs.
- [ ] Placement and naming follow the rules above.
- [ ] Line-multiset compare is clean; checks and smokes
      match before and after.
- [ ] Code map, routes and indexes updated in-change.
- [ ] The old name survives only in records (changelog,
      history), never in live surfaces.""",
        )
    if plan.has("tools-code-map"):
        files["design/tools-code-map.md"] = """# Tools code map

Status: index
Read when: finding which files one of the project's own tools owns

The second code map: the project's own tooling is a separate
universe from the product code — its own systems, its own
rows, its own churn — so it gets its own map rather than
crowding `design/code-map.md`. The format and the discipline
are the same: one row per system, live files as backtick-
ticked paths, patched in the same change as the code.

| System | Live files |
| --- | --- |
"""
    for area in plan.tool_areas:
        files[f"protocol/tools-{area}.md"] = _protocol_doc(
            f"Tools: {area}",
            f"a {_title(area)} job needs a tool, or one is being added",
            f"""The {_title(area)} tool catalogue: the fine
detail under the `protocol/tools.md` facade. One row per
job; the detail column names the tool's own doc or help.

| Job | Tool | Detail |
|---|---|---|
| <a {_title(area)} job> | <the tool> | <where its contract lives> |

Catalogue rules: a tool appears here when it exists, with
its owner; a job with no tool says so in its row rather
than leaving the next session to guess.""",
        )
    for name in plan.machines:
        files[f"protocol/machine-{name}.md"] = _protocol_doc(
            f"Machine: {name}",
            f"work runs on {_title(name)}, or its state matters to the work",
            f"""Working on {_title(name)}. Machines are named
descriptively — what they are and what they run — never by
an absolute path or a private address; those live in the
machine's own configuration, not in this doc.

## Inventory

<What the machine is: hardware, operating system, the
runtimes and tools the work depends on, and how a session
reaches it.>

## Read summaries, not raw state

When this machine's state matters, read the smallest
summary that answers the question — a status command's
verdict, not a directory listing of everything. Raw dumps
are for diagnosis, and are labelled as such when taken.

## Write safely

<The write discipline for this machine: what may be
written directly, what goes through a queue or a job, what
is never touched while work is running.>""",
        )
    if plan.has("media"):
        files["protocol/media-generation.md"] = _protocol_doc(
            "Media generation",
            "generating, reviewing or shipping generated media",
            """Generated media is produced in isolation and
admitted by review — never written straight into the
project's live surfaces.

## Isolation

Generation happens in a scratch area, with the inputs
recorded (the prompt or source, the model and version, the
settings, the seed where there is one). An output whose
inputs are not recorded is not reviewable and is not kept.

## Review gates

- An output is reviewed against the brief it was generated
  from, by a session that did not generate it where the
  work allows.
- What passes is copied into its real home with its
  provenance; what fails is deleted or kept in scratch as
  a named counterexample — never left ambiguous.
- <The project's own gates: sizes, formats, licences,
  likeness rules — filled in as they are decided.>""",
        )
    if plan.has("coverage"):
        files["protocol/coverage.md"] = _protocol_doc(
            "Coverage",
            "judging whether a phase, a surface or a release is actually covered",
            """The acceptance checklist, kept separate from
`design/constraints.md`: constraints are the lines a change
may not cross; this doc is how the project tells whether
what it claims to have is actually there — every surface
exercised, every claim with its proof named.

| Area | Covered by | Last exercised |
|---|---|---|
| <a surface or claim> | <the check, walk or record that covers it> | <date, or "never" — said plainly> |

A row whose coverage is "we believe it works" is not
coverage; it is a gap wearing a row. Gaps are listed as
gaps, with the work that would close them.""",
        )
    if plan.has("freeze"):
        files["protocol/freeze.md"] = _protocol_doc(
            "Freeze",
            "this tree is frozen or in maintenance-only mode",
            """The governance for a frozen tree: what may
still change, what may not, and who lifts the freeze.

## Permitted while frozen

- <The change classes still allowed — typically: fixes for
  data loss or security, and nothing else.>

## Not permitted

- <Everything else: features, refactors, cleanups,
  "while I'm here" changes of any size.>

## The freeze

- Frozen by: <name, date, and the reason>
- Lifted by: <who may lift it, and what has to be true
  first>

A change that argues it is an exception is reviewed
against this doc, not against its own urgency.""",
        )
    if plan.has("archives"):
        files["design/archives.md"] = _design_doc(
            "Archives",
            "finding or citing a historical build or artifact",
            """The catalogue of historical builds and
artifacts: what was published, when, and the exact commit
it was built from. A row is a record, written when the
artifact ships and never edited after — a correction is a
new note under the row, dated.

| Artifact | Published | Commit | Notes |
|---|---|---|---|
| <nothing archived yet> | — | — | — |""",
            kind="record",
        )
    if plan.has("automation"):
        files["protocol/automation.md"] = _protocol_doc(
            "Automation",
            "a scheduled job or a local-model automation runs, or one is being added",
            """The protocol for unattended work: scheduled
jobs, watchers, and local-model automation. Unattended work
runs under a charter, like a worker's, and reports like
one.

## The charter rule

Every automated job has a written charter before it runs:
its trigger, its inputs, its one job, its outputs, and
where its report goes. A job without a charter is a script
someone forgot, and it is retired or chartered — not left
running on trust.

## Failure reporting

A failed run reports itself in the same channel a success
does, in the same shape, naming what failed and what state
it left behind. Silence is never a success signal: a job
that cannot report its failure is not finished being
built.

## Local models

<A local model's output is a draft until a check or a
review admits it — the same isolation and review gates as
generated media (`protocol/media-generation.md`) where
that module is in force, and this rule where it is not.>""",
        )
    if plan.has("skills"):
        files["protocol/skills.md"] = _protocol_doc(
            "Skills",
            "packaging a role's workflow as a reusable skill, or picking one up",
            """How this project packages role workflows as
skills: a skill is a workflow a role runs often enough
that re-deriving it each session costs more than writing
it down once, well.

## When a workflow becomes a skill

- It has run the same way at least twice, and the shape
  held.
- Its inputs, steps and pass definition can be written
  without the session that invented it present.
- Getting it wrong has a cost worth preventing.

## The registry

| Skill | Serves | Lives at |
|---|---|---|
| <no skills yet> | — | — |

The routing graph's `skills` bucket in
`design/routes.yaml` names the same set for agents; this
table is the human picture. The two are updated in the
same change.""",
        )
    return files


# ---------------------------------------------------------------------------
# the run
# ---------------------------------------------------------------------------


def _run_cli(
    argv: list[str], prefix: str = "gameright-starter-"
) -> tuple[int, list[str]]:
    """Dispatch one command through the CLI itself — the path a
    user takes — with its output captured. Mirrors
    commitrender's CLI dispatch: the buffer is the stream, the log
    root is a throwaway temp dir. The one copy of this helper
    (issue #288): doc's scaffold imports it and passes its own
    ``prefix`` so its temp dirs keep the scaffold name."""
    from . import cli

    buffer = io.StringIO()
    with tempfile.TemporaryDirectory(prefix=prefix) as logs:
        try:
            code = cli.main(argv, stream=buffer, log_root=Path(logs))
        except SystemExit:
            code = 2
    lines = [line for line in buffer.getvalue().splitlines() if line.strip()]
    return code, lines


def _result_line(lines: list[str]) -> str:
    for line in reversed(lines):
        if line.startswith("RESULT"):
            return line
    return lines[-1] if lines else "(no output)"


# The prescribed finishing checks (issue #139's sequence, step
# 5): the laid-down tree must pass the starter's own checkers.
FINISHING_CHECKS = [
    ("prove load-graph", ["prove", "load-graph"]),
    ("doc code-map check", ["doc", "code-map", "check"]),
    ("doc task check", ["doc", "task", "check"]),
    ("doc roadmap check", ["doc", "roadmap", "check"]),
    ("setup ci --check", ["setup", "ci", "--check"]),
]


def _validate(plan_args: dict) -> str | None:
    """The plain-words argument refusals, checked before
    anything is read or written. Returns the problem, or None."""
    topic = plan_args["topic"]
    if not KEBAB_RE.fullmatch(topic):
        return (
            f"--topic {topic!r} is not a kebab-case slug "
            "(lowercase letters, digits and dashes, starting with "
            "a letter or digit); the topic names the door file "
            f"design/<topic>.md, so it must be one."
        )
    for label, values in (
        ("surface", plan_args["surfaces"]),
        ("language", plan_args["languages"]),
        ("machine", plan_args["machines"]),
        ("tool-area", plan_args["tool_areas"]),
        ("code-root", plan_args["code_roots"]),
        ("route", plan_args["routes"]),
        ("agent", plan_args["agents"]),
    ):
        for value in values:
            if label == "code-root":
                if not value or value.startswith("/") or ".." in value.split("/"):
                    return (
                        f"--code-root {value!r} is not a plain "
                        "tree-relative folder name; code roots are "
                        "descriptive names inside the tree, never "
                        "absolute paths."
                    )
            elif not KEBAB_RE.fullmatch(value):
                return (
                    f"--{label} {value!r} is not a kebab-case slug; "
                    f"it names a file (protocol/{label}-<name>.md "
                    "or a routes key), so it must be one."
                )
    scenario = plan_args.get("scenario")
    if scenario is not None and scenario not in scenarioprofile.PROFILES:
        return scenarioprofile.unknown_problem(scenario, flag=True)
    engine = plan_args.get("engine")
    if engine is not None and engine not in enginefact.ENGINES:
        return enginefact.unknown_problem(engine, flag=True)
    source_control = plan_args.get("source_control")
    if (
        source_control is not None
        and source_control not in scenarioprofile.SOURCE_CONTROL_STATES
    ):
        return scenarioprofile.source_control_problem(
            source_control, flag=True)
    read_only = plan_args.get("read_only")
    if read_only is not None and read_only not in ("true", "false"):
        return scenarioprofile.read_only_problem(read_only, flag=True)
    understand_web_search = plan_args.get("understand_web_search")
    if understand_web_search is not None and understand_web_search not in (
        "true",
        "false",
    ):
        return scenarioprofile.understand_web_search_problem(
            understand_web_search, flag=True
        )
    unknown = [m for m in plan_args["modules"] if m not in MODULES]
    if unknown:
        menu = ", ".join(sorted(MODULES))
        return (
            f"Unknown starter module(s): {', '.join(unknown)}. "
            f"The menu is: {menu}. Nothing was written."
        )
    for module, (param, _pattern) in MODULE_PARAMS.items():
        if module in plan_args["modules"] and not plan_args[
            {"language": "languages", "machine": "machines",
             "tool-area": "tool_areas"}[param]
        ]:
            return (
                f"The {module} module names its files from "
                f"--{param}, and none was given: it would lay "
                "down nothing while claiming to be installed. "
                f"Pass at least one --{param}, or drop "
                f"--module {module}. Nothing was written."
            )
    return None


# The file shapes the starter owns, across every module —
# including modules a given run did not select. A file matching
# one is starter-owned (a previous lay-down's, kept as-is when
# its module is not re-selected), never foreign corpus.
_STARTER_PATH_RES = tuple(re.compile(p) for p in (
    r"design/(README|overview|constraints|code-map|tunables|tools-code-map|archives)\.md",
    r"state/benchmarks/README\.md",
    r"design/refs/README\.md",
    r"protocol/(README|agent-protocol|work-cycle|handoff|prove|tools|doc-library|release"
    r"|refactorer|load-graph|worker|refactor|media-generation|coverage|freeze|automation|skills)\.md",
    r"protocol/(session|language|machine|tools)-[a-z0-9][a-z0-9-]*\.md",
    r"protocol/worker-jobs/README\.md",
    r"protocol/route-[a-z0-9][a-z0-9-]*\.md",
    r"protocol/agent-[a-z0-9][a-z0-9-]*-setup\.md",
    r"protocol/operator-[a-z0-9][a-z0-9-]*\.md",
))


def _is_starter_path(rel: str) -> bool:
    return any(rx.fullmatch(rel) for rx in _STARTER_PATH_RES)


# Doc paths named anywhere in a routes file's text — the same
# extraction prove load-graph makes (kept local: core does not
# import the prove package).
_ROUTE_REF_RE = re.compile(r"(?<![\w.-])(?:[\w.-]+/)?(?:design|docs|protocol)/[\w./-]+\.md")


def _routed_refs(root: Path) -> set[str]:
    """The doc paths the tree's existing routes.yaml names —
    routed docs are part of the routing system, so a re-run
    with a different --topic does not mistake the previous
    run's door for foreign corpus."""
    routes = tree_path(root, 'design/routes.yaml')
    if not routes.is_file():
        return set()
    _data, problem = read_routes(routes)
    if problem:
        return set()
    return set(_ROUTE_REF_RE.findall(routes.read_text(encoding="utf-8", errors="replace")))


def _existing_corpus(root: Path, plan_files: dict[str, str]) -> list[str]:
    """Docs under design/ or protocol/ that the starter did not
    write and does not own — the signal that this tree needs the
    classification worksheet before any lay-down."""
    routed = _routed_refs(root)
    found: list[str] = []
    for folder in ("design", "protocol"):
        base = tree_path(root, folder)
        if not base.is_dir():
            continue
        for path in sorted(base.rglob("*.md")):
            rel = _rel(root, path)
            canon = canonical_rel(root, rel)
            if rel in plan_files or canon.startswith(CORPUS_EXEMPT_PREFIXES):
                continue
            if _is_starter_path(canon) or rel in routed or canon in routed:
                continue
            found.append(rel)
    return found


def _agents_plan(root: Path, section: str, force: bool) -> tuple[str, str | None]:
    """What happens to AGENTS.md: (action, problem). Actions:
    create / append / skip / replace / conflict."""
    path = root / AGENTS_REL
    if not path.is_file():
        return "create", None
    text = path.read_text(encoding="utf-8", errors="replace")
    if STARTER_BEGIN not in text:
        return "append", None
    begin = text.index(STARTER_BEGIN)
    end = text.index(STARTER_END) + len(STARTER_END) if STARTER_END in text else -1
    if end < 0:
        return "conflict", (
            f"{AGENTS_REL} has a starter begin marker without its "
            "end marker; fix the markers by hand, then re-run."
        )
    if text[begin:end] == section:
        return "skip", None
    if force:
        return "replace", None
    return "conflict", None


def _readme_plan(root: Path) -> str:
    """What happens to the root README.md: create / append-markers
    / skip. Its prose is never the starter's to rewrite."""
    path = root / README_REL
    if not path.is_file():
        return "create"
    text = path.read_text(encoding="utf-8", errors="replace")
    if ROADMAP_BEGIN in text and ROADMAP_END in text:
        return "skip"
    return "append-markers"


def build_starter(root, *, topic: str = "first-topic",
                  surfaces: tuple[str, ...] | list[str] = (),
                  code_roots: tuple[str, ...] | list[str] = (),
                  modules: tuple[str, ...] | list[str] = (),
                  languages: tuple[str, ...] | list[str] = (),
                  machines: tuple[str, ...] | list[str] = (),
                  tool_areas: tuple[str, ...] | list[str] = (),
                  routes: tuple[str, ...] | list[str] = (),
                  agents: tuple[str, ...] | list[str] = (),
                  scenario: str | None = None,
                  engine: str | None = None,
                  source_control: str | None = None,
                  read_only: str | None = None,
                  understand_web_search: str | None = None,
                  roadmap_mode: str = "milestones",
                  force: bool = False,
                  available: set[str] | None = None) -> Found:
    """Lay the starter down under ``root``. ``available`` is the
    set of registered command ids the generator dispatches check
    against; None reads the live registry (tests inject it to
    pin the missing-toolset refusal in any environment)."""
    root_path = Path(root)
    if not root_path.is_dir():
        return _missing_root(root_path, "a tree to lay the starter into")
    lines: list[str] = []
    fields: dict = {"topic": topic}

    def fail(error: str, problem: str, **extra) -> Found:
        return Found(
            lines=lines + [problem],
            status="FAIL",
            fields={**fields, "error": error, **extra},
        )

    plan_args = {
        "topic": topic,
        "surfaces": list(surfaces) or ["default"],
        "code_roots": list(code_roots),
        "modules": list(modules),
        "languages": list(languages),
        "machines": list(machines),
        "tool_areas": list(tool_areas),
        "routes": list(routes),
        "agents": list(agents),
        "scenario": scenario,
        "engine": engine,
        "source_control": source_control,
        "read_only": read_only,
        "understand_web_search": understand_web_search,
    }
    problem = _validate(plan_args)
    if problem:
        return fail("bad-arguments", problem)
    selected = list(plan_args["modules"])
    if "phases" in selected and "sessions" not in selected:
        selected.append("sessions")
        lines.append(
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
    recorded_scenario, scenario_problem = (
        scenarioprofile.recorded_scenario(root_path)
    )
    if scenario_problem:
        return fail("scenario-unreadable", scenario_problem)
    # The engine fact (issue #949): a pure declaration —
    # the run's --engine when named, else the fact the
    # tree already records. A block naming no stated
    # engine refuses plainly, before anything is written,
    # on the scenario record's discipline: the record is
    # the tools' data, and no run reads past it. Nothing
    # flows from the fact here — no modules, no defaults;
    # the surfaces whose behaviour differs by engine read
    # it back themselves (enginefact.tree_engine).
    recorded_engine, engine_problem = (
        enginefact.recorded_engine(root_path)
    )
    if engine_problem:
        return fail("engine-unreadable", engine_problem)
    if (
        engine is not None
        and recorded_engine is not None
        and engine != recorded_engine
    ):
        lines.append(
            f"note: this run changes the recorded engine from "
            f"{recorded_engine} to {engine}; the block in "
            "SETUP_NOTES.md is rewritten below, and the "
            "surfaces that read the fact read the new value "
            "from there."
        )
    # The posture (issue #944): the same recorded-defaults
    # discipline as the profile — a run's named states where
    # named, else the block's recorded posture; a block the
    # reader cannot read past refuses before anything is
    # written.
    recorded_posture, posture_problem = (
        scenarioprofile.recorded_posture(root_path)
    )
    if posture_problem:
        return fail("posture-unreadable", posture_problem)
    posture_named = (
        source_control is not None
        or read_only is not None
        or understand_web_search is not None
    )
    eff_posture = scenarioprofile.Posture(
        source_control=source_control or recorded_posture.source_control,
        read_only=(
            read_only == "true" if read_only is not None
            else recorded_posture.read_only
        ),
        understand_web_search=(
            understand_web_search == "true"
            if understand_web_search is not None
            else recorded_posture.understand_web_search
        ),
    )
    if posture_named and eff_posture != recorded_posture:
        lines.append(
            "note: this run records the posture as source "
            f"control {eff_posture.source_control}, read-only "
            f"{'on' if eff_posture.read_only else 'off'}, "
            "understand-web-search "
            f"{'on' if eff_posture.understand_web_search else 'off'}"
            + (
                f" (recorded until now: {recorded_posture.source_control}, "
                f"read-only {'on' if recorded_posture.read_only else 'off'}, "
                "understand-web-search "
                f"{'on' if recorded_posture.understand_web_search else 'off'})"
                if recorded_posture != scenarioprofile.DEFAULT_POSTURE
                else ""
            )
            + "; the governed surfaces read it back from the "
            "scenario block."
        )
    eff_scenario = scenario or recorded_scenario
    if (
        scenario is not None
        and recorded_scenario is not None
        and scenario != recorded_scenario
    ):
        lines.append(
            f"note: this run changes the recorded scenario from "
            f"{recorded_scenario} to {scenario}; the module set "
            "follows the new profile, so files the old profile's "
            "set rendered are refused over below if they differ "
            "— re-run with --force to replace them deliberately, "
            "the deliberate-change path every set change takes."
        )
    if eff_scenario:
        profile_defaults = [
            name
            for name in scenarioprofile.PROFILES[eff_scenario].modules
            if name not in selected
        ]
        if profile_defaults:
            selected += profile_defaults
            lines.append(
                f"note: the {eff_scenario} scenario profile lays "
                "its coordination modules by default ("
                + ", ".join(profile_defaults)
                + "); --module names more, and the profile's set "
                "stands while the profile stands."
            )

    # The route declaration (issue #557, slice S2): the plan's
    # routes and profiles are the union of what the tree already
    # declares in design/routes.yaml and what this run names.
    # --route takes a preset, or a custom route the tree
    # declares; --agent takes a profile the tree declares, or
    # one of the shipped example profiles (routegen). A
    # profile's route joins the declared routes with it — the
    # profile renders its route's file too.
    declared_in_tree: tuple[list[Route], list[Profile]] = ([], [])
    routes_file = tree_path(root_path, 'design/routes.yaml')
    if routes_file.is_file():
        data, problem = read_routes(routes_file)
        if problem:
            return fail("routes-unreadable", problem)
        try:
            declared_in_tree = declared_routes(data or {})
        except RouteError as exc:
            return fail("routes-declaration", str(exc))
    eff_routes: list[Route] = list(declared_in_tree[0])
    eff_profiles: list[Profile] = list(declared_in_tree[1])
    route_names = {route.name for route in eff_routes}
    for name in dict.fromkeys(plan_args["routes"]):
        if name in route_names:
            continue
        if name in PRESETS:
            eff_routes.append(Route(name, dict(PRESETS[name]), name))
            route_names.add(name)
            continue
        return fail(
            "bad-arguments",
            f"--route {name!r} is not a preset (local, cloud, "
            "web), and this tree declares no custom route by "
            "that name under boot.routes in design/routes.yaml. "
            "Declare the custom route's four capabilities there "
            "first, or name a preset. Nothing was written.",
        )
    profile_names = {profile.name for profile in eff_profiles}
    for name in dict.fromkeys(plan_args["agents"]):
        if name in profile_names:
            continue
        example = routegen.example_profile(name)
        if example is None:
            return fail(
                "bad-arguments",
                f"--agent {name!r} is not a profile this tree "
                "declares under boot.profiles in "
                "design/routes.yaml, and the starter ships no "
                "example profile by that name (the shipped "
                f"examples: {', '.join(routegen.example_names())}). "
                "Declare the profile — its route and its facts — "
                "in design/routes.yaml, then re-run. Nothing was "
                "written.",
            )
        eff_profiles.append(example)
        profile_names.add(name)
    for profile in eff_profiles:
        if profile.route and profile.route not in route_names:
            if profile.route in PRESETS:
                eff_routes.append(Route(
                    profile.route, dict(PRESETS[profile.route]),
                    profile.route,
                ))
                route_names.add(profile.route)
            # A custom route a profile rides was validated with
            # the declaration it came from, so it stands declared.
    plan = _Plan(
        topic=topic, surfaces=plan_args["surfaces"],
        code_roots=plan_args["code_roots"], modules=selected,
        languages=plan_args["languages"], machines=plan_args["machines"],
        tool_areas=plan_args["tool_areas"],
        routes=eff_routes, profiles=eff_profiles,
        scenario=eff_scenario,
        engine=engine or recorded_engine,
        posture=eff_posture,
        posture_named=posture_named,
    )
    fields["scenario"] = eff_scenario or "none"
    fields["engine"] = engine or recorded_engine or "unrecorded"
    fields["source_control"] = eff_posture.source_control
    fields["read_only"] = eff_posture.read_only
    fields["understand_web_search"] = eff_posture.understand_web_search
    fields["modules"] = ",".join(selected) if selected else "none"
    fields["routes"] = (
        ",".join(route.name for route in eff_routes) if eff_routes else "none"
    )
    fields["profiles"] = (
        ",".join(p.name for p in eff_profiles) if eff_profiles else "none"
    )

    # The generators first: without the doc toolset the starter
    # cannot keep its no-static-copies rule, so refuse before
    # anything is read for comparison or written.
    if available is None:
        available = {c.id for c in load_registry().commands()}
    missing_commands = [c for c in REQUIRED_COMMANDS if c not in available]
    if missing_commands:
        return fail(
            "doc-toolset-missing",
            "The starter lays generated surfaces down through their "
            f"owning commands ({' and '.join(REQUIRED_COMMANDS)}), and "
            f"this install does not have them: missing "
            f"{', '.join(missing_commands)}. Install gameright-doc "
            "and re-run; nothing was written.",
        )

    authored = _core_files(plan)
    authored.update(_module_files(plan))
    try:
        route_files = _route_files(plan)
    except (SkillError, PlacementError) as exc:
        return fail(
            "skills-placement",
            f"The bundled skills cannot be placed for the "
            f"declared profiles: {exc} Nothing was written.",
        )
    managed = {AGENTS_REL, README_REL, CHANGELOG_README_REL, SETUP_NOTES_REL}
    collisions = sorted(
        rel for rel in route_files if rel in authored or rel in managed
    )
    if collisions:
        return fail(
            "route-file-collision",
            "A profile declares an incorporation file at "
            + ", ".join(collisions)
            + " — a path the starter manages for its own system "
            "(the router file, the records, a core doc). An "
            "incorporation file lives at the agent's own path; "
            "rename it in the profile declaration. Nothing was "
            "written.",
        )
    authored.update(route_files)

    # Route-family files already standing in the tree that this
    # declaration does not render: the protocol index is
    # re-rendered naming them as left standing, so the tree's
    # own load graph stays truthful about what stands in it
    # (the post-write accounting below reports the same set).
    # The layout: every canonical design/ and protocol/ path the
    # starter renders is placed where this tree keeps its folders.
    authored.setdefault("state/README.md", _state_index())
    authored = {
        relocate_rel(root_path, rel): relocate_text(root_path, text)
        for rel, text in authored.items()
    }
    standing: set[str] = set()
    protocol_dir = tree_path(root_path, 'protocol')
    if protocol_dir.is_dir():
        for pattern in ("route-*.md", "agent-*-setup.md", "operator-*.md"):
            for path in sorted(protocol_dir.glob(pattern)):
                rel = _rel(root_path, path)
                if rel not in authored:
                    standing.add(rel)
        if not plan.cloud and (protocol_dir / "refactorer.md").is_file():
            standing.add(relocate_rel(root_path, "protocol/refactorer.md"))
        # Module docs an earlier selection laid down that this
        # plan does not render — a module deselected, or (issue
        # #556) a scenario change to a profile that does not
        # carry it: the same left-standing treatment, so a
        # changed tree's index stays truthful about the docs
        # that stand in it instead of failing its own routing
        # check over rows it dropped.
        for path in sorted(protocol_dir.glob("*.md")):
            rel = _rel(root_path, path)
            if rel not in authored and _is_starter_path(canonical_rel(root_path, rel)):
                standing.add(rel)
    for profile in declared_in_tree[1]:
        for path, _what in profile.files:
            if (path.startswith("protocol/") and path.endswith(".md")
                    and path not in authored
                    and (root_path / path).is_file()):
                standing.add(path)
    if standing:
        plan.standing = tuple(sorted(standing))
        authored[relocate_rel(root_path, "protocol/README.md")] = relocate_text(root_path, _protocol_index(plan))
    section = relocate_text(root_path, _agents_section(plan))

    # An existing corpus the starter did not write: classify
    # first (the #139 migration rule). The starter's own files
    # are exempt — a re-run over its own lay-down is the
    # idempotence path below, not a migration.
    corpus = _existing_corpus(root_path, authored)
    if corpus:
        return fail(
            "existing-corpus",
            "This tree already has design/protocol docs the starter "
            f"did not write ({len(corpus)} of them, e.g. "
            f"{corpus[0]}). Laying the starter over a living corpus "
            "is a migration, and a migration starts from the "
            "classification worksheet, not from a lay-down: run "
            "`gameright setup starter --classify` to print it, "
            "decide each doc's destination with it in view, and "
            "move files by hand. Nothing was written.",
            unclassified=len(corpus),
        )

    # Compare before writing: every authored file, the AGENTS.md
    # section, and the README markers.
    conflicts: list[str] = []
    to_write: dict[str, str] = {}
    skipped = 0
    for rel, text in sorted(authored.items()):
        path = root_path / rel
        if path.is_file():
            if path.read_bytes() == text.encode("utf-8"):
                skipped += 1
                continue
            if not force:
                conflicts.append(rel)
                continue
        to_write[rel] = text
    agents_action, agents_problem = _agents_plan(root_path, section, force)
    if agents_problem:
        return fail("agents-markers-broken", agents_problem)
    if agents_action == "conflict":
        conflicts.append(f"{AGENTS_REL} (the starter section)")
    if conflicts:
        return fail(
            "files-differ",
            "These files already exist with different content; the "
            "starter never overwrites silently: "
            + ", ".join(conflicts)
            + ". Merge by hand, or re-run with --force to replace "
            "them deliberately. Nothing was written.",
            conflicts=len(conflicts),
        )

    # Create-once files stand outside the comparison entirely:
    # an existing one is the adopter's — reported by name and
    # left byte-for-byte as it stands; an absent one joins the
    # write set. They never conflict, and --force does not
    # reach them.
    create_once = {
        relocate_rel(root_path, rel): relocate_text(root_path, text)
        for rel, text in _create_once_files(plan).items()
    }
    create_once_present: list[str] = []
    for rel, text in sorted(create_once.items()):
        if (root_path / rel).is_file():
            create_once_present.append(rel)
        else:
            to_write[rel] = text
    readme_action = _readme_plan(root_path)

    # ---- write the authored files -------------------------------------
    written: list[str] = []
    for rel, text in sorted(to_write.items()):
        path = root_path / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")
        written.append(rel)
    if agents_action == "create":
        (root_path / AGENTS_REL).write_text(section + "\n", encoding="utf-8", newline="\n")
        written.append(AGENTS_REL)
    elif agents_action == "append":
        path = root_path / AGENTS_REL
        text = path.read_text(encoding="utf-8")
        joiner = "" if text.endswith("\n\n") else ("\n" if text.endswith("\n") else "\n\n")
        path.write_text(text + joiner + section + "\n", encoding="utf-8", newline="\n")
        written.append(AGENTS_REL)
    elif agents_action == "replace":
        path = root_path / AGENTS_REL
        text = path.read_text(encoding="utf-8")
        begin = text.index(STARTER_BEGIN)
        end = text.index(STARTER_END) + len(STARTER_END)
        path.write_text(text[:begin] + section + text[end:], encoding="utf-8", newline="\n")
        written.append(AGENTS_REL)
    if readme_action == "create":
        (root_path / README_REL).write_text(
            "# <Project name — the owner replaces this>\n"
            "\n"
            "<What this project is, in the owner's words. The "
            "starter does not guess; this paragraph is the owner's "
            "to write. The plan below is generated from "
            + relocate_rel(root_path, "design/roadmap.yaml") + ".>\n"
            "\n"
            "## Progress\n"
            "\n"
            f"{ROADMAP_BEGIN}\n{ROADMAP_END}\n",
            encoding="utf-8", newline="\n",
        )
        written.append(README_REL)
    elif readme_action == "append-markers":
        path = root_path / README_REL
        text = path.read_text(encoding="utf-8")
        joiner = "" if text.endswith("\n\n") else ("\n" if text.endswith("\n") else "\n\n")
        path.write_text(
            text + joiner + "## Progress\n\n" + f"{ROADMAP_BEGIN}\n{ROADMAP_END}\n",
            encoding="utf-8", newline="\n",
        )
        written.append(README_REL)
    unreleased = root_path / UNRELEASED_REL
    if not unreleased.is_dir():
        unreleased.mkdir(parents=True, exist_ok=True)
        written.append(UNRELEASED_REL + "/")
    fields["written"] = len(written)
    fields["skipped"] = skipped

    # The create-once accounting: each file is named in the
    # output — written now, or already present and left exactly
    # as it stands — and its presence is verified. Content is
    # never looked at: both files are the adopter's business
    # from the moment they exist.
    for rel in sorted(create_once):
        if rel in create_once_present:
            lines.append(
                f"create-once: {rel} already exists — left exactly "
                "as it stands (never compared or overwritten)"
            )
        else:
            lines.append(
                f"create-once: {rel} written — the starter never "
                "touches it again"
            )
    fields["create_once_written"] = len(create_once) - len(create_once_present)
    fields["create_once_present"] = len(create_once_present)
    missing_once = [rel for rel in create_once if not (root_path / rel).is_file()]
    if missing_once:
        return fail(
            "create-once-missing",
            "A create-once file is missing after the write phase: "
            + ", ".join(missing_once)
            + ". The rest of the lay-down is written; fix the "
            "cause and re-run — a re-run completes the rest.",
        )

    # Set by the platform record's act below when this run
    # records the tree's platform for the first time; the CI
    # act reads it to classify the standing workflows against
    # the previously-effective stated form (issue #946).
    platform_first_recording = False

    # The scenario record (issue #556): a run that names a
    # profile keeps the block in SETUP_NOTES.md current —
    # the one part of a create-once file the starter still
    # maintains, between its markers only, the way `setup
    # proof` maintains its block in the same file. A fresh
    # lay-down's frame already carries the block (the plan
    # rendered it), so this writes only when the file on
    # disk disagrees with the named profile: the first
    # recording on an existing tree, and every change.
    # The posture keys (issue #944) ride the same act: a
    # run naming either key keeps the block's posture
    # current on the same terms.
    if scenario is not None or posture_named:
        notes_path = root_path / SETUP_NOTES_REL
        notes_text = notes_path.read_text(
            encoding="utf-8", errors="replace")
        on_disk = scenarioprofile.parse_scenario(notes_text)
        on_disk_posture, _ = scenarioprofile.parse_posture(notes_text)
        if on_disk != eff_scenario or on_disk_posture != eff_posture:
            carry_posture = (
                posture_named
                or on_disk_posture != scenarioprofile.DEFAULT_POSTURE
                or eff_posture != scenarioprofile.DEFAULT_POSTURE
            )
            scenarioprofile.write_block(
                notes_path, eff_scenario, date.today().isoformat(),
                eff_posture if carry_posture else None,
            )
            if scenario is not None and on_disk != eff_scenario:
                if recorded_scenario is None:
                    lines.append(
                        f"scenario: the {scenario} profile is recorded "
                        "in SETUP_NOTES.md (the gameright-scenario "
                        "block) — the starter's defaults, `setup "
                        "proof`'s closing set and `setup ci`'s check "
                        "set read it back from there."
                    )
                else:
                    lines.append(
                        f"scenario: changed from {recorded_scenario} "
                        f"to {scenario} — the block in SETUP_NOTES.md "
                        "is rewritten. In `setup proof`, the steps "
                        f"the {scenario} profile's closing set adds "
                        "stand owed and the steps it drops take no "
                        "part; the fingerprinted steps' verdicts are "
                        "untouched — the profile is not among their "
                        "inputs."
                    )
            if posture_named and on_disk_posture != eff_posture:
                lines.append(
                    "posture: source control "
                    f"{eff_posture.source_control}, read-only "
                    f"{'on' if eff_posture.read_only else 'off'}, "
                    "understand-web-search "
                    f"{'on' if eff_posture.understand_web_search else 'off'} "
                    "is recorded in SETUP_NOTES.md (the "
                    "gameright-scenario block) — the governed "
                    "surfaces read it back from there."
                )
        # The platform record (issue #946) rides the same
        # block-keeping act: a run that maintains the
        # scenario block also records the platform it
        # detects on a tree carrying no platform block —
        # the first recording on an existing tree. A plain
        # re-run writes nothing in the create-once file,
        # the create-once discipline; a block already
        # standing is the tree's declared fact and is left
        # exactly as it stands.
        if platformfact.parse_platform(
            notes_path.read_text(encoding="utf-8", errors="replace")
        ) is None:
            detected = platformfact.detect_platform()
            platformfact.write_block(
                notes_path, detected, date.today().isoformat()
            )
            platform_first_recording = True
            lines.append(
                f"platform: the {detected} platform is recorded "
                "in SETUP_NOTES.md (the gameright-platform "
                "block) — the platform this setup serves, "
                "detected by the starter; the generated CI's "
                "runner form reads it back from there."
            )

    # The engine record (issue #949): the same discipline
    # as the scenario record — a run that names an engine
    # keeps the block in SETUP_NOTES.md current, between
    # its markers only. A fresh lay-down's frame already
    # carries the block, so this writes only when the file
    # on disk disagrees with the named engine.
    if engine is not None:
        notes_path = root_path / SETUP_NOTES_REL
        on_disk = enginefact.parse_engine(
            notes_path.read_text(encoding="utf-8", errors="replace")
        )
        if on_disk != engine:
            enginefact.write_block(
                notes_path, engine, date.today().isoformat()
            )
            if recorded_engine is None:
                lines.append(
                    f"engine: the {engine} engine fact is "
                    "recorded in SETUP_NOTES.md (the "
                    "gameright-engine block) — the surfaces "
                    "whose behaviour differs by engine read "
                    "it back from there to say which engine "
                    "they took."
                )
            else:
                lines.append(
                    f"engine: changed from {recorded_engine} "
                    f"to {engine} — the block in SETUP_NOTES.md "
                    "is rewritten."
                )

    # Route-family files an earlier lay-down wrote that this
    # declaration no longer renders (issue #557 S2): they stay
    # starter-owned by their path family and are reported by
    # name — never silently orphaned, and never removed by the
    # starter. (The declaration-vs-files audit is slice S3's
    # drift check; this is the lay-down's own accounting.)
    leftovers: set[str] = set()
    protocol_dir = tree_path(root_path, 'protocol')
    if protocol_dir.is_dir():
        for pattern in ("route-*.md", "agent-*-setup.md", "operator-*.md"):
            for path in sorted(protocol_dir.glob(pattern)):
                rel = _rel(root_path, path)
                if rel not in authored:
                    leftovers.add(rel)
        if not plan.cloud and (protocol_dir / "refactorer.md").is_file():
            leftovers.add(relocate_rel(root_path, "protocol/refactorer.md"))
        for path in sorted(protocol_dir.glob("*.md")):
            rel = _rel(root_path, path)
            if rel not in authored and _is_starter_path(canonical_rel(root_path, rel)):
                leftovers.add(rel)
    for profile in declared_in_tree[1]:
        for path, _what in profile.files:
            if path not in authored and (root_path / path).is_file():
                leftovers.add(path)
    for rel in sorted(leftovers):
        lines.append(
            f"left standing: {rel} — a starter-owned file this "
            "run does not render; it is not compared or "
            "removed (delete it by hand, or declare the route, "
            "profile or module selection that renders it)"
        )
    fields["left_standing"] = len(leftovers)

    # ---- the generated surfaces, through their owning commands --------
    generated: list[str] = []
    gen_failures: list[str] = []
    if not (tree_path(root_path, 'design/roadmap.yaml')).is_file():
        argv = ["doc", "roadmap", "init", "--root", str(root_path)]
        if roadmap_mode != "milestones":
            argv += ["--mode", roadmap_mode]
        code, glines = _run_cli(argv)
        if code == 0:
            generated.append("design/roadmap.yaml (doc roadmap init)")
        else:
            gen_failures.append(f"doc roadmap init: {_result_line(glines)}")
    code, glines = _run_cli(["doc", "roadmap", "render", "--root", str(root_path)])
    if code == 0:
        generated.append("ROADMAP.md + roadmap-badge.json + the README block (doc roadmap render)")
    else:
        gen_failures.append(f"doc roadmap render: {_result_line(glines)}")
    if not (tree_path(root_path, 'design/tasks')).is_dir():
        code, glines = _run_cli([
            "doc", "task", "new",
            "--id", STARTER_TASK_ID, "--owner", "docs",
            "--title", STARTER_TASK_TITLE,
            "--done-when",
            "design/overview.md, design/constraints.md and the "
            f"first-topic door (design/{topic}.md) carry the "
            "project's real answers instead of the starter's "
            "prompts, and the routes, the indexes and the code "
            "map describe the project as it now stands",
            "--resume",
            "Open design/overview.md and answer its questions in "
            "place; then design/constraints.md; then the "
            f"first-topic door (design/{topic}.md). Keep the "
            "indexes and design/routes.yaml true in the same "
            "change, and run the checks (protocol/prove.md).",
            "--body",
            "## Steps\n"
            "\n"
            "- [ ] Answer the overview's questions in place "
            "(purpose, scope, principles, non-goals, acceptance).\n"
            "- [ ] Write the real hard constraints.\n"
            "- [ ] Rename or replace the first-topic door: the "
            "file, its routes.yaml door and the design index row "
            "move in one change.\n"
            "- [ ] Add the first code-map row when the first code "
            "lands, in the same change as the code.\n"
            "- [ ] Settle the protocol docs: replace each Status "
            "line's prompt with the real lifecycle, owner and "
            "date as each doc is adopted.\n"
            "- [ ] Record the project's actor surfaces if they "
            "differ from the default (re-run `gameright setup "
            "starter --surface <name>`), and pick any opt-in "
            "modules the project wants (`--module`).\n",
            "--root", str(root_path),
        ])
        if code == 0:
            generated.append(f"design/tasks/ + the {STARTER_TASK_ID} task (doc task new)")
        else:
            gen_failures.append(f"doc task new: {_result_line(glines)}")
    fields["generated"] = len(generated)
    if gen_failures:
        return fail(
            "generator-failed",
            "A generator failed mid-lay-down: "
            + "; ".join(gen_failures)
            + ". The authored files are written; fix the cause "
            "and re-run — a re-run skips what already matches "
            "and completes the rest.",
        )

    # ---- CI at lay-down (the #141 lesson) ------------------------------
    # The posture (issue #1124): the generation phase takes
    # the behaviour `setup ci` itself takes — under the
    # local-git and none postures the CI render stands down
    # by name, through the same stand-down the command's
    # handler consults (same surface, same sentence), so a
    # lay-down on such a tree writes no GitHub-shaped
    # workflow files behind the posture's back. The block
    # on disk carries this run's effective posture by now:
    # the authored write and the block-keeping act above
    # both precede generation. Workflow files of the
    # generator's family already standing (an earlier
    # github-posture run rendered them) are left standing —
    # named, never compared or removed: the posture governs
    # what this run renders, and #944's discipline reaches
    # no further (the stated form stands on issue #1124).
    ci_down = github_stand_down(
        root_path, "The CI setup", cisetup.CI_STAND_DOWN_DISABLES,
    )
    if ci_down is not None and ci_down.status == "FAIL":
        return Found(
            lines=lines + [f"ci: {line}" for line in ci_down.lines],
            status="FAIL",
            fields={**fields, "error": "posture-unreadable"},
        )
    if ci_down is not None:
        lines += [f"ci: {line}" for line in ci_down.lines]
        fields["ci_stood_down"] = True
        ci_left_standing = [
            rel for rel in cisetup.CI_WORKFLOW_RELS
            if (root_path / rel).is_file()
        ]
        for rel in ci_left_standing:
            lines.append(
                f"ci: left standing: {rel} — a CI workflow file "
                "this run does not render under the tree's "
                f"{eff_posture.source_control} posture; it is "
                "not compared or removed (delete it by hand, "
                "or return the tree to the github posture and "
                "re-run to render it again)"
            )
        fields["ci_left_standing"] = len(ci_left_standing)
    else:
        ci = cisetup.build_ci(
            root_path, force=force,
            first_recording=platform_first_recording,
        )
        lines += [f"ci: {line}" for line in ci.lines]
        if ci.status == "FAIL":
            return Found(
                lines=lines,
                status="FAIL",
                fields={**fields, "error": ci.fields.get("error", "ci-failed")},
            )

    # ---- prove the lay-down against its own checkers -------------------
    checks_passed = 0
    for name, argv in FINISHING_CHECKS:
        code, glines = _run_cli(argv + ["--root", str(root_path)])
        lines.append(f"check {name}: {_result_line(glines)}")
        if code == 0:
            checks_passed += 1
    fields["checks"] = f"{checks_passed}/{len(FINISHING_CHECKS)}"
    if checks_passed != len(FINISHING_CHECKS):
        return Found(
            lines=lines + [
                "The laid-down tree does not pass its own checks "
                f"({checks_passed} of {len(FINISHING_CHECKS)} passed; "
                "see the check lines above). The starter's output "
                "must pass the starter's checkers; the failing "
                "check names what to fix."
            ],
            status="FAIL",
            fields={**fields, "error": "checks-failed"},
        )

    lines.insert(0, (
        f"starter: {len(written)} file(s) written, {skipped} already "
        f"in place, {len(generated)} generated surface(s) via their "
        "owning commands"
    ))
    if selected:
        lines.append(f"modules: {', '.join(selected)}")
    fields["changed"] = len(written) + len(generated)
    return Found(lines=lines, status="PASS", fields=fields)


# ---------------------------------------------------------------------------
# the classification worksheet (--classify)
# ---------------------------------------------------------------------------

# Filename families the demo's audit found carrying protocol
# content inside design/ (issue #139 §3.5): a design doc whose
# name wears one of these is a protocol candidate whatever its
# header says.
_PROTOCOL_NAME_PREFIXES = (
    "build-", "web-", "bot-", "tools-", "refactor-", "versioning-",
    "doc-", "session-", "machine-", "language-", "pc-",
)


def _header_status(text: str) -> str:
    for line in text.splitlines()[:15]:
        if line.startswith("Status:"):
            return line.split(":", 1)[1].strip()
        if line.startswith("## "):
            break
    return "(none)"


def _routes_roles(data: dict) -> dict[str, list[str]]:
    """path -> the roles the routes file gives it."""
    roles: dict[str, list[str]] = {}

    def add(path, role):
        if isinstance(path, str) and path.endswith(".md"):
            roles.setdefault(path, []).append(role)

    boot = data.get("boot") or {}
    if isinstance(boot, dict):
        add(boot.get("agents"), "boot")
        paths = boot.get("paths") or {}
        if isinstance(paths, dict):
            for value in paths.values():
                add(value, "boot path")

    def walk_requires(node):
        if isinstance(node, dict):
            for value in node.values():
                walk_requires(value)
        elif isinstance(node, list):
            for item in node:
                add(item, "required")

    walk_requires(data.get("requires") or {})
    indexes = data.get("indexes") or {}
    if isinstance(indexes, dict):
        for value in indexes.values():
            add(value, "index")
    doors = data.get("doors") or {}
    if isinstance(doors, dict):
        for door in doors.values():
            if isinstance(door, dict):
                add(door.get("file"), "door")
                jobs = door.get("jobs") or {}
                values = jobs.values() if isinstance(jobs, dict) else jobs
                for value in values:
                    add(value, "job doc")
    gates = data.get("gates") or {}
    if isinstance(gates, dict):
        for gate in gates.values():
            if isinstance(gate, dict):
                add(gate.get("file"), "gate")
    human = data.get("human") or []
    if isinstance(human, list):
        for item in human:
            add(item, "human")
    return roles


def _classify_doc(rel: str, status: str) -> tuple[str, str]:
    """(functional class, proposed destination) from the signals
    available without reading minds: the folder, the header
    kind, the filename family. A doc whose signals disagree is
    a hybrid, and the worksheet says so — a human decides those,
    per the #139 migration rule."""
    name = rel.rsplit("/", 1)[-1]
    kind = status.lower()
    if rel.startswith("protocol/"):
        return "protocol", "stays in protocol/"
    if name == "README.md" or kind.startswith("index"):
        return "index", "stays (an index stays where it fronts)"
    protocol_named = name.startswith(_PROTOCOL_NAME_PREFIXES)
    if "protocol" in kind:
        return "protocol", f"protocol/{name}"
    if protocol_named and kind.startswith("current plan"):
        return (
            "hybrid — header says design, name says protocol",
            "decide: split it, or assign it whole with the reason recorded",
        )
    if protocol_named:
        return "protocol (by name)", f"protocol/{name}"
    if "record" in kind:
        return "record", "stays in design/ (a record)"
    if kind.startswith("current plan"):
        return "design", "stays in design/"
    return "design (by folder; the header gives no other signal)", "stays in design/"


def classify_tree(root) -> Found:
    """The classification worksheet: every design/ and
    protocol/ doc with its routes role, header status,
    functional class and proposed destination. Writes nothing;
    the worksheet precedes any move (issue #139 §7)."""
    root_path = Path(root)
    if not root_path.is_dir():
        return _missing_root(root_path, "a tree to classify")
    data: dict = {}
    routes_path = tree_path(root_path, 'design/routes.yaml')
    if routes_path.is_file():
        data, problem = read_routes(routes_path)
        if problem:
            return Found(
                lines=[problem],
                status="FAIL",
                fields={"error": "routes-unreadable", "docs": 0},
            )
    roles = _routes_roles(data)
    lines: list[str] = []
    counts: dict[str, int] = {}
    total = 0
    for folder in ("design", "protocol"):
        base = tree_path(root_path, folder)
        if not base.is_dir():
            continue
        for path in sorted(base.rglob("*.md")):
            rel = _rel(root_path, path)
            if canonical_rel(root_path, rel).startswith(CORPUS_EXEMPT_PREFIXES):
                continue
            total += 1
            status = _header_status(path.read_text(encoding="utf-8", errors="replace"))
            cls, dest = _classify_doc(canonical_rel(root_path, rel), status)
            key = cls.split(" ")[0]
            counts[key] = counts.get(key, 0) + 1
            role = ", ".join(roles.get(rel, ["unrouted"]))
            lines.append(
                f"{rel} | role: {role} | status: {status} | class: {cls} | -> {dest}"
            )
    if total == 0:
        lines.append(
            "No design/ or protocol/ docs to classify — the tree "
            "has no corpus yet; `gameright setup starter` lays the "
            "core down directly."
        )
    else:
        lines.append(
            "The worksheet only: nothing was moved. Work it top "
            "to bottom — for each doc, confirm the class, then "
            "move it to its destination by hand (routes, indexes "
            "and citing docs move in the same change), or record "
            "why it stays."
        )
    fields: dict = {"docs": total}
    for key, count in sorted(counts.items()):
        fields[key] = count
    return Found(lines=lines, status="INFO", fields=fields)


# ---------------------------------------------------------------------------
# the command handler
# ---------------------------------------------------------------------------


def _starter_root(ctx) -> tuple[Path, bool]:
    """The starter's root, and whether the run created it.

    Every other command resolves its root by the marker walk
    and refuses plainly when no ancestor carries a marker
    (issue #137). The starter is the one exception, because
    it is the command that creates the markers: run bare in
    an empty directory — the documented clean case — no root
    can resolve, and refusing there makes the lay-down
    impossible in its in-place form (issue #567). So when no
    --root was given and no root resolves, the working
    directory itself is the root. The fallback is the
    caller's own directory, never an invented parent, and it
    changes only where the lay-down anchors, never what it
    writes."""
    if getattr(ctx.args, "root", None):
        return _root(ctx), False
    cwd = Path.cwd().resolve()
    root = _tree_root_from(cwd)
    if root is not None:
        return root, False
    return cwd, True


def starter(ctx):
    """Lay down the design/protocol starter (or, with
    --classify, print the classification worksheet for an
    existing corpus; or, with --check, read the route drift
    and write nothing)."""
    if getattr(ctx.args, "check", False):
        # The drift read (issue #557, slice S3): a plain read
        # under the ordinary root resolution — the starter's
        # self-created root is a lay-down act, and a check
        # creates nothing.
        from .routedrift import check_route_drift

        found = check_route_drift(_root(ctx))
        ctx.out.extend(found.lines)
        return found.status, dict(found.fields)
    root, created = _starter_root(ctx)
    if not getattr(ctx.args, "classify", False):
        # The read-only posture (issues #944, #1123): a lay-down
        # on a read-only tree stands down by name — except a run
        # naming a posture state, which is the posture's own
        # change act (the block is recorded and changed by a
        # starter run naming one, docs/setup.md) and proceeds
        # through build_starter, which reads the recorded
        # posture itself. The --check drift read above and the
        # --classify worksheet are reads and never reach here.
        naming_posture = (
            getattr(ctx.args, "source_control", None) is not None
            or getattr(ctx.args, "read_only", None) is not None
            or getattr(ctx.args, "understand_web_search", None) is not None
        )
        if not naming_posture:
            down = read_only_stand_down(
                root, "The starter", "its lay-down of the starter tree"
            )
            if down is not None:
                ctx.out.extend(down.lines)
                return down.status, dict(down.fields)
    if getattr(ctx.args, "classify", False):
        found = classify_tree(root)
    else:
        found = build_starter(
            root,
            topic=getattr(ctx.args, "topic", None) or "first-topic",
            surfaces=tuple(getattr(ctx.args, "surface", None) or ()),
            code_roots=tuple(getattr(ctx.args, "code_root", None) or ()),
            modules=tuple(getattr(ctx.args, "module", None) or ()),
            languages=tuple(getattr(ctx.args, "language", None) or ()),
            machines=tuple(getattr(ctx.args, "machine", None) or ()),
            tool_areas=tuple(getattr(ctx.args, "tool_area", None) or ()),
            routes=tuple(getattr(ctx.args, "route", None) or ()),
            agents=tuple(getattr(ctx.args, "agent", None) or ()),
            scenario=getattr(ctx.args, "scenario", None),
            engine=getattr(ctx.args, "engine", None),
            source_control=getattr(ctx.args, "source_control", None),
            read_only=getattr(ctx.args, "read_only", None),
            understand_web_search=getattr(
                ctx.args, "understand_web_search", None
            ),
            roadmap_mode=getattr(ctx.args, "roadmap_mode", None) or "milestones",
            force=bool(getattr(ctx.args, "force", False)),
        )
    if created:
        # The self-created root is said on the run's face,
        # ahead of the run's own lines: no ancestor carried a
        # marker, so this directory is the root by the
        # starter's own act, not by resolution.
        found = Found(
            lines=[
                "root: no project root resolved from the working "
                f"directory — no ancestor of {root} carries a "
                "project marker — so the working directory "
                "itself is the root: the starter creates its "
                "own root here (the documented clean case).",
                *found.lines,
            ],
            status=found.status,
            fields={
                **found.fields,
                "root": str(root),
                "root_source": "working-directory",
            },
        )
    ctx.out.extend(found.lines)
    return found.status, dict(found.fields)
