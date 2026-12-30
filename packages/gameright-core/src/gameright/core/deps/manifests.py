"""Piece of the split module."""
from __future__ import annotations
import re
import tomllib
from collections.abc import Iterable
from dataclasses import dataclass, replace
from pathlib import Path
from ..platformfact import NAMED_PLATFORMS


MANIFEST_NAME = "deps.toml"


#: The fragment folder's name (issue #2388): a package's manifest
#: stands as per-dependency fragments — one file per dep, carrying
#: that dep's table alone — in a folder of this name:
#: ``deps/<name>.toml`` at a tree's root, ``data/deps/<name>.toml``
#: inside a package. A new dep lands as one new fragment file,
#: touching no other dep's file.
FRAGMENT_DIR = "deps"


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
    # The per-platform form of the pinned-install glob (issue
    # #2296): (platform, glob) pairs, sorted by platform, from a
    # manifest's ``home_glob`` table. A platform the table does not
    # name has no pinned install. Empty when the dep declares the
    # single ``home_glob`` string, which applies on every platform.
    platform_globs: tuple[tuple[str, str], ...] = ()
    # The platforms this dep applies on at all (issue #2296), as
    # stated platform names (``platformfact``'s vocabulary). Empty
    # applies everywhere; a dep that does not apply on the host
    # platform is reported as not applicable — never missing.
    platforms: tuple[str, ...] = ()
    version_args: tuple[str, ...] = ()
    module: str = ""
    min_version: str = ""
    needed_by: str = ""
    get: str = ""
    # The distributions whose manifests declare this dep, filled in by
    # the aggregation (``load_manifests``); empty for a dep parsed from
    # a single manifest on its own.
    owners: tuple[str, ...] = ()

    def glob_for(self, platform: str) -> str:
        """The pinned-install glob that applies on ``platform``:
        the per-platform table's entry when the dep declares one,
        else the standing single glob, which applies everywhere."""
        if self.platform_globs:
            return dict(self.platform_globs).get(platform, "")
        return self.home_glob

    def applies_to(self, platform: str) -> bool:
        """Whether the dep applies on ``platform`` at all: a dep
        declaring no platforms applies on every platform."""
        return not self.platforms or platform in self.platforms


@dataclass(frozen=True)
class DepStatus:
    """The outcome of checking one dep against one host."""

    dep: Dep
    found: bool
    where: str = ""  # how it was found: a path, "$ENV", "PATH", "this interpreter"
    version: str = ""
    problem: str = ""  # found, but below its floor — counts as missing
    # False when the dep does not apply on the host platform at all
    # (issue #2296): reported as not applicable, never as missing.
    applicable: bool = True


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
        raw_platforms = table.get("platforms", ())
        if not isinstance(raw_platforms, (list, tuple)):
            raise ValueError(
                f"dep {name!r}: 'platforms' must be a list of platform names"
            )
        platforms = tuple(str(v) for v in raw_platforms)
        for platform_name in platforms:
            if platform_name not in NAMED_PLATFORMS:
                raise ValueError(
                    f"dep {name!r}: platform {platform_name!r} is not one "
                    f"of the stated platforms "
                    f"({', '.join(NAMED_PLATFORMS)}) — name a stated platform"
                )
        raw_glob = table.get("home_glob", "")
        home_glob = ""
        platform_globs: tuple[tuple[str, str], ...] = ()
        if isinstance(raw_glob, dict):
            pairs = []
            for platform_name, glob in raw_glob.items():
                if platform_name not in NAMED_PLATFORMS:
                    raise ValueError(
                        f"dep {name!r}: 'home_glob' names platform "
                        f"{platform_name!r}, which is not one of the "
                        f"stated platforms ({', '.join(NAMED_PLATFORMS)}) "
                        "— name a stated platform"
                    )
                pairs.append((str(platform_name), str(glob)))
            platform_globs = tuple(sorted(pairs))
        elif isinstance(raw_glob, str):
            home_glob = raw_glob
        else:
            raise ValueError(
                f"dep {name!r}: 'home_glob' must be a glob string or a "
                "per-platform table"
            )
        dep = Dep(
            name=name,
            kind=kind,
            required=required,
            find=tuple(str(v) for v in table.get("find", ())),
            env=str(table.get("env", "")),
            home_glob=home_glob,
            platform_globs=platform_globs,
            platforms=platforms,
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


def fragment_paths(folder: Path) -> tuple[Path, ...]:
    """The fragment files of the manifest set standing in
    ``folder``: its ``deps`` subfolder's .toml files, in name
    order — empty when no fragment folder stands there."""
    frag = folder / FRAGMENT_DIR
    if not frag.is_dir():
        return ()
    return tuple(sorted(p for p in frag.glob("*.toml") if p.is_file()))


def manifest_set_at(directory: Path) -> tuple[Path, ...]:
    """The manifest set standing at ``directory`` (a tree root, or
    a package's data folder): its fragment folder's files when the
    folder stands, else its deps.toml as a one-file set, else
    nothing. The monolith form stands for a tree's own declaration
    — a consumer tree's carried manifest is that tree's surface,
    not a package manifest, and is read as it stands."""
    fragments = fragment_paths(directory)
    if fragments:
        return fragments
    monolith = directory / MANIFEST_NAME
    return (monolith,) if monolith.is_file() else ()


def read_manifest_set(
    owner: str, paths: Iterable[Path]
) -> list[Dep]:
    """Read and compose one owner's manifest set: every file
    parsed by ``parse_manifest``; a dep declared twice inside the
    set refuses by name — TOML's one-table-per-name rule, carried
    into the fragment form. A file that cannot be read or does
    not parse fails the set with the owner and the file named —
    a broken declaration is reported, never silently dropped."""
    by_name: dict[str, Path] = {}
    deps: list[Dep] = []
    for path in paths:
        try:
            parsed = parse_manifest(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise ValueError(
                f"{owner}'s deps manifest ({path}): {exc}"
            ) from exc
        for dep in parsed:
            if dep.name in by_name:
                raise ValueError(
                    f"dep {dep.name!r}: declared twice in {owner}'s "
                    f"manifest set ({by_name[dep.name]} and {path}) "
                    "— a dep stands once in a set; remove the "
                    "duplicate declaration"
                )
            by_name[dep.name] = path
            deps.append(dep)
    return sorted(deps, key=lambda d: d.name)


def _anchor_manifests(module: str) -> tuple[Path, ...]:
    """The bundled manifest set of the toolset a provider module
    belongs to.

    A toolset bundles its manifest as package data inside its
    package (core's layout, generalized by issue #96): the
    fragment set under ``data/deps/`` (issue #2388), a bundled
    ``data/deps.toml`` standing as a one-file set. The provider's
    entry-point module sits somewhere under that package
    (``gameright.godot.definitions.look``, ``gameright.godot.definitions.ship``),
    so walk the module's dotted prefixes from longest to shortest
    and take the first package that actually carries a set. Empty
    when the toolset bundles no manifest — it declares no
    external deps.
    """
    from importlib.resources import files

    parts = module.split(".")
    for cut in range(len(parts), 0, -1):
        package = ".".join(parts[:cut])
        try:
            data_dir = Path(str(files(package) / "data"))
        except (ImportError, TypeError, ValueError):
            continue
        found = manifest_set_at(data_dir)
        if found:
            return found
    return ()


def _provider_manifest_sources() -> list[tuple[str, tuple[Path, ...]]]:
    """(owner, manifest set) for every installed toolset bundling one.

    Discovery is the registry's: importlib.metadata over the
    ``gameright.commands`` entry-point group — whatever toolsets are
    installed are the universe, exactly as they are for the command
    surface. Several entry points from one distribution (the Godot
    toolset registers three) resolve to the same set and are
    read once.

    The coupled tree's providers stand behind the installed
    ones (GR #2924): where the running core stands in a coupled
    source tree, a provider no installed entry point carries
    anchors its manifest set by its module's place in the
    tree, owned by the distribution name its own pyproject
    declares.
    """
    from importlib.metadata import entry_points

    from ..registry import ENTRY_POINT_GROUP, pathfind

    found: dict[str, tuple[str, tuple[Path, ...]]] = {}
    installed = list(entry_points(group=ENTRY_POINT_GROUP))
    for ep in installed:
        paths = _anchor_manifests(ep.module)
        if not paths:
            continue
        owner = ep.dist.name if ep.dist is not None else ep.name
        key = "\n".join(str(p) for p in paths)
        found.setdefault(key, (owner, paths))
    tree = pathfind.coupled_tree()
    if tree is not None:
        carried = {ep.name for ep in installed}
        for entry in pathfind.tree_entry_points(tree):
            if entry.name in carried:
                continue
            paths = _anchor_manifests_in_tree(entry)
            if not paths:
                continue
            key = "\n".join(str(p) for p in paths)
            found.setdefault(key, (entry.dist, paths))
    return [found[key] for key in sorted(found, key=lambda k: found[k][0])]


def _anchor_manifests_in_tree(entry) -> tuple[Path, ...]:
    """The bundled manifest set of a tree provider's toolset,
    anchored by the module's place in the tree: its anchored
    data directories in longest-prefix order, the first
    carrying a set. Empty when the toolset bundles no
    manifest."""
    from ..registry import pathfind

    for data_dir in pathfind.package_data_dirs(entry):
        found = manifest_set_at(data_dir)
        if found:
            return found
    return ()


def manifest_sources() -> list[tuple[str, tuple[Path, ...]]]:
    """Every manifest set the aggregation reads, core's first.

    Core's own manifest always participates — `prove deps` is core's
    command and every toolset stands on core — resolved by
    ``manifest_paths`` (a checkout's own fragment set, else the
    bundle). The providers follow, in owner order.
    """
    # manifest_paths lives on the facade (it reads the facade's
    # __file__, which tests point at a fake installed layout).
    from gameright.core import deps

    return [(CORE_OWNER, deps.manifest_paths()), *_provider_manifest_sources()]
