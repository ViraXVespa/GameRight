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
from .jobs import MAINTENANCE_JOBS
from .plan import _Plan
from .constants import _title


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
        "# gates: the harness's own protocol gates, standing",
        "# here as the worked example they are — kept, renamed,",
        "# or replaced as the project's own systems dictate.",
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
            "  maintenance:",
            "    file: protocol/maintenance.md",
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
        # in the map against it — rendered from MAINTENANCE_JOBS,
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
                f"  {job_id}: protocol/maintenance.md"
                for job_id, _goal, _tools in MAINTENANCE_JOBS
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
