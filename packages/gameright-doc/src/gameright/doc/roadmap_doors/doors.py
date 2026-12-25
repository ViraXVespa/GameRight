from __future__ import annotations
from dataclasses import dataclass, field as dc_field
from ..roadmap_rows import MEASURED, PREDICTED, slugify


DOOR_PREFIX = "door:"


@dataclass
class Door:
    """One door of design/routes.yaml: its name, the design
    doc it routes (`file:`), when it is read (`read_when:`),
    and the code-map systems its doc governs, as declared in
    its `systems:` list (system names or slugs, as written —
    the join slugifies before comparing)."""

    name: str
    file: str = ""
    read_when: str = ""
    systems: tuple[str, ...] = ()


def parse_doors(data: dict | None) -> tuple[list[Door], list[str]]:
    """(doors, declaration problems) from parsed routes data
    (core's `read_routes` output). Doors stand in file order.
    A `systems:` that is not a list of names is a declaration
    problem in plain words — the join never guesses past a
    shape it cannot read."""
    doors: list[Door] = []
    problems: list[str] = []
    if not isinstance(data, dict):
        return doors, problems
    raw = data.get("doors")
    if not isinstance(raw, dict):
        return doors, problems
    for name, spec in raw.items():
        if not isinstance(spec, dict):
            continue
        systems: tuple[str, ...] = ()
        if "systems" in spec:
            declared = spec["systems"]
            if isinstance(declared, list) and all(
                isinstance(s, str) and s.strip() for s in declared
            ):
                systems = tuple(s.strip() for s in declared)
            elif isinstance(declared, str) and declared.strip():
                systems = (declared.strip(),)
            else:
                problems.append(
                    f"door {name}'s `systems:` in design/routes.yaml "
                    "is not a list of system names — declare the "
                    "code-map systems the door governs as a list, "
                    "or drop the key"
                )
        doors.append(
            Door(
                name=str(name),
                file=str(spec.get("file") or ""),
                read_when=str(spec.get("read_when") or ""),
                systems=systems,
            )
        )
    return doors, problems


def parse_doorless(data: dict | None) -> tuple[tuple[str, ...], list[str]]:
    """(doorless system names, declaration problems) from the
    routes data's top-level `doorless_systems:` list — the
    recorded deliberate no-door decisions."""
    if not isinstance(data, dict) or "doorless_systems" not in data:
        return (), []
    declared = data["doorless_systems"]
    if isinstance(declared, list) and all(
        isinstance(s, str) and s.strip() for s in declared
    ):
        return tuple(s.strip() for s in declared), []
    if isinstance(declared, str) and declared.strip():
        return (declared.strip(),), []
    return (), [
        "`doorless_systems:` in design/routes.yaml is not a "
        "list of system names — declare the rows no door "
        "governs as a list, or drop the key"
    ]


@dataclass
class ExternalSystem:
    """One coupled system's row, declared in routes data's
    top-level `external_systems:`: the system's name as
    written, and the tree whose code map carries its row.
    The declaration is the data the join judge reads — a
    tree states as data what it could otherwise only state
    in prose on the routes file's face (issue #1376)."""

    system: str
    tree: str = ""


def parse_external(
    data: dict | None,
) -> tuple[tuple[ExternalSystem, ...], list[str]]:
    """(external systems, declaration problems) from the
    routes data's top-level `external_systems:` declaration.
    Two written forms stand: a mapping of system name to
    the tree whose code map carries its row
    (`gameright-prove: GameRight`), or a list of mappings
    each carrying `system:` and `tree:`. An entry naming
    no tree, a system declared twice, or any other shape
    is a declaration problem in plain words — the join
    never guesses past a shape it cannot read."""
    if not isinstance(data, dict) or "external_systems" not in data:
        return (), []
    declared = data["external_systems"]
    pairs: list[tuple[object, object]] = []
    if isinstance(declared, dict):
        pairs = list(declared.items())
    elif isinstance(declared, list):
        for item in declared:
            if isinstance(item, dict):
                pairs.append((item.get("system"), item.get("tree")))
            else:
                pairs.append((item, None))
    else:
        return (), [
            "`external_systems:` in design/routes.yaml is not "
            "a mapping of system names to the tree whose code "
            "map carries each row, nor a list of `system:` / "
            "`tree:` entries — declare each coupled system "
            "with the tree that carries its row, or drop the key"
        ]
    out: list[ExternalSystem] = []
    problems: list[str] = []
    seen: dict[str, str] = {}
    for system, tree in pairs:
        if not (isinstance(system, str) and system.strip()):
            problems.append(
                "`external_systems:` in design/routes.yaml "
                f"carries an entry naming no system: {system!r} "
                "— name the coupled system, with the tree "
                "whose code map carries its row"
            )
            continue
        name = system.strip()
        if not (isinstance(tree, str) and tree.strip()):
            problems.append(
                "`external_systems:` in design/routes.yaml "
                f"declares {name!r} with no tree — name the "
                "tree whose code map carries its row"
            )
            continue
        slug = slugify(name)
        if slug in seen:
            problems.append(
                "`external_systems:` in design/routes.yaml "
                f"declares {name!r} twice (trees {seen[slug]!r} "
                f"and {tree.strip()!r}) — a coupled system's "
                "row stands in one tree's map: keep one entry"
            )
            continue
        seen[slug] = tree.strip()
        out.append(ExternalSystem(system=name, tree=tree.strip()))
    return tuple(out), problems


def predicted_door(reason: str) -> str | None:
    """The door a derivation record's exception line names:
    `door:<name>` is the doc/design-shaped class; any other
    reason (programme, a miss reason) is an exception class,
    not a door."""
    if reason.startswith(DOOR_PREFIX) and len(reason) > len(DOOR_PREFIX):
        return reason[len(DOOR_PREFIX):]
    return None


def measured_door(
    files: list[str], doors: list[Door]
) -> tuple[str | None, tuple[str, ...]]:
    """(primary door, satellite doors) for one closing PR's
    file list: the doors whose design doc the diff amended.
    A door routes exactly one doc, so there is no majority to
    take — the primary is the first door by name (stable),
    the rest are satellites. (None, ()) when the diff amended
    no door's doc."""
    touched = sorted({d.name for d in doors if d.file and d.file in files})
    if not touched:
        return None, ()
    return touched[0], tuple(touched[1:])
