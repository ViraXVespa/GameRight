"""The door resolution (issue #1229): a stated door resolves
against the carried map, or it does not ride the emission.

A worker's door is a door of the carried map —
``design/routes.yaml``, the map the rest of the system
resolves against — namely the door the work's address
resolves to. The field once carried a free-text substitute
(issue #1157's first form): the dispatch batch's own name,
stated by the dispatching desk in plain words and bound to
nothing in the map, so the page's groupings banded workers
under names no system declared. The re-derivation binds the
field to the map, in the form the system's other addresses
already take (the packet's door axis, prove's doorjoin):
what is stated is resolved against the declared doors, and
the record carries the resolved door or none.

The dispatcher states the door on the worker's lifecycle
emissions, in one of two forms: the door's name, or the
``door.job`` address the work was dispatched under. The
dispatch/finish wrapper — the producer that stands in the
work's tree — resolves the statement against the standing
tree's map (the nearest ``design/routes.yaml`` over the
working directory, or the tree ``--root`` names):

- the statement resolves → the record carries the door, in
  the map's own spelling; an address's job half is checked
  against the jobs the door declares and never asserted
  past them, and the field carries the door alone;
- the map stands and the statement resolves to nothing —
  a door it does not declare, a job the door does not
  carry, or a map that cannot be read — the emission is
  refused in plain words and nothing is written, as a
  phase outside the loop's four steps is refused;
- no map stands over the working directory → the
  statement cannot resolve: the emission lands carrying
  no door, and the wrapper's own lines state that the
  door was not carried and why — the absence is the
  record's, stated, not papered over.

The envelope guards the name's form only (plain words, a
single line, the cap): it holds no map and resolves
nothing, and carries the resolved door verbatim. Nothing
here infers a door from silence, an issue, or a label —
an emission that states none carries none.
"""

from __future__ import annotations

from pathlib import Path

from gameright.core.found import read_routes, routes_jobs
from gameright.core.doclayout import tree_path

ROUTES_FILE = "design/routes.yaml"


def map_root_from(start: Path) -> Path | None:
    """The nearest ancestor of ``start`` (itself included)
    carrying ``design/routes.yaml``, or None where no
    ancestor does — the map the standing tree carries, in
    the marker walk's form, keyed on the map itself."""
    for parent in (start, *start.parents):
        if (parent / ROUTES_FILE).is_file():
            return parent
    return None


def declared_doors(root: Path) -> tuple[dict[str, dict] | None, str]:
    """(doors, problem) for the tree's carried map: doors
    maps each declared door's name to the jobs mapping it
    declares (an empty mapping where the door states its
    work whole). (None, "") when the tree carries no routes
    file at all — no map stands, a different state from a
    map that stands and cannot be read: that returns
    (None, problem), the problem in plain words."""
    routes_path = tree_path(root, ROUTES_FILE)
    if not routes_path.is_file():
        return None, ""
    data, problem = read_routes(routes_path)
    if problem:
        return None, problem
    if not isinstance(data, dict) or not isinstance(data.get("doors"), dict):
        return None, "design/routes.yaml declares no doors mapping"
    doors: dict[str, dict] = {}
    for name, spec in data["doors"].items():
        jobs, jobs_problem = routes_jobs(spec)
        if jobs_problem:
            return None, f"the {name} door's jobs stand outside the form: {jobs_problem}"
        doors[str(name)] = jobs
    return doors, ""


def resolve_door(stated: str, doors: dict[str, dict]) -> tuple[str, str]:
    """(door, refusal) for a stated door against the
    declared doors: a statement that resolves returns
    (door, ""); one that does not returns ("", refusal),
    the refusal in plain words naming what the map
    declares instead. The stated form is a door's
    name or a ``door.job`` address; the field carries the
    door the address resolves to."""
    name, dot, job = stated.partition(".")
    name = name.strip()
    job = job.strip()
    if name not in doors:
        return "", (
            f"the carried map declares no door named {name!r} — its doors are "
            f"{', '.join(sorted(doors))}; state one of them, or state none"
        )
    if dot:
        jobs = doors[name]
        if job not in jobs:
            if jobs:
                return "", (
                    f"the {name} door declares no job named {job!r} — its jobs are "
                    f"{', '.join(sorted(jobs))}; an address resolves only where "
                    "the map states it"
                )
            return "", (
                f"the {name} door declares no jobs — it states its work whole; "
                "state the door alone, or state none"
            )
    return name, ""


def resolve_stated_door(stated: str, root_arg: str = "") -> tuple[str, str, str]:
    """(door, refusal, note) for one stated door at the
    wrapper: the resolution the definition states, in its
    three outcomes — the resolved door with the map it
    resolved against named in the note; a refusal, where a
    map stands and the statement resolves to nothing; or
    no door with the note stating why none is carried,
    where no map stands to resolve against."""
    if root_arg:
        root = Path(root_arg).expanduser().resolve()
    else:
        root = map_root_from(Path.cwd().resolve())
    if root is None:
        return "", "", (
            f"the stated door {stated!r} is not carried: no {ROUTES_FILE} "
            "stands over the working directory to resolve it against — "
            "the emission carries no door"
        )
    doors, problem = declared_doors(root)
    if doors is None and not problem:
        return "", "", (
            f"the stated door {stated!r} is not carried: the tree at {root} "
            f"carries no {ROUTES_FILE} to resolve it against — "
            "the emission carries no door"
        )
    if problem:
        return "", (
            f"the stated door {stated!r} cannot resolve: {problem} — the map "
            "stands but cannot be read, and no door is carried on a guess"
        ), ""
    door, refusal = resolve_door(stated, doors)
    if refusal:
        return "", refusal, ""
    return door, "", f"door {door}: resolved against {tree_path(root, ROUTES_FILE)}"
