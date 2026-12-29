from __future__ import annotations
from collections import defaultdict
from pathlib import Path
from gameright.core.found import Found, code_roots
from .module import GATE_SCORE, MIN_BLOCK, _is_test_module, _tree_modules
from .edges import _declared_roots, _form_units, _import_edges, _normalized_lines, _reach
from .blocks import _duplicated_blocks, _parallel_families
from .render import serve_form


def facade_graph(
    root: Path,
    *,
    show_all: bool = False,
    unit: str | None = None,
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

    The read is served in render.py's forms: the summary by
    default, one unit's whole read when ``unit`` names a door
    or a member module, the whole graph when ``show_all``.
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

    facade_units = [(d, m) for d, m in units if len(m) > 1]
    dead = sorted(d for d, v in verdicts.items() if v == "dead")
    counts = defaultdict(int)
    for verdict in verdicts.values():
        counts[verdict] += 1
    header = (
        f"facade-graph: {len(modules)} module(s) in {len(units)} unit(s) "
        f"under code roots ({', '.join(roots)}) — {len(facade_units)} "
        f"facade unit(s); verdicts: {counts['live']} live, "
        f"{counts['string-reached']} string-reached, "
        f"{counts['test-only']} test-only, {counts['dead']} dead"
    )
    # Each unit's lines are collected in two parts — its UNIT/PIECE
    # head and its DEAD/SHAPE detail — so the served forms compose
    # from one computation (render.py's serve_form).
    unit_head: dict[str, list[str]] = {}
    unit_detail: dict[str, list[str]] = {}
    unit_external: dict[str, set[str]] = {}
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
        unit_external[door] = external
        head = [
            f"UNIT\t{door}\tpieces={len(members) - 1}\t"
            f"lines={member_lines}\tverdict={verdict}\t"
            f"importers={len(external)}"
        ]
        for name in sorted(members):
            if name != door:
                head.append(f"PIECE\t{door}\t{name}\t{modules[name].lines}")
        unit_head[door] = head
        lines = unit_detail[door] = []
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
    served, status, extra = serve_form(
        header=header,
        units=units,
        unit_head=unit_head,
        unit_detail=unit_detail,
        dead=dead,
        duplicated=total_duplicated,
        parallel=total_parallel,
        verdicts=verdicts,
        unit_external=unit_external,
        out_edges=all_unit_edges,
        unit_of=unit_of,
        unit=unit,
        show_all=show_all,
    )
    fields.update(extra)
    return Found(lines=served, status=status, fields=fields)
