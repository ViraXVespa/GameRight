from __future__ import annotations
from ..ciform import CiForm, CoupledForm, HomeForm, detect_ci_form
from ..ciworkflow import (
    NO_JOB_SURFACES,
    SURFACE_ORDER,
    SURFACE_TOOLSETS,
    _job_setup_steps,
    _plain_job,  # re-exported: the test suite pins its step shape
    _run_lines,
    BASELINE_BASE_CHECKS,
    gated_surfaces,
    render_workflow,
    surface_command,
    unwired_surfaces,
)
from .surface_titles import COUPLED_NOTE, HOME_NOTE
from .doc_2 import SHOWCASE_SCRIPT_REL


def _form_name(form: CiForm) -> str:
    """A form's name in a run's fields: coupled, home, or
    published (the absence of a form object)."""
    if isinstance(form, CoupledForm):
        return "coupled"
    if isinstance(form, HomeForm):
        return "home"
    return "published"


def _guarded_note(gated: list[str]) -> str:
    """The report line for a guard-declaring tree: which
    surfaces the gate stands on, named — a gate nobody can
    see in the report is a gate nobody can check against
    the tree's registry.
    """
    return (
        "guard gate: the tree declares its guards (the "
        "guard registry in tools/affected_tests.py), and "
        "the generated jobs for "
        + ", ".join(gated)
        + " are gated on the change touching their inputs; "
        "a not-touched job reports a skip verdict instead of "
        "running its check (issue #806)."
)


def _form_notes(form: CiForm, gated: list[str]) -> list[str]:
    """The report lines a tree's form earns."""
    notes: list[str] = []
    if isinstance(form, CoupledForm):
        notes.append(COUPLED_NOTE)
    if isinstance(form, HomeForm):
        notes.append(HOME_NOTE)
    if gated:
        notes.append(_guarded_note(gated))
    return notes


def _unwired_note(key: str) -> str:
    """The report line for a surface the coupled form does
    not wire (issue #826): the surface stands on the tree,
    its check stands on a toolset the tree does not consume,
    and the word stands where the deps note stands for its
    own unwired surface — a generation-time word, not a red
    job."""
    package = SURFACE_TOOLSETS[key]
    return (
        f"{key}: the tree carries the surface, and no job was "
        f"wired for it (issue #826) — its check "
        f"(`{surface_command(key)}`) is registered by the "
        f"{package} toolset, which the tree's coupling "
        "declaration does not consume, so the job's own "
        "install would not carry the command and the job "
        "would be red from its first run without saying "
        "anything about this tree. Consume "
        f"{package} in coupling.toml to wire the job."
    )


def _unwired_notes(surfaces: list[str], form: CiForm) -> list[str]:
    """The report lines for every surface the coupled form
    leaves unwired, in workflow order."""
    return [_unwired_note(key) for key in unwired_surfaces(surfaces, form)]


# The surfaces whose generated files a render can keep fresh:
# surface key -> the render command, as CLI argv words. A surface
# joins only when its regeneration is a mechanical re-derivation
# with no decision left in it; a future render joins by adding its
# surface here, and the renders follow. The code map
# joins under issue #734: its sync reconciles the ticks
# mechanically and leaves standing, named, what only a decision
# can settle — and INFO (standing items remain) exits 0, so the
# render never fails on the authored remainder it cannot take.
RENDER_COMMANDS = {
    "roadmap": ("doc", "roadmap", "render"),
    "code-map": ("doc", "code-map", "sync"),
    # The baselines surface (issue #873): the render is the
    # baselines protocol's landing derivation — every standing
    # baseline re-derived from the tree's measurements
    # against its recorded claims, the committed tree (HEAD) as
    # its own incoming side. Beyond-claim growth refuses, the
    # render fails, and the refusal is named: a raise still
    # takes its recorded, deliberate act, never a silent banking.
    # Under a stood-down gate (issue #1943) the render form
    # reports that growth as a measurement instead: the gate's
    # configuration, not the render, decides what refuses.
    # And the verify read in its scoped (change) form
    # adjudicates a raise-alone refusal as measurement on its
    # own face (issue #2841): the render still refuses, the
    # read — not a landing — reports the growth and stands
    # the surface as committed.
    "baselines": ("prove", "baselines", "--save", "--landing-with", "HEAD", "--render"),
}


# The toolset registering a CLI render's command, for the
# renders whose surface wires no job — SURFACE_TOOLSETS is
# the job surfaces' map, and the baselines surface stands
# in it nowhere (issue #873): its render runs
# `prove baselines`, registered by gameright-prove. The
# verify read's coupled skip reads this map beside
# SURFACE_TOOLSETS.
RENDER_TOOLSETS = {
    "baselines": "gameright-prove",
}


def render_toolset(key: str) -> str | None:
    """The toolset whose registry carries a CLI render's
    command, or None where no toolset stands under it."""
    return SURFACE_TOOLSETS.get(key) or RENDER_TOOLSETS.get(key)


# The renderable surfaces whose render runs the TREE's own code
# rather than the installed CLI's (issue #732): today the registry
# surfaces. Their input is the running code's registry itself, so
# an installed gameright rendering them would render its own
# registry, not the tree's, and stamp its own fingerprint.
# The renders dispatch these through generate.run_tree_generate,
# which regenerates from the tree's own code and verifies the
# regeneration clean. Detection is the
# registry's own source marker (see the surface detection): only the
# registry's source tree carries the surfaces and their generator
# together, so no adopter tree ever renders them.
TREE_RENDER_SURFACES = ("registry", "protocol")


# The renderable surfaces whose render is the tree's own script,
# not a gameright command: surface key -> the script's path in
# the tree. The showcase joins under issue #736: its generator
# (tools/showcase.py) is the tree's own stdlib-only tool — it
# runs where no toolset is installed, which is exactly why it is
# not a CLI command — and the runner invokes it with the running
# interpreter, the same double-render idempotence law applying.
SCRIPT_RENDER_COMMANDS = {
    "showcase": SHOWCASE_SCRIPT_REL,
}


# The renderable surface whose render is the generator's
# own output (issue #738): the CI workflows. Detection is
# the checks workflow's presence — the regeneration
# exists only where the generated workflow stands, and
# that file's presence is the tree's standing CI setup,
# the reading the drift check already gives the file.
# The regeneration itself is run_tree_workflows below.
WORKFLOWS_RENDER_SURFACES = ("workflows",)


# Each tree render's own runner, for the report lines that
# name it: the registry renders by the tree's generator, the
# protocol docs by the tree's protocolsrc (GR #2493).
TREE_RENDER_DISPLAY = {
    "registry": "gameright.core.generate (the tree's own code)",
    "protocol": "gameright.core.protocolsrc (the tree's own code)",
}


def render_display(key: str) -> str:
    """One renderable surface's render command, for the report
    lines that name the renders: a CLI render by its argv words
    (the report's context already names the tool), a script
    render by the command a person would type, a tree render by
    the tree's own generator that runs it."""
    if key in TREE_RENDER_SURFACES:
        return TREE_RENDER_DISPLAY[key]
    if key in SCRIPT_RENDER_COMMANDS:
        return f"python3 {SCRIPT_RENDER_COMMANDS[key]}"
    if key in WORKFLOWS_RENDER_SURFACES:
        return "gameright.core.cisetup (the tree's own generator)"
    return " ".join(RENDER_COMMANDS[key])
