"""The declaration read: what the tree's distributions declare.

Issue #2121's shared ground. A conditional dependency set is a
distribution's ``[project.optional-dependencies]`` entry — an
extra — read from the declarations themselves (the root
metapackage's and every ``packages/*/pyproject.toml``), never
from a hand-kept list beside them. This module reads those
declarations, and answers the attribution question both halves
of the check stand on: which distribution provides a given
importable module. The attribution is itself derived, from
four sources, in this order of authority:

  * the tree's own src layouts, for the repo's distributions
    (every dotted prefix a distribution ships, mapped to it);
  * the tree's deps manifests (issue #96): their
    python-module entries declare a dep's import name outright
    (``module = "PIL"`` for Pillow, ``module = "playwright"``);
  * the installed distributions' metadata, in the judging
    environment (importlib.metadata's module map);
  * the distribution's normalized name (lower-cased, runs of
    ``-_.`` folded, ``-`` read as ``_`` in module space).

A module no source attributes is unattributed — the check's
finding shape, never a guess.
"""
from __future__ import annotations

import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

if sys.version_info >= (3, 11):
    import tomllib
else:  # pragma: no cover - the floor is 3.11, this is belt-and-braces
    tomllib = None


_DEP_NAME_RE = re.compile(r"^[A-Za-z0-9._-]+")


def dep_key(spec: str) -> str:
    """A requirement spec's distribution key: the name PEP 503
    normalizes to (lower-case, ``-_.`` runs folded to ``-``),
    read off the spec's head — extras brackets, version
    clauses and markers are not part of the name."""
    match = _DEP_NAME_RE.match(spec.strip())
    name = match.group(0).rstrip("._-") if match else spec.strip()
    return re.sub(r"[-_.]+", "-", name).lower()


def _module_name(key: str) -> str:
    return key.replace("-", "_")


@dataclass
class Distribution:
    """One distribution the tree declares, with its sets."""

    name: str  # as declared in its pyproject
    key: str  # dep_key(name)
    home: Path  # the folder carrying the pyproject
    base: list[str] = field(default_factory=list)  # requirement specs
    extras: dict[str, list[str]] = field(default_factory=dict)
    src: Path | None = None

    def base_keys(self) -> set[str]:
        return {dep_key(spec) for spec in self.base}

    def extra_keys(self) -> dict[str, set[str]]:
        return {
            extra: {dep_key(spec) for spec in specs}
            for extra, specs in self.extras.items()
        }

    def declared_keys(self) -> set[str]:
        keys = self.base_keys()
        for extra in self.extra_keys().values():
            keys |= extra
        return keys


def _read_distribution(home: Path) -> Distribution | None:
    pyproject = home / "pyproject.toml"
    if tomllib is None or not pyproject.is_file():
        return None
    try:
        data = tomllib.loads(pyproject.read_text(encoding="utf-8"))
    except Exception:
        return None
    project = data.get("project") or {}
    name = project.get("name")
    if not name:
        return None
    src = home / "src"
    return Distribution(
        name=name,
        key=dep_key(name),
        home=home,
        base=list(project.get("dependencies") or []),
        extras={
            str(extra): list(specs)
            for extra, specs in (project.get("optional-dependencies") or {}).items()
        },
        src=src if src.is_dir() else None,
    )


def read_distributions(root: Path) -> list[Distribution]:
    """Every distribution the tree declares: the root
    metapackage and each ``packages/*`` folder carrying a
    pyproject with a project name, in path order."""
    homes = [root]
    packages = root / "packages"
    if packages.is_dir():
        homes += sorted(p for p in packages.iterdir() if p.is_dir())
    found = []
    for home in homes:
        dist = _read_distribution(home)
        if dist is not None:
            found.append(dist)
    return found


def repo_prefixes(dists: list[Distribution]) -> dict[str, str]:
    """Dotted module prefix -> the repo distribution shipping
    it, read from the src layouts: every package folder chain
    and module file under each distribution's src stands as a
    prefix (``gameright.media.clip`` names gameright-media at
    each of its prefixes)."""
    prefixes: dict[str, str] = {}
    for dist in dists:
        if dist.src is None:
            continue
        for path in sorted(dist.src.rglob("*")):
            rel = path.relative_to(dist.src)
            # Only an importable name stands as a prefix: a
            # part that is no identifier (an egg-info folder
            # an install left in the tree, a data folder with
            # a dash or a dot in its name) ships no module,
            # and a __pycache__ folder ships only bytecode.
            if any(
                not part.isidentifier() or part == "__pycache__"
                for part in rel.parts
            ):
                continue
            if path.is_dir():
                prefixes.setdefault(".".join(rel.parts), dist.key)
            elif path.suffix == ".py":
                dotted = ".".join(rel.with_suffix("").parts)
                if dotted.endswith(".__init__"):
                    dotted = dotted[: -len(".__init__")]
                prefixes.setdefault(dotted, dist.key)
    return prefixes


def deps_toml_modules(root: Path) -> dict[str, set[str]]:
    """Distribution key -> the import names the tree's
    deps manifests declare for it: every manifest's
    python-module entries state their dep's module outright
    (issue #96), keyed by the entry's own name. A package's
    set stands as fragments under ``data/deps/`` (issue
    #2388) or as a bundled ``data/deps.toml`` — both forms
    are read, as they stand."""
    modules: dict[str, set[str]] = {}
    if tomllib is None:
        return modules
    manifests = sorted(root.glob("packages/*/src/**/data/deps/*.toml"))
    manifests += sorted(root.glob("packages/*/src/**/data/deps.toml"))
    for manifest in manifests:
        try:
            data = tomllib.loads(manifest.read_text(encoding="utf-8"))
        except Exception:
            continue
        for entry_name, entry in data.items():
            if not isinstance(entry, dict):
                continue
            if entry.get("kind") != "python-module":
                continue
            module = entry.get("module")
            if module:
                modules.setdefault(dep_key(entry_name), set()).add(
                    str(module).split(".")[0]
                )
    return modules


def installed_modules() -> dict[str, set[str]]:
    """Distribution key -> its top-level import names, from
    the judging environment's installed metadata. An
    environment carrying none of the tree's distributions
    simply contributes nothing."""
    try:
        from importlib import metadata
    except Exception:
        return {}
    try:
        by_module = metadata.packages_distributions()
    except Exception:
        return {}
    modules: dict[str, set[str]] = {}
    for module, names in by_module.items():
        for name in names:
            modules.setdefault(dep_key(name), set()).add(module)
    return modules


class Attribution:
    """Which distribution provides a module, derived once
    over a tree's declarations (see the module docstring for
    the four sources)."""

    def __init__(self, root: Path, dists: list[Distribution]):
        self.prefixes = repo_prefixes(dists)
        self.repo_tops: dict[str, set[str]] = {}
        for dotted, key in self.prefixes.items():
            self.repo_tops.setdefault(key, set()).add(dotted.split(".")[0])
        self.manifest = deps_toml_modules(root)
        self.installed = installed_modules()
        self.known_keys = {dist.key for dist in dists}
        for dist in dists:
            self.known_keys |= dist.declared_keys()

    def modules_of(self, key: str) -> set[str]:
        """The top-level import names a distribution key
        provides, from every derived source."""
        modules = set(self.repo_tops.get(key, set()))
        modules |= self.manifest.get(key, set())
        modules |= self.installed.get(key, set())
        modules.add(_module_name(key))
        return modules

    def import_names(self, key: str) -> set[str]:
        """The import names to actually load for a key: the
        names the derived sources state (a manifest's module
        field, the installed metadata, the tree's layouts).
        The normalized distribution name is a fallback for
        when no source states a name — stated as a guess in
        modules_of for matching, but never loaded beside a
        real name: Pillow's module is PIL, and importing the
        guess 'pillow' beside it fails a sound set."""
        modules = set(self.repo_tops.get(key, set()))
        modules |= self.manifest.get(key, set())
        modules |= self.installed.get(key, set())
        if not modules:
            modules.add(_module_name(key))
        return modules

    def provider_of_top(self, top: str) -> str | None:
        """The distribution key providing a top-level module,
        or None where no derived source attributes it. A repo
        distribution's own layout outranks the looser sources:
        the tree's code is the tree's fact."""
        for key in self.repo_tops:
            if top in self.repo_tops[key]:
                return key
        for source in (self.manifest, self.installed):
            for key, modules in source.items():
                if top in modules:
                    return key
        for key in self.known_keys:
            if _module_name(key) == top:
                return key
        return None

    def provider_of_dotted(self, dotted: str) -> str | None:
        """The repo distribution shipping a dotted module, by
        its longest standing prefix in the src layouts."""
        parts = dotted.split(".")
        for end in range(len(parts), 0, -1):
            key = self.prefixes.get(".".join(parts[:end]))
            if key is not None:
                return key
        return None
