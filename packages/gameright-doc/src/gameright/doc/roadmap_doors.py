"""The derived door axis of ``gameright doc roadmap`` (#469 —
the door side of the adopted door/row triage).

The row axis (`roadmap_rows`) says where CODE work lives.
This axis covers the rest of the territory:

- **Door derivation** — an item whose cited issues touch no
  code files is doc/design-shaped: its area is a DOOR, one of
  the doors `design/routes.yaml` declares (one door per
  design doc, `prove load-graph`-checked). Like the row, the
  door is DERIVED from the cited issues' evidence, in the
  same two kinds, and every rendered line names which kind it
  carries:

  - **Measured** — a cited issue's closing PR amended a
    design doc: the door whose `file:` the PR diff names.
  - **Predicted** — no closing PR yet: the door named by the
    issue's derivation record, the exception line of the
    settled row grammar (`Row: none — door:<name>`).

  An item with neither code files nor a design doc carries
  the record's exception class instead (`Row: none —
  programme`, or the miss reason) — rendered as that named
  class, never as a guessed door.

- **The row→door join** — where an item derives a row, the
  render also names the row's nearest door(s): the reading
  packet its batch ingests. The join is DECLARED, not
  guessed from prose: a door in `design/routes.yaml` may
  carry a `systems:` list naming the code-map systems its
  doc governs, and a top-level `doorless_systems:` list
  records the deliberate no-door decision for the rows no
  door governs. The join is checked like the code-map once a
  tree declares it: a declaration naming a system the
  code-map does not declare is a problem, a row claimed by
  both a door and the doorless list is a problem, and a row
  with NO join decision is a problem wherever the join is
  consulted whole (`check`, once declared) and a loud
  refusal in a batch context (the batch packet). A tree
  that declares no join at all has simply not taken the
  decision yet: renders name that plainly instead of
  implying doors, and `check` holds its peace.

This module is the pure half — parsing the routes data,
door math, the join, its problem lines; the reads (the
routes file, the board, merged PRs) live in the roadmap
module, exactly as the row axis splits.
"""
from __future__ import annotations

from dataclasses import dataclass, field as dc_field

from . import codemap
from .roadmap_rows import MEASURED, PREDICTED, slugify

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


@dataclass
class IssueDoor:
    """One cited issue's door evidence: its measured door
    (from its closing PR's design-doc files, when one
    exists), its predicted door (from its derivation
    record's `door:` exception line), and the exception
    class its record names when it names no door at all
    (programme, or the miss reason)."""

    num: int
    measured_door: str | None = None
    measured_satellites: tuple[str, ...] = ()
    predicted: str | None = None
    exception: str = ""

    def effective(self) -> tuple[str | None, str]:
        """(door name, kind): measurement outranks the
        record, exactly as on the row axis. (None, "") when
        neither witness speaks."""
        if self.measured_door:
            return self.measured_door, MEASURED
        if self.predicted:
            return self.predicted, PREDICTED
        return None, ""


@dataclass
class ItemDoor:
    """One cited item's derived door: the name its cited
    issues' evidence elects (plurality of issues; measured
    weight, then name order, break ties — the row election's
    rule), the satellite doors the evidence also touches,
    the kinds the evidence came in, and the exception class
    the item carries when no door derives but a record
    names one (programme / miss reason) — the area an item
    renders when it has neither row nor door."""

    name: str | None = None
    satellites: tuple[str, ...] = ()
    kinds: tuple[str, ...] = ()
    exception: str = ""

    def kind_name(self) -> str:
        return "+".join(self.kinds)


def item_door(issues: list[IssueDoor]) -> ItemDoor:
    votes: dict[str, int] = {}
    weight: dict[str, int] = {}
    satellites: set[str] = set()
    kinds: list[str] = []
    exception = ""
    for issue in issues:
        name, kind = issue.effective()
        if name is not None:
            votes[name] = votes.get(name, 0) + 1
            if kind == MEASURED:
                weight[name] = weight.get(name, 0) + 1
            if kind not in kinds:
                kinds.append(kind)
            satellites.update(issue.measured_satellites)
        elif issue.exception and not exception:
            exception = issue.exception
    if not votes:
        return ItemDoor(exception=exception)
    ranked = sorted(
        votes.items(),
        key=lambda kv: (-kv[1], -weight.get(kv[0], 0), kv[0]),
    )
    primary = ranked[0][0]
    satellites.update(s for s in votes if s != primary)
    satellites.discard(primary)
    order = {MEASURED: 0, PREDICTED: 1}
    kinds.sort(key=lambda k: order.get(k, 9))
    return ItemDoor(
        name=primary, satellites=tuple(sorted(satellites)),
        kinds=tuple(kinds),
    )


@dataclass
class Join:
    """The declared row→door join: per code-map row slug, the
    doors that govern it (declaration order); the row slugs
    declared doorless; the row slugs with no join decision;
    whether the tree declares a join at all; and the
    declaration's problems (a named system the code-map does
    not declare, a row both governed and doorless)."""

    by_row: dict[str, tuple[str, ...]] = dc_field(default_factory=dict)
    doorless: frozenset[str] = frozenset()
    undecided: tuple[str, ...] = ()
    declared: bool = False
    problems: list[str] = dc_field(default_factory=list)

    def doors_for(self, slug: str | None) -> tuple[str, ...]:
        if not slug:
            return ()
        return self.by_row.get(slug, ())


def build_join(
    doors: list[Door],
    doorless: tuple[str, ...],
    rows: list[codemap.Row],
    declaration_problems: list[str] | None = None,
) -> Join:
    """The join the routes data declares, judged against the
    code-map's rows. Declared when any door carries a
    `systems:` list or the `doorless_systems:` key stands —
    an undeclared join is no join, and none of its rows are
    'undecided': the tree has not taken the decision yet."""
    join = Join()
    join.problems.extend(declaration_problems or [])
    declared = bool(doorless) or any(d.systems for d in doors)
    join.declared = declared
    valid = {slugify(r.system) for r in rows}
    by_row: dict[str, list[str]] = {}
    for door in doors:
        for system in door.systems:
            slug = slugify(system)
            if slug not in valid:
                join.problems.append(
                    f"door {door.name}'s `systems:` in "
                    "design/routes.yaml names "
                    f"{system!r}, which design/code-map.md does "
                    "not declare — correct the name, or add the "
                    "system to the map"
                )
                continue
            by_row.setdefault(slug, [])
            if door.name not in by_row[slug]:
                by_row[slug].append(door.name)
    doorless_slugs: set[str] = set()
    for system in doorless:
        slug = slugify(system)
        if slug not in valid:
            join.problems.append(
                "`doorless_systems:` in design/routes.yaml "
                f"names {system!r}, which design/code-map.md "
                "does not declare — correct the name, or add "
                "the system to the map"
            )
            continue
        doorless_slugs.add(slug)
    for slug in sorted(doorless_slugs & set(by_row)):
        join.problems.append(
            f"row {slug} is declared doorless in "
            "design/routes.yaml and governed by door(s) "
            f"{', '.join(by_row[slug])} — the two decisions "
            "contradict: keep one"
        )
    join.by_row = {slug: tuple(names) for slug, names in by_row.items()}
    join.doorless = frozenset(doorless_slugs)
    if declared:
        join.undecided = tuple(
            sorted(
                slug for slug in valid
                if slug not in by_row and slug not in doorless_slugs
            )
        )
    return join


def door_miss_lines(
    issue: IssueDoor, valid_doors: set[str]
) -> list[str]:
    """The derivation-miss lines one issue's door evidence
    earns: its record names a door design/routes.yaml does
    not declare. (A measured door comes from the routes
    file itself, so it cannot miss this way.) Plain words,
    naming the remedy."""
    if issue.predicted and issue.predicted not in valid_doors:
        return [
            f"issue #{issue.num}'s derivation record names "
            f"door {issue.predicted}, which design/routes.yaml "
            "does not declare — correct the record, or route "
            "the design doc through a door there"
        ]
    return []


def join_problem_lines(join: Join) -> list[str]:
    """The check lines a declared join earns: its declaration
    problems, plus one line per row with no join decision —
    a row added without a decision is exactly what the check
    exists to catch, so each names its remedy."""
    out = list(join.problems)
    for slug in join.undecided:
        out.append(
            f"row {slug} has no join decision: no door in "
            "design/routes.yaml declares it in `systems:`, "
            "and it is not declared in `doorless_systems:` — "
            "declare the governing door's `systems:`, or "
            "record the deliberate no-door decision"
        )
    return out
