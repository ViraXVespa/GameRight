"""The row→door join, read for the verdict lines (issue #1008).

design/routes.yaml denominates the join: a door's ``systems:``
list names the code-map systems its doc governs — the join
the roadmap's door axis builds and its check judges, in the
doc toolset. The prove umbrella reads
the same declaration here, in this package's own hand —
gameright-prove carries no gameright-doc dependency, the rule
this package's own code-map reading already follows — and stamps
each verdict line with the door(s) the join names for the
row the verdict answers to: a check's row is the package that
implements it (``ruleset.CHECK_SYSTEMS``), a case's rows are
the areas it covers. A report then routes a verdict from the
verdict's own fields, instead of a reader joining check →
package → door by hand.

The join is the tree's denomination, never this package's
guess: a system no door's ``systems:`` names — no join
declared, a doorless row, an undecided row — earns no stamp,
exactly as the roadmap's renders name no door they cannot
derive. A routes file that cannot be read earns no stamps
either; load-graph names that defect on its own surface.
"""
from __future__ import annotations

from pathlib import Path

from gameright.core.found import read_routes

from .cases import Case, _slugify
from .ruleset import CHECK_SYSTEMS

ROUTES_FILE = "design/routes.yaml"


def routes_join(root: Path) -> dict[str, tuple[str, ...]]:
    """System slug → the doors whose ``systems:`` names it, in
    declaration order, from the tree's design/routes.yaml.
    Empty when the tree carries no readable routes, or no door
    declares a systems list."""
    data, problem = read_routes(root / ROUTES_FILE)
    if problem or not isinstance(data, dict):
        return {}
    doors = data.get("doors")
    if not isinstance(doors, dict):
        return {}
    join: dict[str, list[str]] = {}
    for name, spec in doors.items():
        if not isinstance(spec, dict):
            continue
        systems = spec.get("systems")
        if not isinstance(systems, list):
            continue
        for system in systems:
            if not isinstance(system, str) or not system.strip():
                continue
            slug = _slugify(system)
            if slug and name not in join.setdefault(slug, []):
                join[slug].append(name)
    return {slug: tuple(names) for slug, names in join.items()}


def check_doors(join: dict[str, tuple[str, ...]]) -> dict[str, tuple[str, ...]]:
    """Check name → its owning door(s), for the checks the
    join denominates: the check's system (CHECK_SYSTEMS)
    joined through the tree's routes. A check whose system
    the join does not govern is absent — no stamp, no guess."""
    out: dict[str, tuple[str, ...]] = {}
    for name, system in CHECK_SYSTEMS.items():
        doors = join.get(_slugify(system), ())
        if doors:
            out[name] = doors
    return out


def case_doors(
    case: Case, join: dict[str, tuple[str, ...]]
) -> tuple[str, ...]:
    """The doors a case's verdict carries: the join's doors
    for each code-map area the case covers, in covers order,
    deduped. A case covering no governed area carries none."""
    out: list[str] = []
    for area in case.covers:
        for door in join.get(_slugify(area), ()):
            if door not in out:
                out.append(door)
    return tuple(out)
