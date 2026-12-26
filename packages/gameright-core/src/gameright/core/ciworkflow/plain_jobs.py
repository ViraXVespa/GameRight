from __future__ import annotations
from ..ciform import GUARD_TOOL_REL, CiForm, CoupledForm, HomeForm, guard_name
from .doc_2 import SURFACE_ORDER


# The plain jobs: surface key -> (job, step name, command,
# board read). A board-read job's check reads the board
# through `gh` — the roadmap check, whose derivation reads
# the cited issues' live states — which matters only in the
# gated shape, where the job carries its own permissions
# and token; the plain shape's stored-basis read needs
# neither, and stands as it always has.
_PLAIN_JOBS = {
    "roadmap": (
        "roadmap", "Check the roadmap",
        "gameright doc roadmap check --root .", True,
    ),
    "code-map": (
        "code-map", "Check the code map",
        "gameright doc code-map check --root .", False,
    ),
    "contracts": (
        "contracts", "Check the CLI contracts",
        "gameright prove contracts", False,
    ),
    "load-graph": (
        "load-graph", "Check the routing graph",
        "gameright prove load-graph --root .", False,
    ),
    "routes": (
        "routes", "Check the route files against their declaration",
        "gameright setup starter --check --root .", False,
    ),
    "claims": (
        "claims", "Check the claims",
        "gameright status claims-check --root .", False,
    ),
    "decisions": (
        "decisions", "Check the decisions register",
        "gameright status decisions-check --root .", False,
    ),
    "gates": (
        "gates", "Check the gates registry",
        "gameright status gates-check --root .", False,
    ),
    "tasks": (
        "tasks", "Check the task files",
        "gameright doc task check --root .", False,
    ),
    "file-cap": (
        "file-cap", "Check the file caps",
        "gameright prove file-cap --root .", False,
    ),
    "floor-check": (
        "floor-check", "Check the language-version floors",
        "gameright prove floor-check --root .", False,
    ),
    "script-cap": (
        "script-cap", "Check the script caps",
        "gameright prove script-cap --root .", False,
    ),
}


# The package whose registry carries each job surface's
# check command — the toolset a coupled consumer's install
# must carry for the surface's job to run its command at
# all (issue #826). Core's own surfaces stand on
# gameright-core, the partner's core dist; the doc, prove
# and godot toolsets are optional consumptions, and a
# coupling declaration names exactly the ones the tree
# takes. The map binds only the coupled form's wiring: the
# published form's install carries every toolset.
SURFACE_TOOLSETS = {
    "changelog": "gameright-core",
    "roadmap": "gameright-doc",
    "code-map": "gameright-doc",
    "contracts": "gameright-prove",
    "load-graph": "gameright-prove",
    "routes": "gameright-core",
    "claims": "gameright-core",
    "decisions": "gameright-core",
    "gates": "gameright-core",
    "tasks": "gameright-doc",
    "file-cap": "gameright-prove",
    "floor-check": "gameright-prove",
    "script-cap": "gameright-godot",
    "prove": "gameright-prove",
    "affected-tests": "gameright-prove",
}


def surface_command(key: str) -> str:
    """The command a job surface's job runs, without its
    tree arguments — the stated form the generation-time
    words name. The plain jobs carry theirs in _PLAIN_JOBS;
    the diff-driven jobs name theirs here."""
    if key in _PLAIN_JOBS:
        return _PLAIN_JOBS[key][2].partition(" --")[0]
    if key == "changelog":
        return "gameright doc changelog check"
    if key == "affected-tests":
        return "gameright prove affected-tests"
    return "gameright prove prove"


def unwired_surfaces(
    surfaces: list[str], form: CiForm
) -> list[str]:
    """The job surfaces among ``surfaces`` the coupled form
    does not wire, in workflow order (issue #826).

    A coupled consumer's install carries exactly the
    toolsets its coupling declaration names, so a job whose
    check an unconsumed toolset registers would run a
    command its own install does not carry — red from its
    first run, saying nothing about the tree (the deps
    shape, issue #361, on the toolset axis). Such a surface
    is detected and reported, and a comment stands in the
    workflow where its job would have stood, but no job is
    wired. The published and home forms wire every surface:
    their installs carry every toolset.
    """
    if not isinstance(form, CoupledForm):
        return []
    return [
        key
        for key in SURFACE_ORDER
        if key in surfaces
        and key in SURFACE_TOOLSETS
        and SURFACE_TOOLSETS[key] not in form.packages
    ]


def _unwired_comment(key: str) -> list[str]:
    """The comment the generated workflow carries where an
    unwired surface's job would have stood (issue #826):
    the scoping, named in place, in the no-job comments'
    shape."""
    package = SURFACE_TOOLSETS[key]
    return [
        f"  # No {key} job, deliberately (issue #826): the tree carries",
        f"  # the {key} surface, but its check (`{surface_command(key)}`)",
        f"  # is registered by the {package} toolset, which this tree's",
        "  # coupling declaration does not consume — the job's own",
        "  # install would not carry the command, so the job would be",
        "  # red from its first run without saying anything about this",
        "  # tree. The job is wired when the declaration consumes",
        f"  # {package}.",
    ]


def gated_surfaces(
    surfaces: list[str],
    guards: frozenset[str],
    form: CiForm = None,
) -> list[str]:
    """The plain surfaces among ``surfaces`` the guard
    registry gates, in workflow order: a surface is gated
    when it is a plain job and the registry names its guard.
    The diff-driven jobs and the jobless surfaces are never
    gated (the module docstring tells why). An unwired
    surface (issue #826) has no job to gate, so it never
    stands here.
    """
    unwired = unwired_surfaces(surfaces, form)
    return [
        key
        for key in SURFACE_ORDER
        if key in surfaces
        and key in _PLAIN_JOBS
        and key not in unwired
        and guard_name(key) in guards
    ]


# The header lines the harness's own tree's workflow
# carries: the form, stated in place, on the coupled
# header's terms.
HOME_HEADER = [
    "#",
    "# This tree is the harness's own (it carries the harness",
    "# source in packages/): every job installs gameright from",
    "# the checkout itself, so the checks judge the tree with",
    "# the tree's own build — new commands exist the moment they",
    "# are built, and the rules applied are the tree's rules",
    "# (issue #902). No job installs a published copy: the",
    "# published package is proved at release time and by the",
    "# release benchmarks, not by pull-request self-judgement.",
    "# The version each job reports is the checkout's, with",
    "# its head.",
]
