from __future__ import annotations
import subprocess
from pathlib import Path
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
from ..agentroutes import RouteError
from ..found import Found, _git, _missing_root, _root, _subset_scan_problem, _walk, code_roots, file_types, git_stand_down, github_stand_down, parse_routes, read_routes
from ..routedecl import declared_routes
from .form_name import RENDER_COMMANDS, SCRIPT_RENDER_COMMANDS, TREE_RENDER_SURFACES, WORKFLOWS_RENDER_SURFACES


def _declares_routes(data: dict | None) -> bool:
    """Whether a parsed routes mapping declares agent routes
    or profiles under its boot section (issue #557): the route
    drift check's surface, earned by the declaration the check
    itself reads. A boot section whose declaration the reader
    refuses earns no surface here and adds no problem — the
    plain-words refusal is the drift check's and ``doc
    routes``' to give when they run; CI generation stands on
    the doors and caps declarations, as it did before the
    route set joined it."""
    if not isinstance(data, dict):
        return False
    try:
        declared, profiles = declared_routes(data)
    except RouteError:
        return False
    return bool(declared or profiles)


def _declares_doors(data: dict | None) -> bool:
    """Whether a parsed routes mapping declares any doors.

    The routing surfaces (contracts, load-graph) are earned by
    the doors section alone (issue #339): a routes file carried
    only for the caps layer's declarations declares no doors
    and earns neither surface. An empty section declares no
    doors either, and a misshapen one (a list, a scalar) is no
    doors — the reading ``prove load-graph`` itself gives the
    section, so detection and the check agree on the shape.
    """
    if not isinstance(data, dict):
        return False
    doors = data.get("doors")
    return isinstance(doors, dict) and bool(doors)


def renderable_surfaces(surfaces: list[str]) -> list[str]:
    """The surfaces among ``surfaces`` a render can re-render."""
    return [
        key
        for key in SURFACE_ORDER
        if key in surfaces
        and (
            key in RENDER_COMMANDS
            or key in TREE_RENDER_SURFACES
            or key in SCRIPT_RENDER_COMMANDS
            or key in WORKFLOWS_RENDER_SURFACES
        )
    ]


def job_surfaces(
    surfaces: list[str], form: CiForm = None
) -> list[str]:
    """The surfaces among ``surfaces`` that get a job in the workflow.

    In the coupled form a surface whose check an unconsumed
    toolset registers gets no job (issue #826): the surface
    is detected and reported, not wired.
    """
    unwired = unwired_surfaces(surfaces, form)
    return [
        key
        for key in surfaces
        if key not in NO_JOB_SURFACES and key not in unwired
    ]


def _declares_floor(root: Path) -> bool:
    """Whether the tree declares a language-version floor
    (issue #843): any project.godot (its feature version
    is a declaration by standing), or any pyproject.toml
    whose requires-python names a ``>=`` floor. The scan
    is textual — the check itself parses the declarations
    properly when it runs; detection only answers whether
    the declaration stands."""
    import re as _re

    for dirpath, filenames in _walk(root):
        if "project.godot" in filenames:
            return True
        if "pyproject.toml" in filenames:
            try:
                text = (dirpath / "pyproject.toml").read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                continue
            if _re.search(r"requires-python\s*=\s*\"[^\"]*>=\s*\d+\.\d+", text):
                return True
    return False


def _has_typed_files(root: Path, roots: list[str], extensions: tuple[str, ...]) -> bool:
    """Whether any file of the configured types sits under the code roots.

    The only caller tests truthiness, so the walk stops at the first
    match instead of counting every typed file in the tree.
    """
    for rel in roots:
        base = root / rel
        if not base.is_dir():
            continue
        for dirpath, filenames in _walk(base):
            if any(name.lower().endswith(extensions) for name in filenames):
                return True
    return False


def _read_existing(target: Path) -> str | None:
    """The file's text, "" when unreadable, None when absent."""
    if not target.is_file():
        return None
    try:
        return target.read_bytes().decode("utf-8")
    except (OSError, UnicodeDecodeError):
        return ""  # unreadable counts as differing, never as matching


def _git_line(root: Path, *args: str) -> str | None:
    """One line of git output for the tree, or None where
    git cannot answer (no repo, no such ref, no git at
    all): the discovery below treats every silence alike."""
    try:
        proc = subprocess.run(
            ["git", "-C", str(root), *args],
            capture_output=True,
            text=True,
        )
    except OSError:
        return None
    if proc.returncode != 0:
        return None
    return proc.stdout.strip() or None


def discover_default_branch(root: Path) -> str:
    """The tree's default branch name, discovered for
    generation (issue #1010).

    The generated workflows' push triggers name the default
    branch, so the name is discovered, never presumed — the
    changelog base discovery's discipline (changelog/):
    the remote's own pointer first
    (``refs/remotes/origin/HEAD``), then the standing
    ``origin/main`` ref, and ``main`` where neither stands
    to read. The default branch is a fact about the
    remote, not about the checkout: a checkout standing on
    a working branch — every CI checkout of a pull request
    or a dispatched branch stands on one, its remote refs
    fetched for the head alone — is no evidence of it,
    and reading the name from the checkout's own branch
    wrote the working branch into the generated push
    trigger and failed the drift read on a file that
    stood correct, in exactly the shape the board always
    takes (issue #2728). Where neither remote record
    stands to read, the name is not discoverable from the
    checkout, and the standing name governs, so the
    generated read and the standing file agree in every
    git shape. The name is stated in each generated file's
    header beside the trigger that carries it, and every
    generation re-discovers it, so a renamed default branch
    is a regeneration away, never a silent drift.
    """
    target = _git_line(
        root, "symbolic-ref", "--quiet", "refs/remotes/origin/HEAD"
    )
    if target:
        prefix = "refs/remotes/origin/"
        if target.startswith(prefix) and len(target) > len(prefix):
            return target[len(prefix):]
    if (
        _git_line(
            root, "rev-parse", "--verify", "--quiet",
            "refs/remotes/origin/main",
        )
        is not None
    ):
        return "main"
    return "main"
