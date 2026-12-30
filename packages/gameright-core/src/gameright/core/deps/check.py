"""Piece of the split module."""
from __future__ import annotations
import os
import shutil
import sys
from pathlib import Path
from ..platformfact import detect_platform
from .manifests import CARRIED_OWNER, Dep, DepStatus, _VERSION_TOKEN
from .probe import _below_floor, _default_exists, _default_module_version, _default_probe, _resolve_program


def check_dep(
    dep: Dep,
    *,
    environ,
    which,
    exists,
    glob_home,
    probe,
    python_version,
    module_version,
    platform: str = "",
) -> DepStatus:
    platform = platform or detect_platform()
    if not dep.applies_to(platform):
        return DepStatus(dep, False, applicable=False)
    if dep.kind == "python":
        version = ".".join(str(p) for p in python_version[:3])
        if dep.min_version and _below_floor(version, dep.min_version):
            return DepStatus(
                dep, False, "this interpreter", version,
                f"Python {dep.min_version} or newer is required",
            )
        return DepStatus(dep, True, "this interpreter", version)
    if dep.kind == "python-module":
        version = module_version(dep.module)
        if version is None:
            return DepStatus(dep, False)
        return DepStatus(dep, True, f"module {dep.module}", version)
    path, how = _resolve_program(
        dep, environ, which, exists, glob_home, platform=platform
    )
    if not path:
        return DepStatus(dep, False)
    version = ""
    if dep.version_args:
        line = probe([path, *dep.version_args])
        match = _VERSION_TOKEN.search(line)
        version = match.group(0) if match else ""
    problem = ""
    if dep.min_version and version and _below_floor(version, dep.min_version):
        problem = f"version {version} is below the {dep.min_version} floor"
    return DepStatus(dep, not problem, f"{how}: {path}", version, problem)


def check_all(deps: list[Dep], **seams) -> list[DepStatus]:
    """Check every dep; seams default to the real host. The
    ``platform`` seam names the host platform the deps are judged
    against (issue #2296) — the running platform when unnamed."""
    environ = seams.get("environ")
    home = seams.get("home")
    return [
        check_dep(
            dep,
            environ=os.environ if environ is None else environ,
            which=seams.get("which") or shutil.which,
            exists=seams.get("exists") or _default_exists,
            glob_home=seams.get("glob_home")
            or (lambda pattern: sorted(
                str(p) for p in (Path.home() if home is None else home).glob(pattern)
            )),
            probe=seams.get("probe") or _default_probe,
            python_version=seams.get("python_version") or sys.version_info,
            module_version=seams.get("module_version") or _default_module_version,
            platform=seams.get("platform") or detect_platform(),
        )
        for dep in deps
    ]


def deps(ctx) -> tuple[str, dict]:
    """``gameright prove deps``: report the declared deps against this machine.

    The universe is the aggregated manifest of the toolsets actually
    installed, plus the carried manifest of the tree the command
    runs in (``deps_sources``, issue #856): a dep
    is judged while a toolset that declares it is installed, or
    while the tree it is run in declares it. An empty universe — no
    installed toolset declaring anything, and no carried manifest —
    is an INFO in plain words, never a vacuous PASS (issue #64's
    rule).
    """
    # Looked up on the facade, where tests patch these seams.
    from gameright.core import deps

    try:
        sources = deps.deps_sources(ctx)
        manifest = deps.load_manifests(sources)
    except (OSError, ValueError) as exc:
        ctx.out.line(f"Cannot read the dependency manifest: {exc}")
        return "FAIL", {"manifest": "unreadable"}
    carried_set = next(
        (paths for owner, paths in sources if owner == CARRIED_OWNER),
        None,
    )
    carried = None
    if carried_set is not None:
        normalized = deps._source_paths(carried_set)
        # A one-file set names its file; a fragment set names the
        # folder its files stand in.
        carried = (
            normalized[0] if len(normalized) == 1 else normalized[0].parent
        )
    if carried is not None:
        ctx.out.line(
            f"Also judging this tree's own deps declaration ({carried}) — "
            "its declarations merge with the toolsets'."
        )
    if not manifest:
        ctx.out.line(
            "No installed toolset declares any external deps — there "
            "is nothing to check on this machine."
        )
        return "INFO", {
            "checked": 0,
            "missing_required": 0,
            "missing_optional": 0,
        }
    statuses = check_all(manifest)
    platform = detect_platform()
    # The run's provisioning derivation's stood-down set
    # (issue #2844): a program a gated step stood down —
    # named by the CI tests job from the derivation's own
    # read — is reported as stood down on that derivation,
    # never counted missing. Its absence is the
    # derivation's verdict (no suite in this run consumes
    # it), in issue #2211's form; a local run names none.
    stood_down = {
        name.strip()
        for name in str(
            getattr(getattr(ctx, "args", None), "stood_down", "") or ""
        ).split(",")
        if name.strip()
    }
    stood_down_seen: list[str] = []
    missing_required: list[str] = []
    missing_optional: list[str] = []
    not_applicable: list[str] = []
    for status in statuses:
        dep = status.dep
        label = dep.name + (f" ({dep.module})" if dep.kind == "python-module" else "")
        if not status.applicable:
            not_applicable.append(dep.name)
            ctx.out.line(
                f"n/a      {label} — does not apply on this platform "
                f"({platform}); it applies on "
                f"{', '.join(dep.platforms)}"
            )
            continue
        if status.found:
            version = f" {status.version}" if status.version else ""
            ctx.out.line(f"ok       {label}{version} — {status.where}")
            continue
        if dep.name in stood_down:
            stood_down_seen.append(dep.name)
            ctx.out.line(
                f"stood down  {label} — the run's provisioning "
                "derivation names no consuming suite for it in "
                "this run, so its absence is the derivation's "
                "verdict, not a gap (issue #2844)"
            )
            continue
        bucket = missing_required if dep.required else missing_optional
        bucket.append(dep.name)
        tag = "required" if dep.required else "optional"
        reason = status.problem or "not found"
        ctx.out.line(f"MISSING  {label} ({tag}) — {reason}; needed by {dep.needed_by}")
        ctx.out.line(f"         get it: {dep.get}")
    if missing_required:
        ctx.out.line(
            f"{len(missing_required)} required dep(s) missing — this machine "
            "is not set up for the tools yet."
        )
        status = "FAIL"
    else:
        ctx.out.line("All required deps are present.")
        status = "PASS"
    fields = {
        "checked": len(statuses),
        "missing_required": len(missing_required),
        "missing_optional": len(missing_optional),
        "not_applicable": len(not_applicable),
        "stood_down": len(stood_down_seen),
    }
    if carried is not None:
        fields["carried_manifest"] = str(carried)
    return status, fields
