from __future__ import annotations
from dataclasses import dataclass, field as dc_field
from .. import codemap
from ..roadmap_rows import MEASURED, PREDICTED, slugify
from .doors import Door, ExternalSystem


@dataclass
class Join:
    """The declared row→door join: per code-map row slug, the
    doors that govern it (declaration order); the row slugs
    declared doorless; the row slugs with no join decision;
    whether the tree declares a join at all; the coupled
    systems' joins (per external slug, the doors that govern
    it, and the tree whose code map carries its row); and
    the declaration's problems (a named system the code-map
    does not declare and no `external_systems:` entry
    covers, a row both governed and doorless)."""

    by_row: dict[str, tuple[str, ...]] = dc_field(default_factory=dict)
    doorless: frozenset[str] = frozenset()
    undecided: tuple[str, ...] = ()
    declared: bool = False
    problems: list[str] = dc_field(default_factory=list)
    external: dict[str, tuple[str, ...]] = dc_field(default_factory=dict)
    external_trees: dict[str, str] = dc_field(default_factory=dict)

    def doors_for(self, slug: str | None) -> tuple[str, ...]:
        if not slug:
            return ()
        return self.by_row.get(slug, ())

    def external_doors_for(self, slug: str | None) -> tuple[str, ...]:
        if not slug:
            return ()
        return self.external.get(slug, ())


def build_join(
    doors: list[Door],
    doorless: tuple[str, ...],
    rows: list[codemap.Row],
    declaration_problems: list[str] | None = None,
    external: tuple[ExternalSystem, ...] = (),
) -> Join:
    """The join the routes data declares, judged against the
    code-map's rows. Declared when any door carries a
    `systems:` list or the `doorless_systems:` key stands —
    an undeclared join is no join, and none of its rows are
    'undecided': the tree has not taken the decision yet.
    A door's system the code-map does not declare is
    honoured when `external_systems:` declares it (issue
    #1376): the join records it as an external join, naming
    the tree whose map carries the row."""
    join = Join()
    join.problems.extend(declaration_problems or [])
    declared = bool(doorless) or any(d.systems for d in doors)
    join.declared = declared
    valid = {slugify(r.system) for r in rows}
    external_by_slug = {slugify(e.system): e for e in external}
    join.external_trees = {
        slug: e.tree for slug, e in external_by_slug.items()
    }
    by_row: dict[str, list[str]] = {}
    external_rows: dict[str, list[str]] = {}
    for door in doors:
        for system in door.systems:
            slug = slugify(system)
            if slug in valid:
                by_row.setdefault(slug, [])
                if door.name not in by_row[slug]:
                    by_row[slug].append(door.name)
            elif slug in external_by_slug:
                external_rows.setdefault(slug, [])
                if door.name not in external_rows[slug]:
                    external_rows[slug].append(door.name)
            else:
                join.problems.append(
                    f"door {door.name}'s `systems:` in "
                    "design/routes.yaml names "
                    f"{system!r}, which design/code-map.md does "
                    "not declare — correct the name, add the "
                    "system to the map, or declare it in "
                    "`external_systems:` with the tree whose "
                    "code map carries its row"
                )
                continue
    join.external = {
        slug: tuple(names) for slug, names in external_rows.items()
    }
    for slug in sorted(set(external_by_slug) & valid):
        join.problems.append(
            f"system {external_by_slug[slug].system!r} is "
            "declared in `external_systems:` (tree "
            f"{external_by_slug[slug].tree!r}) and stands in "
            "this tree's own design/code-map.md — the two "
            "declarations contradict: keep one"
        )
    doorless_slugs: set[str] = set()
    for system in doorless:
        slug = slugify(system)
        if slug not in valid:
            if slug in external_by_slug:
                join.problems.append(
                    "`doorless_systems:` in design/routes.yaml "
                    f"names {system!r}, declared in "
                    "`external_systems:` as a row of tree "
                    f"{external_by_slug[slug].tree!r} — the "
                    "doorless list records this tree's own "
                    "rows; a coupled system's row needs no "
                    "doorless decision here"
                )
            else:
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
