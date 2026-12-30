"""Path-form discovery: the coupled tree's own declarations.

The registry's standing discovery is importlib.metadata over
the *installed* distributions (model._provider_registrars) —
whatever toolsets are installed are the surface. The coupled
consumption (GR #2924, the no-install settlement on
design/coupling.md) stands a second form beside it: a consumer
coupled to a live GameRight tree reads the tree's providers
from the tree's own declarations — the ``[project.entry-points]``
tables of the root and ``packages/*/`` pyprojects — and loads
them by path, with no install standing between the tree and
its consumer. This module is that form's machinery:

- :func:`coupled_tree` locates the source tree the running
  core stands in, derived from core's own file location and
  verified against the tree's declarations (the root pyproject
  names the ``gameright`` metapackage; ``packages/gameright-core``
  names ``gameright-core``). An installed layout — core standing
  in a site-packages — verifies as no tree, and the installed
  form stands alone, exactly as before.
- :func:`tree_entry_points` reads a tree's declared providers
  in entry-point name order.
- :func:`load_tree_registrar` loads one by path: the package's
  declared src directory joins ``sys.path`` if it does not
  stand there, and the registrar's module is imported under
  its dotted name (a module already standing in ``sys.modules``
  is the same file's standing copy and is reused, never
  re-executed).

The merge rule stands in model._provider_registrars: installed
providers first, in name order, then the tree's providers whose
entry-point name no installed entry point carries — a
distribution standing in both forms registers once, from its
install, and duplicates still hard-error at register.
"""
from __future__ import annotations

import re
import sys
import tomllib
from dataclasses import dataclass
from pathlib import Path

ENTRY_POINT_GROUP = "gameright.commands"


def _req_name(spec: object) -> str:
    """The distribution name a declaration names, in the
    comparison's spelling (PEP 503 folding)."""
    match = re.match(r"[A-Za-z0-9._-]+", str(spec).strip())
    if not match:
        return ""
    return re.sub(r"[-_.]+", "-", match.group(0)).lower()


def _project_table(path: Path) -> dict | None:
    """A pyproject's [project] table, read as data — a tree's
    declaration is read, never executed; an absent or
    unreadable file names no project."""
    if not path.is_file():
        return None
    try:
        with path.open("rb") as fh:
            data = tomllib.load(fh)
    except (OSError, tomllib.TOMLDecodeError):
        return None
    project = data.get("project")
    return project if isinstance(project, dict) else None


def _src_dirs(package_dir: Path) -> list[Path]:
    """The source directories a package directory's own
    declaration names: its setuptools find ``where`` set,
    or the package directory itself where no find stands.
    An explicit empty package list ships no code and names
    no directory."""
    path = package_dir / "pyproject.toml"
    if not path.is_file():
        return [package_dir]
    try:
        with path.open("rb") as fh:
            data = tomllib.load(fh)
    except (OSError, tomllib.TOMLDecodeError):
        return [package_dir]
    setuptools_table = data.get("tool", {}).get("setuptools", {})
    packages = setuptools_table.get("packages")
    if isinstance(packages, list):
        # An explicit package list: empty ships no code; a
        # named list stands in the package directory itself.
        return [package_dir] if packages else []
    where = None
    if isinstance(packages, dict):
        where = packages.get("find", {}).get("where")
    if isinstance(where, list) and where:
        return [package_dir / str(entry) for entry in where]
    return [package_dir]


def _is_tree(root: Path) -> bool:
    """Whether ``root`` stands verified as this suite's source
    tree, by its own declarations: the root pyproject names the
    ``gameright`` metapackage and ``packages/gameright-core``
    names ``gameright-core``."""
    root_project = _project_table(root / "pyproject.toml")
    if root_project is None or _req_name(root_project.get("name", "")) != "gameright":
        return False
    core_project = _project_table(
        root / "packages" / "gameright-core" / "pyproject.toml"
    )
    return (
        core_project is not None
        and _req_name(core_project.get("name", "")) == "gameright-core"
    )


def coupled_tree(anchor: Path | None = None) -> Path | None:
    """The coupled source tree the running core stands in, or
    None where no tree stands (the installed form's ordinary
    case). Derived from core's own file location — ``anchor``
    is that derivation's seam, planted by the tests with a
    fake tree's core file."""
    here = (anchor if anchor is not None else Path(__file__)).resolve()
    for candidate in (here, *here.parents):
        if _is_tree(candidate):
            return candidate
    return None


@dataclass(frozen=True)
class TreeEntryPoint:
    """One provider a tree declares: its entry-point name, the
    ``module:attr`` it names, the distribution name its own
    pyproject declares, and the package directory it stands in."""

    name: str
    value: str
    dist: str
    package_dir: Path

    @property
    def module(self) -> str:
        return self.value.partition(":")[0]

    @property
    def attr(self) -> str:
        return self.value.partition(":")[2] or "register"


def tree_entry_points(root: Path) -> list[TreeEntryPoint]:
    """Every provider the tree at ``root`` declares, in
    entry-point name order: the root pyproject's table first
    read, then each ``packages/*/`` pyproject's, the set
    sorted by name as the installed discovery sorts."""
    found: dict[str, TreeEntryPoint] = {}
    package_dirs = [root]
    packages_dir = root / "packages"
    if packages_dir.is_dir():
        package_dirs += sorted(
            child for child in packages_dir.iterdir() if child.is_dir()
        )
    for package_dir in package_dirs:
        path = package_dir / "pyproject.toml"
        if not path.is_file():
            continue
        try:
            with path.open("rb") as fh:
                data = tomllib.load(fh)
        except (OSError, tomllib.TOMLDecodeError):
            continue
        project = data.get("project")
        if not isinstance(project, dict):
            continue
        dist = str(project.get("name", ""))
        table = (
            project.get("entry-points", {}).get(ENTRY_POINT_GROUP, {})
        )
        if not isinstance(table, dict):
            continue
        for name, value in table.items():
            if isinstance(value, str) and name not in found:
                found[name] = TreeEntryPoint(
                    name=name,
                    value=value,
                    dist=dist,
                    package_dir=package_dir,
                )
    return [found[name] for name in sorted(found)]


def load_tree_registrar(entry: TreeEntryPoint):
    """Load one tree provider's registrar by path: the
    package's declared src directories join ``sys.path`` where
    they do not stand, and the registrar's module is imported
    under its dotted name — a module already standing is
    reused, so the same file never executes twice.

    A module this interpreter cannot import refuses the load
    in plain words, naming what is missing and whose import
    needed it: an interpreter consuming a tree by path carries
    the registry's load-time dependencies itself (nothing is
    installed for it — that is the form), and a bare
    interpreter missing one meets this sentence instead of a
    traceback. The refusal propagates — the surface never
    silently shrinks (GR #2924's tag-job specimen: the
    release-tag job's bare interpreter met gameright-doc's
    yaml import as a raw ModuleNotFoundError).
    """
    import importlib

    for src_dir in _src_dirs(entry.package_dir):
        if str(src_dir) not in sys.path:
            sys.path.insert(0, str(src_dir))
    try:
        module = importlib.import_module(entry.module)
    except ModuleNotFoundError as exc:
        raise ModuleNotFoundError(
            f"the coupled tree's provider {entry.name} "
            f"({entry.module}, declared by {entry.dist}) cannot "
            f"load in this interpreter: no module named "
            f"{exc.name!r}. An interpreter consuming a tree by "
            "path carries the registry's load-time dependencies "
            "itself — install the missing module, or the "
            "tree's declared dependencies (gameright prove "
            "deps judges them), and the load stands whole."
        ) from exc
    return getattr(module, entry.attr)


def package_data_dirs(entry: TreeEntryPoint) -> list[Path]:
    """Every ``data`` directory a tree provider's toolset could
    bundle under, anchored by the module's own place in the
    tree: the module's dotted prefixes from longest to
    shortest, across the package's declared src directories."""
    parts = entry.module.split(".")
    dirs: list[Path] = []
    for src_dir in _src_dirs(entry.package_dir):
        for cut in range(len(parts), 0, -1):
            dirs.append(src_dir.joinpath(*parts[:cut]) / "data")
    return dirs


def declaration_for(entry: TreeEntryPoint, filename: str) -> Path | None:
    """The bundled file a tree provider's toolset carries under
    its package's ``data`` directory: the first anchored data
    directory carrying ``data/<filename>``. None where the
    toolset bundles none."""
    for data_dir in package_data_dirs(entry):
        candidate = data_dir / filename
        if candidate.is_file():
            return candidate
    return None
