"""External dependencies: the manifest, and the ``gameright prove deps`` check.

The gameright tools shell out to external programs (git, ffmpeg, Godot, ...)
and lean on a few Python modules. Those are requirements of this repo,
not optional extras — a machine without them gets silent test skips and
confusing failures. They are declared once, in ``deps.toml`` at the
repo root, and this module is the reader:

- ``load_manifest`` parses and validates the declaration.
- ``check_all`` resolves every entry against a host (PATH, env vars, a
  pinned home install, the running interpreter) and reports found /
  missing, with a version where one is cheap to probe.
- The ``deps`` handler is the ``gameright prove deps`` command: plain-words
  lines per dep, FAIL while any *required* dep is missing.

The resolution functions take their host seams (``which``, ``exists``,
``probe``, ...) as parameters so the tests can fixture a host instead
of depending on the real machine's tools.
"""
from __future__ import annotations

import importlib
import os
import re
import shutil
import subprocess
import sys
import tomllib
from dataclasses import dataclass
from pathlib import Path

MANIFEST_NAME = "deps.toml"
KINDS = ("program", "python", "python-module")

_VERSION_TOKEN = re.compile(r"\d+(?:\.\d+)*")


@dataclass(frozen=True)
class Dep:
    """One declared external dependency (one deps.toml table)."""

    name: str
    kind: str
    required: bool
    find: tuple[str, ...] = ()
    env: str = ""
    home_glob: str = ""
    version_args: tuple[str, ...] = ()
    module: str = ""
    min_version: str = ""
    needed_by: str = ""
    get: str = ""


@dataclass(frozen=True)
class DepStatus:
    """The outcome of checking one dep against one host."""

    dep: Dep
    found: bool
    where: str = ""  # how it was found: a path, "$ENV", "PATH", "this interpreter"
    version: str = ""
    problem: str = ""  # found, but below its floor — counts as missing


def manifest_path() -> Path:
    """deps.toml at the root of this package's checkout.

    Found by walking up from this file: core lives at
    ``packages/gameright-core`` in the checkout, and the manifest
    stays at the checkout root.
    """
    here = Path(__file__).resolve()
    for parent in here.parents:
        if (parent / MANIFEST_NAME).is_file():
            return parent / MANIFEST_NAME
    return here.parents[2] / MANIFEST_NAME


def parse_manifest(text: str) -> list[Dep]:
    """Parse deps.toml text into validated Dep entries (name order)."""
    try:
        raw = tomllib.loads(text)
    except tomllib.TOMLDecodeError as exc:
        raise ValueError(f"{MANIFEST_NAME} does not parse: {exc}") from exc
    deps: list[Dep] = []
    for name, table in raw.items():
        if not isinstance(table, dict):
            raise ValueError(f"dep {name!r}: expected a table of fields")
        kind = str(table.get("kind", ""))
        if kind not in KINDS:
            raise ValueError(
                f"dep {name!r}: kind must be one of {', '.join(KINDS)}"
            )
        required = table.get("required")
        if not isinstance(required, bool):
            raise ValueError(f"dep {name!r}: 'required' must be true or false")
        dep = Dep(
            name=name,
            kind=kind,
            required=required,
            find=tuple(str(v) for v in table.get("find", ())),
            env=str(table.get("env", "")),
            home_glob=str(table.get("home_glob", "")),
            version_args=tuple(str(v) for v in table.get("version_args", ())),
            module=str(table.get("module", "")),
            min_version=str(table.get("min_version", "")),
            needed_by=str(table.get("needed_by", "")),
            get=str(table.get("get", "")),
        )
        if kind == "program" and not dep.find and not dep.env:
            raise ValueError(
                f"dep {name!r}: a program needs 'find' (PATH names) or 'env'"
            )
        if kind == "python-module" and not dep.module:
            raise ValueError(f"dep {name!r}: a python-module needs 'module'")
        if not dep.needed_by or not dep.get:
            raise ValueError(
                f"dep {name!r}: 'needed_by' and 'get' must both be filled in"
            )
        deps.append(dep)
    return sorted(deps, key=lambda d: d.name)


def load_manifest(path: Path | None = None) -> list[Dep]:
    path = path if path is not None else manifest_path()
    return parse_manifest(path.read_text(encoding="utf-8"))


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


def _resolve_program(dep: Dep, environ, which, exists, glob_home) -> tuple[str, str]:
    """Resolve a program dep to (path, how). ('', '') when not found.

    Order mirrors the tools' own discovery: the env var first, then
    PATH, then a pinned install under the home directory.
    """
    if dep.env:
        candidate = str(environ.get(dep.env, "") or "").strip()
        if candidate and exists(candidate):
            return candidate, f"${dep.env}"
    for name in dep.find:
        found = which(name)
        if found:
            return str(found), "PATH"
    if dep.home_glob:
        for match in glob_home(dep.home_glob):
            if exists(match):
                return match, "pinned install"
    return "", ""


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
) -> DepStatus:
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
    path, how = _resolve_program(dep, environ, which, exists, glob_home)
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
    """Check every dep; seams default to the real host."""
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
        )
        for dep in deps
    ]


def deps(ctx) -> tuple[str, dict]:
    """``gameright prove deps``: report the declared deps against this machine."""
    try:
        manifest = load_manifest()
    except (OSError, ValueError) as exc:
        ctx.out.line(f"Cannot read the dependency manifest: {exc}")
        return "FAIL", {"manifest": "unreadable"}
    statuses = check_all(manifest)
    missing_required: list[str] = []
    missing_optional: list[str] = []
    for status in statuses:
        dep = status.dep
        label = dep.name + (f" ({dep.module})" if dep.kind == "python-module" else "")
        if status.found:
            version = f" {status.version}" if status.version else ""
            ctx.out.line(f"ok       {label}{version} — {status.where}")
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
    return status, {
        "checked": len(statuses),
        "missing_required": len(missing_required),
        "missing_optional": len(missing_optional),
    }
