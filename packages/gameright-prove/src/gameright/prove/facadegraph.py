"""facade-graph — the facade-aware dependency graph (issue #1406).

Split surfaces analyzed as one functional whole. This tree splits
its modules by a facade discipline: a facade module is the thin
composition over its sibling pieces — it re-exports the pieces'
names so the import paths it has always offered keep working, and
consumers name the facade, never the pieces. A dependency read
that judges modules one by one misreads that shape in both
directions: a piece can look dead though its facade is live, and
— the Cutter trim-sweep incident the size audit recorded — every
fragment reads as wired whether it earns its place or not, so the
read reports "zero dead modules" while the bloat sits inside the
wired whole (over-split files, facade layers, a protocol written
three times in parallel inside one unit). The Author's correction
on that audit stands at the head of this module's design: module
relations alone tell nothing useful here.

So this check first forms the units the tree actually ships —
a facade and the pieces it fronts are one unit — states its
reachability and liveness verdicts for the unit, and then reads
the whole's shape: facade layering inside the unit, hollow
re-export pieces, code blocks repeated inside the unit, and
function families implemented in parallel under one role suffix.
Those shape reads are the honing's input (the size sweep, issue
#1405, audits and names a split surface until this graph stands);
the only verdict this check fails on is a unit nothing reaches.

The unit rule. For every Python module under the tree's declared
code roots (``gameright.core.found.code_roots`` — the same
universe file-cap judges):

- a module P is a *piece* of front door F when every non-test
  importer of P is F or another member of F's unit (a fixpoint
  from F). A module imported by two unrelated modules is nobody's
  piece: a shared library stands as its own unit. A package's
  ``__init__`` is its package module (``affectedmap``'s naming)
  and fronts its submodules by the same rule;
- a *unit* is the maximal set closed under the piece rule from
  one front door; every module stands in exactly one unit,
  singletons included. Doors seat largest-unit-first, name order
  breaking ties, so the partition is deterministic;
- edges are import edges between units plus *string edges*: a
  string literal naming a tree module, or a ``module:attr``
  handler string of the registry's form, is an edge of the string
  kind, and pyproject script / entry-point declarations name
  roots the same way — commands in this tree wire through handler
  strings, so a module can be fully live with no import edge
  pointing at it. A bare single-name import resolves to the one
  same-directory module of that name (the script-directory
  convention);
- *roots* are the modules named by pyproject scripts and entry
  points, ``__main__`` modules and modules carrying a
  ``__main__`` guard, and test modules (``test_*.py``,
  ``*_test.py``, ``conftest.py``) as test roots.

Verdicts, per unit: **live** (a non-test root reaches it by
import edges, or it is one), **string-reached** (reached only
when string edges count — reported, never dead: the godot-qa
reference graph's discipline for dynamically reached code),
**test-only** (reached only from test roots), **dead** (no root
of any kind and no string edge reaches it).

Reuse, and its limits (the design record on issue #1406 carries
the full statement): the module naming and walk are
``affectedmap``'s; the universe is ``found.code_roots``; the
result form is ``Found``; the repeated-block defaults (8 lines,
gate score 12) are the dupes gate's, kept as named literal
mirrors like the godot-qa threshold mirrors in
``gameright.godot.prove``. The godot-qa dupes/unused instruments
are GDScript instruments and cannot be imported from this
package without inverting the dependency the bridges there
exist to respect; the name-level read the unit rule is made of
(top-level defs, from-import names, ``__all__``, string literals)
does not exist in ``affectedmap``'s module-level read, so it is
this module's own.
"""
from __future__ import annotations

import ast
import re
from collections import defaultdict
from hashlib import sha1
from pathlib import Path

from gameright.core.found import Found, code_roots

from .affectedmap import module_name

# The repeated-block read's defaults: the dupes gate's own
# (godot_qa.dupes DEFAULT_MIN_BLOCK / DEFAULT_GATE_SCORE), kept
# as literals because the kit cannot be imported from this
# package — the same deliberate mirror gameright.godot.prove
# keeps for those constants, named at its site as here.
MIN_BLOCK = 8
GATE_SCORE = 12

_SKIP_DIRS = {".git", "__pycache__", "build", "dist", "node_modules", ".venv"}

_HANDLER_RE = re.compile(r"^([A-Za-z_][\w.]*):([\w.]+)$")
_ENTRY_RE = re.compile(r"""["']([A-Za-z_][\w.]*):([\w.]+)["']""")

_TEST_PREFIX = "test_"
_TEST_SUFFIX = "_test.py"


def _is_test_module(rel: str) -> bool:
    """A collected test module: a runner's root, never a judged unit."""
    name = Path(rel).name
    return (
        name.startswith(_TEST_PREFIX)
        or name.endswith(_TEST_SUFFIX)
        or name == "conftest.py"
    )


def _is_test_path(rel: str) -> bool:
    """Any file standing in a tests directory (support modules included)."""
    return "tests" in Path(rel).parts or _is_test_module(rel)


class _Module:
    """One module's read: the names the unit rule is made of."""

    def __init__(self, name: str, rel: str) -> None:
        self.name = name
        self.rel = rel
        self.defs: set[str] = set()
        self.functions: list[tuple[str, int, int]] = []  # (name, lineno, span)
        self.from_imports: dict[str, set[str]] = {}
        self.imports: set[str] = set()
        self.all: set[str] | None = None
        self.strings: list[str] = []
        self.main_guard = False
        self.lines = 0


def _package_parts(name: str, rel: str) -> list[str]:
    """The package a module's relative imports resolve against."""
    parts = name.split(".") if name else []
    if Path(rel).name == "__init__.py":
        return parts
    return parts[:-1]


def _resolve_relative(pkg: list[str], module: str | None, level: int) -> str:
    if level == 0:
        return module or ""
    base = pkg[: len(pkg) - level + 1] if level <= len(pkg) else []
    return ".".join(base + ([module] if module else []))


def _read_module(root: Path, rel: str) -> _Module:
    mod = _Module(module_name(root, rel), rel)
    try:
        text = (root / rel).read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return mod
    mod.lines = text.count("\n") + (1 if text and not text.endswith("\n") else 0)
    try:
        tree = ast.parse(text)
    except (SyntaxError, ValueError):
        return mod
    pkg = _package_parts(mod.name, rel)
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            mod.defs.add(node.name)
        elif isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    mod.defs.add(target.id)
                    if target.id == "__all__" and isinstance(
                        node.value, (ast.List, ast.Tuple)
                    ):
                        mod.all = {
                            elt.value
                            for elt in node.value.elts
                            if isinstance(elt, ast.Constant)
                            and isinstance(elt.value, str)
                        }
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            mod.defs.add(node.target.id)
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            span = (node.end_lineno or node.lineno) - node.lineno + 1
            mod.functions.append((node.name, node.lineno, span))
        elif isinstance(node, ast.ImportFrom):
            src = _resolve_relative(pkg, node.module, node.level)
            if src:
                mod.from_imports.setdefault(src, set()).update(
                    alias.name for alias in node.names
                )
        elif isinstance(node, ast.Import):
            mod.imports.update(alias.name for alias in node.names)
        elif isinstance(node, ast.Constant) and isinstance(node.value, str):
            mod.strings.append(node.value)
        elif isinstance(node, ast.If) and _is_main_guard(node):
            mod.main_guard = True
    return mod


def _is_main_guard(node: ast.If) -> bool:
    test = node.test
    if not isinstance(test, ast.Compare) or len(test.ops) != 1:
        return False
    if not isinstance(test.ops[0], ast.Eq):
        return False
    sides = [test.left, *test.comparators]
    names = {
        side.id for side in sides if isinstance(side, ast.Name)
    }
    values = {
        side.value for side in sides if isinstance(side, ast.Constant)
    }
    return "__name__" in names and "__main__" in values


def _tree_modules(root: Path, roots: list[str]) -> dict[str, _Module]:
    """Every Python module under the tree's code roots, by name."""
    modules: dict[str, _Module] = {}
    for rel_root in roots:
        base = root / rel_root
        if not base.is_dir():
            continue
        for dirpath, dirnames, filenames in _walk(base):
            dirnames[:] = [
                d
                for d in dirnames
                if d not in _SKIP_DIRS and not d.endswith(".egg-info")
            ]
            for filename in sorted(filenames):
                if not filename.endswith(".py"):
                    continue
                rel = (Path(dirpath) / filename).relative_to(root).as_posix()
                mod = _read_module(root, rel)
                modules.setdefault(mod.name, mod)
    return modules


def _walk(base: Path):
    import os

    yield from os.walk(base)


def _resolve_in_tree(names: set[str], dotted: str) -> str | None:
    """The tree module a dotted name denotes, walking up parents."""
    target = dotted
    while target and target not in names:
        target = target.rpartition(".")[0]
    return target or None


def _import_edges(
    modules: dict[str, _Module],
) -> tuple[
    dict[str, set[str]],
    dict[str, set[str]],
    dict[str, set[str]],
    dict[str, set[str]],
]:
    """(import edges, reach edges, string edges, string reach edges).

    Import edges come from plain and from imports, resolved to
    tree modules (a from-import of a name that is itself a
    submodule names that submodule too); a bare single-name
    import resolves to the one same-directory module of that
    name. String edges come from string literals naming a tree
    module or carrying a ``module:attr`` handler string.

    The reach maps close every target over its ancestor
    packages — importing ``a.b.c`` executes ``a``'s and
    ``a.b``'s ``__init__`` on the way in — and serve
    reachability only: unit formation reads the direct edges,
    because a package module is imported by everything in its
    package and would otherwise be swallowed as a "piece" of
    every unit in it.
    """
    names = set(modules)
    by_dir_stem: dict[tuple[str, str], str] = {}
    for mod in modules.values():
        path = Path(mod.rel)
        by_dir_stem.setdefault((path.parent.as_posix(), path.stem), mod.name)

    def bare(name: str, importer: _Module) -> str | None:
        if "." in name:
            return None
        return by_dir_stem.get(
            (Path(importer.rel).parent.as_posix(), name)
        )

    def add(edge_map: dict[str, set[str]], importer: str, target: str | None) -> None:
        if target and target != importer:
            edge_map[importer].add(target)

    edges: dict[str, set[str]] = defaultdict(set)
    string_edges: dict[str, set[str]] = defaultdict(set)
    for mod in modules.values():
        for src in list(mod.from_imports) + list(mod.imports):
            add(edges, mod.name, _resolve_in_tree(names, src) or bare(src, mod))
        for src, imported in mod.from_imports.items():
            for item in imported:
                add(edges, mod.name, _resolve_in_tree(names, f"{src}.{item}"))
        for text in mod.strings:
            # A handler string is tried first: its module part
            # contains dots the plain walk-up would climb past,
            # resolving "a.b.c:func" to the package a.b instead.
            match = _HANDLER_RE.match(text)
            if match:
                add(string_edges, mod.name, _resolve_in_tree(names, match.group(1)))
                continue
            add(string_edges, mod.name, _resolve_in_tree(names, text))

    def closed(edge_map: dict[str, set[str]]) -> dict[str, set[str]]:
        out: dict[str, set[str]] = defaultdict(set)
        for importer, targets in edge_map.items():
            for target in targets:
                out[importer].add(target)
                parts = target.split(".")
                for cut in range(1, len(parts)):
                    ancestor = ".".join(parts[:cut])
                    if ancestor in names and ancestor != importer:
                        out[importer].add(ancestor)
        return out

    return edges, closed(edges), string_edges, closed(string_edges)


def _declared_roots(root: Path, roots: list[str], modules: dict[str, _Module]) -> set[str]:
    """Modules the tree's own declarations make entry points.

    Every pyproject in the tree (the root's and each package's)
    is read for ``module:attr`` strings — console scripts and
    entry points alike: the registry's definitions modules are
    named exactly that way, and a declaration is a root whatever
    section carries it.
    """
    names = set(modules)
    declared: set[str] = set()
    candidates = [root / "pyproject.toml"]
    for rel_root in roots:
        base = root / rel_root
        if base.is_dir():
            candidates.extend(sorted(base.rglob("pyproject.toml")))
    for path in candidates:
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        for match in _ENTRY_RE.finditer(text):
            target = _resolve_in_tree(names, match.group(1))
            if target:
                declared.add(target)
    return declared


def _form_units(
    modules: dict[str, _Module],
    importers: dict[str, set[str]],
) -> list[tuple[str, frozenset[str]]]:
    """The unit partition: (front door, members), deterministic.

    A module joins a door's unit when every non-test importer of
    it already stands in the unit; growth is a fixpoint from the
    door. Doors seat largest-unit-first (name order on ties), so
    a module two doors could claim goes to the larger unit, and
    every module ends in exactly one unit.
    """

    def grow(door: str, claimed: set[str]) -> set[str]:
        unit = {door}
        changed = True
        while changed:
            changed = False
            for name, mod in modules.items():
                if name in unit or name in claimed or _is_test_module(mod.rel):
                    continue
                imps = importers.get(name, set())
                if imps and imps <= unit:
                    unit.add(name)
                    changed = True
        return unit

    sizes: list[tuple[int, str]] = []
    for name, mod in modules.items():
        if _is_test_module(mod.rel):
            continue
        unit = grow(name, set())
        if len(unit) > 1:
            sizes.append((len(unit), name))
    sizes.sort(key=lambda row: (-row[0], row[1]))
    claimed: set[str] = set()
    units: list[tuple[str, frozenset[str]]] = []
    for _size, door in sizes:
        if door in claimed:
            continue
        unit = grow(door, claimed)
        if len(unit) <= 1:
            continue
        units.append((door, frozenset(unit)))
        claimed.update(unit)
    for name in sorted(modules):
        if name not in claimed and not _is_test_module(modules[name].rel):
            units.append((name, frozenset({name})))
            claimed.add(name)
    units.sort(key=lambda row: row[0])
    return units


def _reach(
    edges: dict[str, set[str]], starts: set[str]
) -> set[str]:
    seen = set(starts)
    stack = list(starts)
    while stack:
        node = stack.pop()
        for target in edges.get(node, ()):
            if target not in seen:
                seen.add(target)
                stack.append(target)
    return seen


def _normalized_lines(text: str) -> list[tuple[str, int]]:
    """(normalized line, 1-based line number): comments and blank
    lines dropped, whitespace collapsed — the dupes block read's
    normalization, at module level."""
    out: list[tuple[str, int]] = []
    for lineno, raw in enumerate(text.splitlines(), 1):
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            continue
        out.append((re.sub(r"\s+", " ", stripped), lineno))
    return out


def _duplicated_blocks(
    files: list[tuple[str, list[tuple[str, int]]]],
    *,
    min_block: int,
    min_score: int,
) -> tuple[int, list[tuple[tuple[str, int], ...]]]:
    """Repeated code blocks across one unit's files.

    ``files`` is (rel path, normalized lines) per file. Returns
    (duplicated line total, block locations): each block is the
    tuple of (rel, first line) it stands at, copies beyond the
    first counting (copies-1) x block length into the total,
    judged at the gate score. A seed window with very many
    occurrences is reported at the window's own length rather
    than extended pairwise, so a boilerplate-dense unit stays
    bounded.
    """
    seq: list[tuple[str, str, int]] = []  # (norm, rel, lineno)
    for rel, lines in files:
        seq.extend((norm, rel, lineno) for norm, lineno in lines)
    norms = [row[0] for row in seq]
    seeds: dict[str, list[int]] = defaultdict(list)
    for i in range(len(norms) - min_block + 1):
        digest = sha1("\n".join(norms[i : i + min_block]).encode()).hexdigest()
        seeds[digest].append(i)
    blocks: dict[tuple[str, ...], set[int]] = defaultdict(set)
    for starts in seeds.values():
        if len(starts) < 2:
            continue
        if len(starts) > 20:
            for start in starts:
                blocks[tuple(norms[start : start + min_block])].add(start)
            continue
        for a in range(len(starts)):
            for b in range(a + 1, len(starts)):
                i, j = starts[a], starts[b]
                length = min_block
                while (
                    i + length < len(norms)
                    and j + length < len(norms)
                    and norms[i + length] == norms[j + length]
                ):
                    length += 1
                back = 0
                while (
                    i - back - 1 >= 0
                    and j - back - 1 >= 0
                    and norms[i - back - 1] == norms[j - back - 1]
                ):
                    back += 1
                content = tuple(norms[i - back : i + length])
                blocks[content].add(i - back)
                blocks[content].add(j - back)
    total = 0
    locations: list[tuple[tuple[str, int], ...]] = []
    for content, starts in blocks.items():
        score = (len(starts) - 1) * len(content)
        if score < min_score:
            continue
        total += score
        locations.append(
            tuple(sorted((seq[s][1], seq[s][2]) for s in starts))
        )
    locations.sort()
    return total, locations


def _parallel_families(
    modules: dict[str, _Module], members: frozenset[str]
) -> list[tuple[str, list[tuple[str, str, int, int]], int]]:
    """Function families implemented in parallel inside a unit.

    Functions are grouped by the longest name suffix (at least
    two underscore-separated tokens) they share across differing
    prefixes — the ``_baseline_lines`` / ``_dupe_baseline_lines``
    / ``_component_baseline_lines`` shape. A group reports when
    it carries at least three members spanning at least thirty
    lines; its figure is the lines standing beyond the first
    (largest) implementation — the unification mass, stated
    beside the verbatim repeated-block figure, never merged
    with it.
    """
    funcs: list[tuple[str, str, int, int]] = []  # (name, module, lineno, span)
    for name in sorted(members):
        for fname, lineno, span in modules[name].functions:
            funcs.append((fname, name, lineno, span))
    by_suffix: dict[str, list[tuple[str, str, int, int]]] = defaultdict(list)
    for entry in funcs:
        tokens = entry[0].split("_")
        for cut in range(1, len(tokens) - 1):
            suffix = "_".join(tokens[cut:])
            if len(suffix.split("_")) >= 2:
                by_suffix[suffix].append(entry)
    groups: list[tuple[str, list[tuple[str, str, int, int]]]] = []
    for suffix, entries in by_suffix.items():
        prefixes = {entry[0][: len(entry[0]) - len(suffix)] for entry in entries}
        if len(entries) >= 3 and len(prefixes) >= 3:
            groups.append((suffix, entries))
    groups.sort(key=lambda row: (-len(row[0]), row[0]))
    claimed: set[tuple[str, str, int]] = set()
    report: list[tuple[str, list[tuple[str, str, int, int]], int]] = []
    for suffix, entries in groups:
        members_left = [
            entry
            for entry in entries
            if (entry[0], entry[1], entry[2]) not in claimed
        ]
        if len(members_left) < 3:
            continue
        total_span = sum(entry[3] for entry in members_left)
        if total_span < 30:
            continue
        excess = total_span - max(entry[3] for entry in members_left)
        if excess <= 0:
            continue
        claimed.update((e[0], e[1], e[2]) for e in members_left)
        report.append((suffix, sorted(members_left), excess))
    return report


def facade_graph(
    root: Path,
    *,
    show_all: bool = False,
    min_block: int = MIN_BLOCK,
    min_score: int = GATE_SCORE,
) -> Found:
    """The facade-aware dependency graph over a tree's code roots.

    Forms the units the tree's facade discipline ships, states a
    reachability verdict per unit, and reports the whole's shape
    (layered facades, hollow pieces, code repeated inside the
    unit, function families implemented in parallel). FAILs only
    on a dead unit — a unit no root and no string edge reaches;
    a tree with no Python under its code roots is INFO.
    """
    roots, problem = code_roots(root)
    if problem:
        return Found(
            lines=[
                "facade-graph: the tree's code-roots declaration "
                f"could not be read: {problem}",
                "The declaration is the one input this verdict "
                "stands on; fix it (or remove it) before judging. "
                "Nothing was checked.",
            ],
            status="FAIL",
            fields={"error": "code-roots-unreadable", "checked": 0},
        )
    modules = _tree_modules(root, roots)
    if not modules:
        return Found(
            lines=[
                "facade-graph: no Python modules stand under the "
                f"tree's code roots ({', '.join(roots)}); nothing "
                "was examined."
            ],
            status="INFO",
            fields={"checked": 0, "roots": ",".join(roots)},
        )
    edges, reach_edges, _string_edges, string_reach_edges = _import_edges(modules)
    importers: dict[str, set[str]] = defaultdict(set)
    for importer, targets in edges.items():
        for target in targets:
            if not _is_test_module(modules[importer].rel):
                importers[target].add(importer)
    units = _form_units(modules, importers)
    unit_of = {name: door for door, members in units for name in members}

    def unit_edges(edge_map: dict[str, set[str]]) -> dict[str, set[str]]:
        out: dict[str, set[str]] = defaultdict(set)
        for importer, targets in edge_map.items():
            if importer not in unit_of:
                continue
            for target in targets:
                if target in unit_of and unit_of[target] != unit_of[importer]:
                    out[unit_of[importer]].add(unit_of[target])
        return out

    import_unit_edges = unit_edges(reach_edges)
    all_unit_edges: dict[str, set[str]] = defaultdict(set)
    for door, targets in import_unit_edges.items():
        all_unit_edges[door].update(targets)
    for door, targets in unit_edges(string_reach_edges).items():
        all_unit_edges[door].update(targets)

    declared = _declared_roots(root, roots, modules)
    root_modules = {
        name
        for name, mod in modules.items()
        if name in declared or mod.main_guard or name.endswith("__main__")
    }
    # Naming a module as an entry point imports its ancestor
    # packages on the way in, so a root's ancestors are roots.
    for name in list(root_modules):
        parts = name.split(".")
        for cut in range(1, len(parts)):
            ancestor = ".".join(parts[:cut])
            if ancestor in modules:
                root_modules.add(ancestor)
    root_units = {unit_of[name] for name in root_modules if name in unit_of}
    # Test modules are roots, not units: their reach flows from
    # the units their imports name, through the test files'
    # own edges, so reachability is computed at module level for
    # the test pass and folded back to units.
    live_units = _reach(import_unit_edges, root_units)
    string_units = _reach(all_unit_edges, root_units) - live_units
    test_starts = {
        target
        for name, mod in modules.items()
        if _is_test_module(mod.rel)
        for target in reach_edges.get(name, ())
        if target in unit_of
    }
    test_units_reached = {
        unit_of[name]
        for name in _reach(reach_edges, test_starts)
        if name in unit_of
    } - live_units - string_units

    verdicts: dict[str, str] = {}
    for door, _members in units:
        if door in live_units:
            verdicts[door] = "live"
        elif door in string_units:
            verdicts[door] = "string-reached"
        elif door in test_units_reached:
            verdicts[door] = "test-only"
        else:
            verdicts[door] = "dead"

    lines: list[str] = []
    facade_units = [(d, m) for d, m in units if len(m) > 1]
    dead = sorted(d for d, v in verdicts.items() if v == "dead")
    counts = defaultdict(int)
    for verdict in verdicts.values():
        counts[verdict] += 1
    lines.append(
        f"facade-graph: {len(modules)} module(s) in {len(units)} unit(s) "
        f"under code roots ({', '.join(roots)}) — {len(facade_units)} "
        f"facade unit(s); verdicts: {counts['live']} live, "
        f"{counts['string-reached']} string-reached, "
        f"{counts['test-only']} test-only, {counts['dead']} dead"
    )
    total_duplicated = 0
    total_parallel = 0
    for door, members in units:
        verdict = verdicts[door]
        member_lines = sum(modules[name].lines for name in members)
        external = {
            unit_of[imp]
            for name in members
            for imp in importers.get(name, set())
            if imp in unit_of and unit_of[imp] != door
        }
        if len(members) > 1 or show_all or verdict != "live":
            lines.append(
                f"UNIT\t{door}\tpieces={len(members) - 1}\t"
                f"lines={member_lines}\tverdict={verdict}\t"
                f"importers={len(external)}"
            )
            for name in sorted(members):
                if name != door:
                    lines.append(f"PIECE\t{door}\t{name}\t{modules[name].lines}")
        if verdict == "dead":
            lines.append(
                f"DEAD\t{door}\t{member_lines} line(s) — no root and "
                "no string edge reaches this unit"
            )
        # shape reads
        for name in sorted(members):
            if name == door:
                continue
            mod = modules[name]
            fronts = sorted(
                other
                for other in members
                if other != name
                and importers.get(other, set()) == {name}
            )
            if fronts:
                lines.append(
                    f"SHAPE\t{door}\tlayered\t{door} -> {name} -> "
                    + ", ".join(fronts)
                )
            if not mod.defs and mod.from_imports:
                lines.append(
                    f"SHAPE\t{door}\thollow\t{name} — a piece defining "
                    "no names of its own (a pure re-export layer)"
                )
        files = []
        for name in sorted(members):
            try:
                text = (root / modules[name].rel).read_text(
                    encoding="utf-8", errors="ignore"
                )
            except OSError:
                continue
            files.append((modules[name].rel, _normalized_lines(text)))
        duplicated, locations = _duplicated_blocks(
            files, min_block=min_block, min_score=min_score
        )
        if duplicated:
            total_duplicated += duplicated
            spots = [
                ", ".join(f"{rel}:{lineno}" for rel, lineno in loc)
                for loc in locations[:4]
            ]
            if len(locations) > 4:
                spots.append(f"+{len(locations) - 4} more block(s)")
            lines.append(
                f"SHAPE\t{door}\tduplicated\t{duplicated} duplicated "
                f"line(s) in {len(locations)} repeated block(s): "
                + "; ".join(spots)
            )
        for suffix, family, excess in _parallel_families(modules, members):
            total_parallel += excess
            names = ", ".join(
                f"{entry[0]} ({entry[1].rsplit('.', 1)[-1]}:{entry[2]})"
                for entry in family[:6]
            )
            if len(family) > 6:
                names += f", +{len(family) - 6} more"
            lines.append(
                f"SHAPE\t{door}\tparallel\t_{suffix} x{len(family)}\t"
                f"{excess} line(s) beyond the first implementation: {names}"
            )
    fields = {
        "modules": len(modules),
        "units": len(units),
        "facade_units": len(facade_units),
        "live": counts["live"],
        "string_reached": counts["string-reached"],
        "test_only": counts["test-only"],
        "dead": len(dead),
        "dead_units": ",".join(dead),
        "duplicated_lines": total_duplicated,
        "parallel_excess_lines": total_parallel,
        "roots": ",".join(roots),
    }
    if dead:
        lines.append(
            "facade-graph: dead unit(s) stand — a trim acts on "
            "unit verdicts, and a unit nothing reaches is the "
            "residue the fragment read could not name."
        )
        return Found(lines=lines, status="FAIL", fields=fields)
    return Found(lines=lines, status="PASS", fields=fields)
