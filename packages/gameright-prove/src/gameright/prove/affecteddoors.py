"""affecteddoors — the door/job keying of affected-test selection (issue #1563).

The import graph (``affectedmap``) says which tests reach a
changed module; it cannot key the rest of a change set — the
baseline a growth declaration banks, the rules a door's checks
read, the data files a suite consumes. Those files stood
unmapped, and the safe default made every change carrying one
select the whole suite, so the partial PR run never spared
anything.

The keying here is the tree's own door system, read from
``design/routes.yaml`` the way ``doorjoin`` reads it for the
verdict stamps — gameright-prove carries no gameright-doc
dependency, and an address is checked against the map at the
read, never asserted past it:

- **A suite's key** is the door(s) the routes map joins to
  the suite's system (a door's ``systems:`` list), derived,
  never hand-listed — or the declaration's own ``suites:``
  entry where the tree states one, each address judged
  against the map (the door must stand in it, and a
  ``door.job`` address must name a job the door carries).
  The root suite keys to no door: the map declares it
  doorless, a verdict on the whole tree.
- **A changed path's key** is the declaration's ``paths:``
  patterns first, then the standing joins: a path under a
  package keys to that package's doors, a path under a test
  root to that suite's doors, a door's own doc files to
  their door (a job's doc to its ``door.job``).
- **A file standing in a doorless suite keys to that
  suite itself** (issue #2007): the root suite's own files
  — a test the change removes, a fixture the suite reads —
  name no door, the map declaring the suite doorless, but
  they are not unmapped: their home suite is their judge,
  and the longest root containing the path is the home the
  derivation reads.
- **The fallback is the safe default, unchanged:** a file no
  door keys, standing in no doorless suite, and no test
  reaches still selects the whole suite. The keying narrows
  the changes the map can judge; it never talks the
  derivation out of a change it cannot.

Selection stays the import graph's where the graph speaks
(a changed module selects the tests that reach it). The
keying answers where the graph is silent — a file no test
imports — with the suites of the doors it keys to, so the
verdict for unimported code and non-code alike is its
door's suite, not the corpus.

Two of the declaration's own statements stand beside the
graph, each a statement about a change class rather than a
fallback for silence (in ``affected/select``): the
``paths:`` entries a tree declares (``declared_path_addresses``
here — the composed registry's defining surfaces are
reached by their own package's tests and judged whole by
suites no import edge reaches, issue #2189), and the
``readers:`` entries that name a data file's reader tests
outright (issue #2092), which no door form can express.
The standing joins — door docs, package doors, suite
doors — stay behind the graph, here alone.
"""
from __future__ import annotations

import tomllib
from pathlib import Path

from gameright.core.found import read_routes, routes_jobs

from .affectedmap import _match
from .cases import _slugify
from .doorjoin import ROUTES_FILE, routes_join


def door_universe(root: Path) -> tuple[dict[str, tuple[str, ...]], dict[str, str]]:
    """(door → its job names, problem) from the tree's routes.

    The jobs read is core's ``routes_jobs`` discipline, the
    same one ``doorjoin.routes_jobs_by_door`` applies: a door
    whose ``jobs:`` carries a refused shape reads as carrying
    no jobs, and load-graph names that defect on its own
    surface. A routes file that cannot be read is the
    problem the reader names — keying asserted past an
    unreadable map would be a guess."""
    data, problem = read_routes(root / ROUTES_FILE)
    if problem or not isinstance(data, dict):
        return {}, problem or f"{ROUTES_FILE} could not be read."
    doors = data.get("doors")
    if not isinstance(doors, dict):
        return {}, ""
    out: dict[str, tuple[str, ...]] = {}
    for name, spec in doors.items():
        if not isinstance(spec, dict):
            continue
        jobs, _shape_problem = routes_jobs(spec)
        out[str(name)] = tuple(jobs)
    return out, ""


def check_addresses(
    addresses: tuple[str, ...], universe: dict[str, tuple[str, ...]]
) -> str:
    """'' when every address stands in the map, else the
    problem in plain words: an address names a door the map
    does not carry, or a job its door does not carry. The
    declaration is judged against the map, never past it."""
    for address in addresses:
        door, dot, job = address.partition(".")
        if door not in universe:
            return f"the address {address!r} names door {door!r}, which {ROUTES_FILE} does not carry"
        if dot and job not in universe[door]:
            return (
                f"the address {address!r} names job {job!r}, which door "
                f"{door!r} does not carry in {ROUTES_FILE}"
            )
    return ""


def _package_system(root: Path, pkg_dir: Path) -> str:
    """A package directory's system slug: its distribution
    name from its own pyproject, slugified the way the code
    map's names are (``cases._slugify``), the directory's own
    name as the fallback when no declaration can be read."""
    py = pkg_dir / "pyproject.toml"
    if py.is_file():
        try:
            data = tomllib.loads(py.read_text(encoding="utf-8"))
            name = data.get("project", {}).get("name")
            if isinstance(name, str) and name.strip():
                return _slugify(name)
        except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError):
            pass
    return _slugify(pkg_dir.name)


def package_doors(root: Path) -> dict[str, tuple[str, ...]]:
    """Package directory name → the doors the routes map
    joins to its system. A package no door governs is absent:
    its suite is unkeyed, and the selection names that where
    it reports the keying."""
    join = routes_join(root)
    out: dict[str, tuple[str, ...]] = {}
    packages = root / "packages"
    if not packages.is_dir():
        return out
    for pkg_dir in sorted(packages.iterdir()):
        if not pkg_dir.is_dir():
            continue
        doors = join.get(_package_system(root, pkg_dir))
        if doors:
            out[pkg_dir.name] = doors
    return out


def suite_keying(
    root: Path,
    test_roots: list[str],
    declared: dict[str, tuple[str, ...]],
) -> tuple[dict[str, tuple[str, ...]], list[str]]:
    """(suite → its door addresses, unkeyed suites): each
    test root's key, derived from the routes join through
    its package, or the declaration's stated key where the
    declaration speaks for that suite. A suite whose key is
    empty — the root suite the map declares doorless, a
    package no door governs, a root in neither shape — is
    unkeyed and named in the second list, so the keying's
    gaps stand on the selection's face."""
    by_package = package_doors(root)
    keying: dict[str, tuple[str, ...]] = {}
    unkeyed: list[str] = []
    for troot in test_roots:
        if troot in declared:
            keying[troot] = declared[troot]
            continue
        parts = Path(troot).parts
        doors: tuple[str, ...] = ()
        if len(parts) == 3 and parts[0] == "packages" and parts[2] == "tests":
            doors = by_package.get(parts[1], ())
        keying[troot] = doors
        if not doors:
            unkeyed.append(troot)
    return keying, unkeyed


def _door_doc_addresses(root: Path) -> dict[str, tuple[str, ...]]:
    """Doc path → its addresses: a door's own manual keys to
    its door; a job's doc keys to its ``door.job``. Read from
    the routes the same way the universe is — a routes file
    that cannot be read keys no docs."""
    data, problem = read_routes(root / ROUTES_FILE)
    if problem or not isinstance(data, dict):
        return {}
    doors = data.get("doors")
    if not isinstance(doors, dict):
        return {}
    out: dict[str, tuple[str, ...]] = {}
    for name, spec in doors.items():
        if not isinstance(spec, dict):
            continue
        own = spec.get("file")
        if isinstance(own, str) and own:
            out.setdefault(own, (str(name),))
        jobs, _shape_problem = routes_jobs(spec)
        for job, doc in jobs.items():
            if isinstance(doc, str) and doc:
                out.setdefault(doc, (f"{name}.{job}",))
    return out


def declared_path_addresses(
    path_keys: dict[str, tuple[str, ...]], rel: str
) -> tuple[str, ...]:
    """The addresses the declaration's own ``paths:`` entries
    key a changed path to — the declared leg of
    ``path_addresses``, standing on its own. The selection
    consults it beside the import graph (issue #2189): a
    declared entry is the tree's statement about a change
    class, not a fallback for the graph's silence, so it
    holds where the graph also speaks — the composed
    registry's defining surfaces are the standing case,
    reached by their own package's tests and judged whole
    by suites no import edge reaches. The standing joins
    (door docs, package doors, suite doors) stay behind the
    graph, in ``path_addresses`` alone."""
    found: list[str] = []
    for pattern, addresses in path_keys.items():
        if _match(rel, pattern) or rel == pattern:
            for address in addresses:
                if address not in found:
                    found.append(address)
    return tuple(found)


def path_addresses(
    root: Path,
    rel: str,
    *,
    path_keys: dict[str, tuple[str, ...]],
    keying: dict[str, tuple[str, ...]],
    by_package: dict[str, tuple[str, ...]],
    doc_addresses: dict[str, tuple[str, ...]] | None = None,
) -> tuple[str, ...]:
    """The addresses a changed path keys to, in the keying's
    order: the declaration's ``paths:`` patterns, the door
    docs, its package's doors, its suite's doors. Empty when
    no door keys it — the caller keeps the safe default for
    exactly those files."""
    found: list[str] = list(declared_path_addresses(path_keys, rel))
    if doc_addresses is None:
        doc_addresses = _door_doc_addresses(root)
    for address in doc_addresses.get(rel, ()):
        if address not in found:
            found.append(address)
    parts = Path(rel).parts
    if len(parts) >= 2 and parts[0] == "packages":
        for door in by_package.get(parts[1], ()):
            if door not in found:
                found.append(door)
    for troot, addresses in keying.items():
        if rel == troot or rel.startswith(troot + "/"):
            for address in addresses:
                if address not in found:
                    found.append(address)
            break
    return tuple(found)


def doors_of(addresses: tuple[str, ...]) -> tuple[str, ...]:
    """The doors a set of addresses names, in order: a
    ``door.job`` address keys its door's suites, the job
    grain being the report's, not the suite's — a suite is a
    door-grained unit, and the precision figure (affectedrun)
    is where the grain's cost is measured, in the open."""
    out: list[str] = []
    for address in addresses:
        door = address.partition(".")[0]
        if door not in out:
            out.append(door)
    return tuple(out)
