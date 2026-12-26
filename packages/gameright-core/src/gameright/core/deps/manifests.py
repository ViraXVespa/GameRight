"""Piece of the split module."""
from __future__ import annotations
import re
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

    from ..registry import ENTRY_POINT_GROUP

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
    # manifest_path lives on the facade (it reads the facade's __file__,
    # which tests point at a fake installed layout).
    from gameright.core import deps

    return [(CORE_OWNER, deps.manifest_path()), *_provider_manifest_sources()]
