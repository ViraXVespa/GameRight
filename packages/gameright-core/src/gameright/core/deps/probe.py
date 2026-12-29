"""Piece of the split module."""
from __future__ import annotations
import importlib
import os
import shutil
import subprocess
from pathlib import Path
from ..platformfact import detect_platform
from .manifests import Dep, _VERSION_TOKEN


def _version_tuple(text: str) -> tuple[int, ...]:
    match = _VERSION_TOKEN.search(text or "")
    if not match:
        return ()
    return tuple(int(part) for part in match.group(0).split("."))


def _below_floor(version: str, floor: str) -> bool:
    have, want = _version_tuple(version), _version_tuple(floor)
    if not have or not want:
        return False
    width = max(len(have), len(want))
    have += (0,) * (width - len(have))
    want += (0,) * (width - len(want))
    return have < want


def _default_probe(argv: list[str]) -> str:
    """Run a version probe; return its first output line ('' on failure)."""
    try:
        proc = subprocess.run(
            argv, capture_output=True, text=True, timeout=15
        )
    except (OSError, subprocess.SubprocessError):
        return ""
    for line in (proc.stdout + "\n" + proc.stderr).splitlines():
        if line.strip():
            return line.strip()
    return ""


def _default_exists(path: str) -> bool:
    return os.path.isfile(path) and os.access(path, os.X_OK)


def _default_module_version(module: str) -> str | None:
    try:
        imported = importlib.import_module(module)
    except Exception:
        return None
    return str(getattr(imported, "__version__", "") or "")


def _resolve_program(dep: Dep, environ, which, exists, glob_home, platform: str = "") -> tuple[str, str]:
    """Resolve a program dep to (path, how). ('', '') when not found.

    Order mirrors the tools' own discovery: the env var first, then
    PATH, then a pinned install under the home directory. The pinned
    install is the glob that fits ``platform`` (issue #2296) — the
    running platform when none is named: a dep whose per-platform
    table names no entry for the platform has no pinned install
    there.
    """
    if dep.env:
        candidate = str(environ.get(dep.env, "") or "").strip()
        if candidate and exists(candidate):
            return candidate, f"${dep.env}"
    for name in dep.find:
        found = which(name)
        if found:
            return str(found), "PATH"
    glob = dep.glob_for(platform or detect_platform())
    if glob:
        for match in glob_home(glob):
            if exists(match):
                return match, "pinned install"
    return "", ""


def find_program(
    name: str,
    explicit: str | None = None,
    *,
    manifest: list[Dep] | None = None,
    environ=None,
    which=None,
    exists=None,
    glob_home=None,
    home=None,
) -> Path | None:
    """Resolve the program dep ``name`` to the binary to run, or None.

    THE shared finder (step 5 consolidation). Before this, Godot
    discovery existed three times and had diverged: the prove gates'
    copy was the full one (explicit -> $GODOT_BIN -> PATH -> the
    pinned 4.7.2 home install, existence-checked), ship's export copy
    had no pinned-install fallback (so `ship export` found no Godot
    on a machine where Godot lives only as the pinned home install),
    and shot's copy had neither the fallback nor an existence check
    (a bogus --godot came back verbatim and only a later preflight
    caught it). All three call sites now resolve through here, driven
    by the dep's manifest entry — its env var, its PATH names, its
    home glob — so the manifest is the single declaration of how a
    program is found, and `prove deps` reports on exactly the
    resolution the tools perform.

    Order: an explicit caller-named path first — it wins when it
    names a real file, and resolves to None when it does not (never
    a silent fall-through to a different binary than the caller
    asked for); then the manifest order (env, PATH, pinned home
    install), where a candidate must exist *and be executable* —
    the deps check's bar, which the gates' old is-file check did
    not apply to the env/pinned steps.

    The manifests are the declaration, so this reads them (via
    ``load_manifests``: the aggregated per-toolset manifests of the
    toolsets actually installed — so an installed distribution
    honours the env var and the pinned install too).
    Only when no manifest is readable at all (a broken install,
    missing even the bundle) does the finder degrade to the explicit
    path plus a PATH lookup by the dep's own name: the env var and
    the pinned install are manifest-only knowledge and cannot be
    honoured without it.
    """
    # Looked up on the facade, where tests patch these seams.
    from gameright.core import deps

    if explicit:
        path = Path(str(explicit)).expanduser()
        return path if path.is_file() else None
    dep: Dep | None = None
    if manifest is None:
        try:
            manifest = deps.load_manifests()
        except (OSError, ValueError):
            manifest = None
    if manifest is not None:
        dep = next((d for d in manifest if d.name == name), None)
    if dep is None:
        dep = Dep(name=name, kind="program", required=False, find=(name,))
    found, _how = _resolve_program(
        dep,
        os.environ if environ is None else environ,
        which or shutil.which,
        exists or _default_exists,
        glob_home
        or (lambda pattern: sorted(
            str(p) for p in (Path.home() if home is None else home).glob(pattern)
        )),
    )
    return Path(found) if found else None
