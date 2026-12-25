"""The row→door join, read for the verdict lines (issue #1008).

design/routes.yaml states the join: a door's ``systems:``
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

The join is the tree's stated form, never this package's
guess: a system no door's ``systems:`` names — no join
declared, a doorless row, an undecided row — earns no stamp,
exactly as the roadmap's renders name no door they cannot
derive. A routes file that cannot be read earns no stamps
either; load-graph names that defect on its own surface.

The job half of the address (issue #1227): a verdict's stamp
carries the whole ``door.job`` where the map states the job —
the check's job is prove's own division of its work
(``ruleset.CHECK_JOBS``), a case's is the cases job — and the
door alone where the joined door carries no such job. The
address is checked against the map at the read, never
asserted past it: a door that divides its work under other
job names, or states no jobs, keeps the door stamp it
declares. The selection by address (``prove prove --job``,
jobrun) keys on these same addresses, so the work a verdict
names is the work the address runs.
"""
from __future__ import annotations

from pathlib import Path

from gameright.core.found import read_routes, routes_jobs

from .cases import Case, _slugify
from .ruleset import CHECK_JOBS, CHECK_SYSTEMS
from gameright.core.doclayout import tree_path

ROUTES_FILE = "design/routes.yaml"

# The job a case's verdict answers to under a governing
# door: the case is a prove case wherever it stands, and
# the cases job is where a door keeps its case work — the
# address the case skills state (add-prove-case and
# stand-up-prove-coverage stand at prove.cases). Stamped
# only where the joined door carries a job of this name,
# like every address this module derives.
CASE_JOB = "cases"


def routes_join(root: Path) -> dict[str, tuple[str, ...]]:
    """System slug → the doors whose ``systems:`` names it, in
    declaration order, from the tree's design/routes.yaml.
    Empty when the tree carries no readable routes, or no door
    declares a systems list."""
    data, problem = read_routes(tree_path(root, ROUTES_FILE))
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
    join states: the check's system (CHECK_SYSTEMS)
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


def routes_jobs_by_door(root: Path) -> dict[str, tuple[str, ...]]:
    """Door name → its job names, in declaration order, from
    the tree's design/routes.yaml — the map half the address
    is checked against. A door whose ``jobs:`` carries a
    shape the routes reader refuses (core's ``routes_jobs``
    names it) reads as carrying no jobs here: load-graph
    names that defect on its own surface, and a stamp is
    never asserted past a declaration this read cannot use.
    Empty when the tree carries no readable routes."""
    data, problem = read_routes(tree_path(root, ROUTES_FILE))
    if problem or not isinstance(data, dict):
        return {}
    doors = data.get("doors")
    if not isinstance(doors, dict):
        return {}
    out: dict[str, tuple[str, ...]] = {}
    for name, spec in doors.items():
        if not isinstance(spec, dict):
            continue
        jobs, _problem = routes_jobs(spec)
        if jobs:
            out[name] = tuple(jobs)
    return out


def _address(
    door: str, job: str | None, jobs: dict[str, tuple[str, ...]]
) -> str:
    """One stamp for one joined door: the whole ``door.job``
    where the door carries the named job, the door alone
    where it does not (or no job is named)."""
    if job is not None and job in jobs.get(door, ()):
        return f"{door}.{job}"
    return door


def check_addresses(
    join: dict[str, tuple[str, ...]],
    jobs: dict[str, tuple[str, ...]],
) -> dict[str, tuple[str, ...]]:
    """Check name → the address(es) its verdict carries:
    each joined door (``check_doors``) at the check's job
    (``ruleset.CHECK_JOBS``) where that door carries the
    job, the door alone where it does not. A check whose
    system the join does not govern is absent — no stamp,
    no guess, exactly as ``check_doors`` leaves it."""
    return {
        name: tuple(
            _address(door, CHECK_JOBS.get(name), jobs) for door in doors
        )
        for name, doors in check_doors(join).items()
    }


def case_addresses(
    case: Case,
    join: dict[str, tuple[str, ...]],
    jobs: dict[str, tuple[str, ...]],
) -> tuple[str, ...]:
    """The address(es) a case's verdict carries: each joined
    door (``case_doors``) at the cases job where that door
    carries one, the door alone where it does not."""
    return tuple(
        _address(door, CASE_JOB, jobs) for door in case_doors(case, join)
    )
