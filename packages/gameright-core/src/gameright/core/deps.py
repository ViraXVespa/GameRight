"""External dependencies: the manifests, and the ``gameright prove deps`` check.

The gameright tools shell out to external programs (git, ffmpeg, Godot, ...)
and lean on a few Python modules. Those are requirements, not optional
extras — a machine without them gets silent test skips and confusing
failures. They are declared **per toolset** (issue #96): every
distribution that invokes an external program or a non-stdlib module
bundles its own ``deps.toml`` as package data (``data/deps.toml``
inside its package), declaring only the deps its own commands need.
Core's manifest is the repo-root ``deps.toml``, with a byte-identical
copy bundled inside this package (``gameright/core/data/deps.toml``)
so the declaration travels with an installed distribution too. This
module is the reader:

- ``parse_manifest`` parses and validates one manifest's text
  (``manifest_path`` resolves the manifest this install reads as
  its own).
- ``load_manifests`` aggregates the manifests of the toolsets actually
  installed — core's, plus one per ``gameright.commands`` entry-point
  provider that bundles one, discovered the way the registry discovers
  its providers — and merges them: a dep several toolsets declare must
  agree on how it is found, is required when any declaring toolset
  requires it, and is in the check's universe only while a declaring
  toolset is installed. A generic-only install never hears about
  Godot; a full install is checked against everything, as before.
- ``deps_sources`` is the source set the ``prove deps`` command
  judges: that aggregate, plus the **carried manifest** — the
  ``deps.toml`` at the root of the tree the command is run in, a
  consumer tree's own declaration (the surface ``setup ci``
  detects), merged under the same agreement rules. A tree may
  declare deps no toolset knows (its own machine facts: a program
  its workflow shells out to, a stricter floor on a shared dep);
  run in that tree, the command judges them too. A carried
  manifest that resolves to a manifest already in the aggregate
  (core's own, when the command runs inside a gameright checkout)
  is not a second source — it is already judged, under its own
  owner.
- ``check_all`` resolves every entry against a host (PATH, env vars, a
  pinned home install, the running interpreter) and reports found /
  missing, with a version where one is cheap to probe.
- ``find_program`` is the one resolver the tools call at run time:
  given a dep's name (and an optional caller-named explicit path), it
  returns the binary to run, driven by the same aggregated manifest
  entry ``check_all`` reports on — so what `prove deps` finds is what
  the gates actually run. It replaces the per-toolset Godot discovery
  copies that had diverged by step 5 (see the function).
- The ``deps`` handler is the ``gameright prove deps`` command: plain-words
  lines per dep, FAIL while any *required* dep is missing. The tree
  whose carried manifest it judges is the one ``--root`` names, or
  the one found by walking up from the working directory for the
  nearest ``deps.toml`` — the walk ``manifest_path`` makes for
  core's own manifest.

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
from dataclasses import dataclass, replace
from pathlib import Path

MANIFEST_NAME = "deps.toml"
KINDS = ("program", "python", "python-module")

#: The owner name core's own manifest aggregates under. Every other
#: owner is the name of the distribution whose bundled manifest
#: declared the dep.
CORE_OWNER = "gameright-core"

#: The owner name a tree's carried manifest aggregates under (issue
#: #856): the declarations the tree the command runs in makes for
#: itself, in the deps.toml at its root.
CARRIED_OWNER = "this tree"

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
    # The distributions whose manifests declare this dep, filled in by
    # the aggregation (``load_manifests``); empty for a dep parsed from
    # a single manifest on its own.
    owners: tuple[str, ...] = ()


@dataclass(frozen=True)
class DepStatus:
    """The outcome of checking one dep against one host."""

    dep: Dep
    found: bool
    where: str = ""  # how it was found: a path, "$ENV", "PATH", "this interpreter"
    version: str = ""
    problem: str = ""  # found, but below its floor — counts as missing


def manifest_path() -> Path:
    """The deps.toml to read.

    A checkout's own manifest wins: walking up from this file, the
    first ``deps.toml`` found is the checkout root's (core lives at
    ``packages/gameright-core`` in the checkout, the manifest at its
    root), so a checkout always reports on its own declaration.

    A bare installed distribution has no checkout around it — no
    ancestor of the installed file holds a manifest — so the fallback
    is the copy bundled inside the package as data
    (``gameright/core/data/deps.toml``, shipped via package-data and
    kept byte-identical to the checkout manifest by a test). That is
    what makes ``prove deps`` work for installed users at all.

    If even the bundle is missing (a broken install), the historical
    walk-up result is returned, so the failure names the path that
    was expected instead of a misleading one.
    """
    here = Path(__file__).resolve()
    for parent in here.parents:
        if (parent / MANIFEST_NAME).is_file():
            return parent / MANIFEST_NAME
    bundled = here.parent / "data" / MANIFEST_NAME
    if bundled.is_file():
        return bundled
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


def _anchor_manifest(module: str) -> Path | None:
    """The bundled deps.toml of the toolset a provider module belongs to.

    A toolset bundles its manifest as ``data/deps.toml`` inside its
    package (core's layout, generalized by issue #96). The provider's
    entry-point module sits somewhere under that package
    (``gameright.godot.definitions.look``, ``gameright.godot.definitions.ship``),
    so walk the module's dotted prefixes from longest to shortest and
    take the first package that actually carries the file. None when
    the toolset bundles no manifest — it declares no external deps.
    """
    from importlib.resources import files

    parts = module.split(".")
    for cut in range(len(parts), 0, -1):
        package = ".".join(parts[:cut])
        try:
            candidate = files(package) / "data" / MANIFEST_NAME
            if candidate.is_file():
                return Path(str(candidate))
        except (ImportError, TypeError, ValueError):
            continue
    return None


def _provider_manifest_sources() -> list[tuple[str, Path]]:
    """(owner, manifest path) for every installed toolset bundling one.

    Discovery is the registry's: importlib.metadata over the
    ``gameright.commands`` entry-point group — whatever toolsets are
    installed are the universe, exactly as they are for the command
    surface. Several entry points from one distribution (the Godot
    toolset registers three) resolve to the same manifest and are
    read once.
    """
    from importlib.metadata import entry_points

    from .registry import ENTRY_POINT_GROUP

    found: dict[str, tuple[str, Path]] = {}
    for ep in entry_points(group=ENTRY_POINT_GROUP):
        path = _anchor_manifest(ep.module)
        if path is None:
            continue
        owner = ep.dist.name if ep.dist is not None else ep.name
        found.setdefault(str(path), (owner, path))
    return [found[key] for key in sorted(found, key=lambda k: found[k][0])]


def manifest_sources() -> list[tuple[str, Path]]:
    """Every manifest the aggregation reads, core's first.

    Core's own manifest always participates — `prove deps` is core's
    command and every toolset stands on core — resolved by
    ``manifest_path`` (a checkout's own deps.toml, else the bundle).
    The providers follow, in owner order.
    """
    return [(CORE_OWNER, manifest_path()), *_provider_manifest_sources()]


def _carried_source(
    ctx, sources: list[tuple[str, Path]]
) -> tuple[str, Path] | None:
    """The (owner, path) of the carried manifest of the tree the
    command runs in, or None when that tree declares none the
    aggregate does not already carry.

    The tree is the one ``--root`` names when it is given — the
    neighbouring prove commands' convention, resolved the way
    ``found._root`` resolves it — and otherwise the tree found by
    walking up from the working directory for the nearest
    ``deps.toml``: the walk ``manifest_path`` makes for core's own
    manifest, so the directory the command is run in (or the
    nearest ancestor carrying a declaration) is the tree whose
    declaration is judged. A ``--root`` that names no directory
    refuses in plain words — a named tree that is not there is a
    mistake to surface, not a declaration to skip silently.

    A candidate that resolves to a manifest already among
    ``sources`` — core's own manifest, when the command runs
    inside a gameright checkout, is the standing case — is not a
    second source: it is already judged, under its own owner.
    """
    arg = getattr(getattr(ctx, "args", None), "root", None)
    candidate: Path | None = None
    if arg:
        root = Path(str(arg)).expanduser().resolve()
        if not root.is_dir():
            raise ValueError(
                f"--root names {root}, which is not a directory — "
                "name the tree whose carried deps.toml is to be judged"
            )
        if (root / MANIFEST_NAME).is_file():
            candidate = root / MANIFEST_NAME
    else:
        here = Path.cwd().resolve()
        for parent in (here, *here.parents):
            if (parent / MANIFEST_NAME).is_file():
                candidate = parent / MANIFEST_NAME
                break
    if candidate is None:
        return None
    resolved = candidate.resolve()
    for _owner, path in sources:
        if path.resolve() == resolved:
            return None
    return CARRIED_OWNER, candidate


def deps_sources(ctx) -> list[tuple[str, Path]]:
    """Every manifest source the ``prove deps`` command judges.

    The installed toolsets' aggregate (``manifest_sources``), plus
    the carried manifest of the tree the command runs in when it
    declares one the aggregate does not already carry
    (``_carried_source``). The carried manifest merges under the
    standing agreement rules, so a tree's stricter declaration of
    a shared dep (required where the toolsets call it optional)
    holds, and a structural disagreement refuses by name.
    """
    sources = manifest_sources()
    carried = _carried_source(ctx, sources)
    if carried is not None:
        sources = [*sources, carried]
    return sources


#: The fields two declarations of one dep must agree on. They say how
#: the dep is found and judged, so a disagreement is two toolsets
#: meaning different things by one name — refused, never averaged.
_STRUCTURAL_FIELDS = (
    "kind", "find", "env", "home_glob", "version_args", "module",
    "min_version",
)


def _join_prose(texts) -> str:
    """Distinct prose texts, in declaration order, as one string."""
    seen: list[str] = []
    for text in texts:
        if text and text not in seen:
            seen.append(text)
    return " ".join(seen)


def merge_manifests(named: list[tuple[str, list[Dep]]]) -> list[Dep]:
    """Merge (owner, deps) manifests into the aggregate check universe.

    A dep declared by several toolsets (git, Godot) merges into one
    entry: the structural fields must agree across the declarations
    or the merge refuses in plain words; the merged dep is required
    when *any* declaring toolset requires it — scoping by install is
    not softening — and the prose fields join the distinct texts, so
    the report names every installed command that needs the dep.
    """
    by_name: dict[str, list[tuple[str, Dep]]] = {}
    for owner, deps in named:
        for dep in deps:
            by_name.setdefault(dep.name, []).append((owner, dep))
    merged: list[Dep] = []
    for name in sorted(by_name):
        declarations = by_name[name]
        first_owner, first = declarations[0]
        for owner, dep in declarations[1:]:
            for field_name in _STRUCTURAL_FIELDS:
                if getattr(dep, field_name) != getattr(first, field_name):
                    raise ValueError(
                        f"dep {name!r}: {owner} declares {field_name} as "
                        f"{getattr(dep, field_name)!r} but {first_owner} "
                        f"declares {getattr(first, field_name)!r} — the "
                        "toolsets' manifests disagree on how the dep is "
                        "found; align the declarations"
                    )
        merged.append(
            replace(
                first,
                required=any(dep.required for _, dep in declarations),
                needed_by=_join_prose(dep.needed_by for _, dep in declarations),
                get=_join_prose(dep.get for _, dep in declarations),
                owners=tuple(owner for owner, _ in declarations),
            )
        )
    return merged


def load_manifests(
    sources: list[tuple[str, Path]] | None = None,
) -> list[Dep]:
    """The aggregated manifest: every installed toolset's declarations.

    ``sources`` is the discovery seam (tests fixture it); by default
    the real discovery runs (``manifest_sources``). A manifest that
    cannot be read or does not parse fails the whole aggregate with
    the owning toolset and the path named — a broken declaration is
    reported, never silently dropped from the universe.
    """
    if sources is None:
        sources = manifest_sources()
    named: list[tuple[str, list[Dep]]] = []
    for owner, path in sources:
        try:
            deps = parse_manifest(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise ValueError(
                f"{owner}'s deps manifest ({path}): {exc}"
            ) from exc
        named.append((owner, deps))
    return merge_manifests(named)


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
    by the dep's deps.toml entry — its env var, its PATH names, its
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
    if explicit:
        path = Path(str(explicit)).expanduser()
        return path if path.is_file() else None
    dep: Dep | None = None
    if manifest is None:
        try:
            manifest = load_manifests()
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
    """``gameright prove deps``: report the declared deps against this machine.

    The universe is the aggregated manifest of the toolsets actually
    installed (``load_manifests``), plus the carried manifest of the
    tree the command runs in (``deps_sources``, issue #856): a dep
    is judged while a toolset that declares it is installed, or
    while the tree it is run in declares it. An empty universe — no
    installed toolset declaring anything, and no carried manifest —
    is an INFO in plain words, never a vacuous PASS (issue #64's
    rule).
    """
    try:
        sources = deps_sources(ctx)
        manifest = load_manifests(sources)
    except (OSError, ValueError) as exc:
        ctx.out.line(f"Cannot read the dependency manifest: {exc}")
        return "FAIL", {"manifest": "unreadable"}
    carried = next(
        (path for owner, path in sources if owner == CARRIED_OWNER), None
    )
    if carried is not None:
        ctx.out.line(
            f"Also judging this tree's own deps.toml ({carried}) — "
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
    fields = {
        "checked": len(statuses),
        "missing_required": len(missing_required),
        "missing_optional": len(missing_optional),
    }
    if carried is not None:
        fields["carried_manifest"] = str(carried)
    return status, fields
