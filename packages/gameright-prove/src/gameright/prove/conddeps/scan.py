"""The import scan: a tree's imports, attributed.

Issue #2121's second shared piece. Every ``.py`` under a
distribution's src is walked for its imports (ast, level-0
``import`` and ``from`` statements), and each import is
attributed through declarations.Attribution: to the standard
library, to the importing distribution itself, to a
distribution it declares (in base, or in one extra — the
conditional form), to a distribution it does not declare, or
to nothing derived at all. Federation-internal imports
(``gameright.*`` reaching across distributions) are recorded
for the exercise's derivations and stand outside the check's
judgement: their declaration vehicle is the federated
registry itself, judged by contracts and load-graph.

From the attributed scan, the derivations both halves use:
the components under a set (the product modules whose
imports reach the set's deps) and the suites gated on a set
(the test modules, in the owning distribution's tests, that
import a set dep or a component under the set — kits ride
with the test modules that import them).
"""
from __future__ import annotations

import ast
import sys
from dataclasses import dataclass, field
from pathlib import Path

from .declarations import Attribution, Distribution, dep_key


@dataclass
class ImportUse:
    module: str  # the dotted module as written
    rel: str  # the importing file, tree-relative
    line: int


@dataclass
class PackageScan:
    dist: Distribution
    uses: list[ImportUse] = field(default_factory=list)
    # (use, provider key) where the provider stands declared
    # only in the named extras of this distribution
    conditional: list[tuple[ImportUse, str, tuple[str, ...]]] = field(
        default_factory=list
    )
    # (use, provider key or None) the check fails on: an
    # import no declaration of this distribution carries
    undeclared: list[tuple[ImportUse, str | None]] = field(default_factory=list)


@dataclass
class ConditionalSet:
    """One declared set: a distribution's extra, with the
    derivations the exercise runs on."""

    dist: Distribution
    extra: str
    specs: list[str]  # the extra's requirement specs, verbatim

    @property
    def name(self) -> str:
        return f"{self.dist.name}[{self.extra}]"


def _imports_of(path: Path, rel: str) -> list[ImportUse]:
    try:
        tree = ast.parse(path.read_text(encoding="utf-8", errors="replace"))
    except (SyntaxError, ValueError):
        return []
    uses = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                uses.append(ImportUse(alias.name, rel, node.lineno))
        elif isinstance(node, ast.ImportFrom):
            if node.level == 0 and node.module:
                uses.append(ImportUse(node.module, rel, node.lineno))
    return uses


def _module_dotted(src: Path, path: Path) -> str:
    rel = path.relative_to(src)
    dotted = ".".join(rel.with_suffix("").parts)
    if dotted.endswith(".__init__"):
        dotted = dotted[: -len(".__init__")]
    return dotted


def scan_distribution(
    root: Path, dist: Distribution, attribution: Attribution
) -> PackageScan:
    scan = PackageScan(dist=dist)
    if dist.src is None:
        return scan
    base_keys = dist.base_keys()
    extra_keys = dist.extra_keys()
    own_tops = attribution.repo_tops.get(dist.key, set())
    for path in sorted(dist.src.rglob("*.py")):
        rel = str(path.relative_to(root))
        for use in _imports_of(path, rel):
            scan.uses.append(use)
            top = use.module.split(".")[0]
            if top in sys.stdlib_module_names or top in own_tops:
                continue
            if top == "gameright":
                # Federation-internal: recorded above, judged
                # by the registry's own checks, not this one.
                continue
            provider = attribution.provider_of_top(top)
            if provider is not None and provider == dist.key:
                continue
            if provider is not None and provider in base_keys:
                continue
            extras = tuple(
                extra
                for extra, keys in extra_keys.items()
                if provider is not None and provider in keys
            )
            if extras:
                scan.conditional.append((use, provider, extras))
            else:
                scan.undeclared.append((use, provider))
    return scan


def declared_sets(dists: list[Distribution]) -> list[ConditionalSet]:
    """Every conditional set the tree declares, in
    declaration order (distribution path order, then the
    pyproject's own extra order)."""
    sets = []
    for dist in dists:
        for extra, specs in dist.extras.items():
            sets.append(ConditionalSet(dist=dist, extra=extra, specs=list(specs)))
    return sets


def set_dep_keys(cset: ConditionalSet) -> set[str]:
    return {dep_key(spec) for spec in cset.specs}


def components_under(
    root: Path, cset: ConditionalSet, attribution: Attribution
) -> list[str]:
    """The product modules under a set: the owning
    distribution's src modules whose imports reach one of
    the set's deps — by dotted prefix for a repo
    distribution's modules, by top-level attribution for a
    third-party dep."""
    dist = cset.dist
    if dist.src is None:
        return []
    keys = set_dep_keys(cset)
    dep_tops: set[str] = set()
    for key in keys:
        dep_tops |= attribution.modules_of(key)
    components = []
    for path in sorted(dist.src.rglob("*.py")):
        reached = False
        for use in _imports_of(path, str(path)):
            dotted_owner = attribution.provider_of_dotted(use.module)
            if dotted_owner is not None and dotted_owner in keys:
                reached = True
                break
            if use.module.split(".")[0] in dep_tops and (
                attribution.provider_of_top(use.module.split(".")[0]) in keys
            ):
                reached = True
                break
        if reached:
            components.append(_module_dotted(dist.src, path))
    return components


def import_targets(cset: ConditionalSet, attribution: Attribution) -> list[str]:
    """The modules the exercise imports to prove the set
    loads: each dep's own import names (the third-party
    deps' top-level modules; a repo dep's modules as the
    components under the set reach them stands in
    components_under — here a repo dep contributes its
    principal package prefixes)."""
    targets: list[str] = []
    for key in sorted(set_dep_keys(cset)):
        if key in attribution.repo_tops:
            # A repo distribution: its shipped prefixes at
            # the second level name its surfaces (gameright.X);
            # a flat top-level module names itself.
            for dotted in sorted(attribution.prefixes):
                if attribution.prefixes[dotted] != key:
                    continue
                if "." in dotted and dotted.count(".") == 1:
                    targets.append(dotted)
                elif "." not in dotted:
                    targets.append(dotted)
        else:
            targets.extend(sorted(attribution.import_names(key)))
    return targets


def gated_suites(
    root: Path, cset: ConditionalSet, attribution: Attribution
) -> list[Path]:
    """The suites gated on a set: the test modules in the
    owning distribution's tests folder that import one of
    the set's deps or a component under the set, directly —
    derived by the same scan, never listed by hand."""
    dist = cset.dist
    tests = dist.home / "tests"
    if not tests.is_dir():
        return []
    keys = set_dep_keys(cset)
    dep_tops: set[str] = set()
    for key in keys:
        dep_tops |= attribution.modules_of(key)
    components = set(components_under(root, cset, attribution))
    suites = []
    for path in sorted(tests.glob("test_*.py")):
        for module in _suite_imports(path):
            top = module.split(".")[0]
            if top in dep_tops and attribution.provider_of_top(top) in keys:
                suites.append(path)
                break
            if attribution.provider_of_dotted(module) in keys:
                suites.append(path)
                break
            if any(
                module == comp or module.startswith(comp + ".")
                for comp in components
            ):
                suites.append(path)
                break
    return suites


def _suite_imports(path: Path) -> list[str]:
    """The dotted names a test module imports, with the
    from-form's aliases joined: ``from alpha import engine``
    imports alpha.engine, and the suite stands or falls with
    that module, not with the parent package alone — the
    bare parent (``import alpha``, ``from alpha import
    other``) imports neither the dep nor the component and
    gates nothing."""
    try:
        tree = ast.parse(path.read_text(encoding="utf-8", errors="replace"))
    except (SyntaxError, ValueError):
        return []
    modules = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            modules.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            if node.level == 0 and node.module:
                modules.append(node.module)
                modules.extend(
                    f"{node.module}.{alias.name}"
                    for alias in node.names
                    if alias.name != "*"
                )
    return modules
