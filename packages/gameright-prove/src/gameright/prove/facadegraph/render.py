"""The served forms of the facade graph's read (issue #2717).

The graph's computation is one walk — the units form from the
whole tree before any one can be read — so the forms differ
only in what they serve, never in what was computed. Under the
Author's output principle the default output is the verdict:
the summary. Detail rides the failure (the dead set, named in
the summary itself) or the flag (the whole graph behind
``--all``; one unit's whole read behind a scoped name).

- **summary** (the default): the header counts line, one
  shape-totals line, and — when the verdict fails — the dead
  set named in one line and the standing closing line. The
  per-unit DEAD detail (each unit's line count) stands in the
  whole and scoped forms; a summary carrying one line per
  dead unit prices over the stdout budget's line count on
  exactly the trees where the failure matters, and the served
  excerpt would omit the middle of the set.
- **scoped** (a unit named): the header counts line, a line
  naming the scoped unit, that unit's own lines exactly as the
  whole form renders them, and one NEIGHBOUR line per
  adjoining unit with its verdict — one change's neighbourhood
  read whole.
- **whole** (``--all``): every unit's lines, in the standing
  order — the population read (the weekly consolidation act's
  finding leg reads the graph in this form).
"""

from __future__ import annotations

#: The standing closing line of a read with dead units standing,
#: in every form that carries it.
CLOSING = (
    "facade-graph: dead unit(s) stand — a trim acts on "
    "unit verdicts, and a unit nothing reaches is the "
    "residue the fragment read could not name."
)


def whole_lines(
    header: str,
    units: list,
    unit_lines: dict[str, list[str]],
    dead: list[str],
) -> list[str]:
    """The whole graph: the header, then each unit's lines in
    the standing (door-seating) order."""
    lines = [header]
    for door, _members in units:
        lines.extend(unit_lines[door])
    if dead:
        lines.append(CLOSING)
    return lines


def summary_lines(
    header: str,
    duplicated: int,
    parallel: int,
    dead: list[str],
) -> list[str]:
    """The verdict form: counts, the shape totals, and the
    dead set named in one line when any stand."""
    lines = [
        header,
        "facade-graph: shape totals — "
        f"{duplicated} duplicated line(s) in repeated blocks "
        f"inside units; {parallel} line(s) beyond the first "
        "implementation in parallel families (the per-unit "
        "shape read stands behind --all, or in a scoped read "
        "naming the unit)",
    ]
    if dead:
        lines.append(
            f"facade-graph: dead unit(s) ({len(dead)}): "
            + ", ".join(dead)
        )
        lines.append(CLOSING)
    return lines


def scoped_lines(
    header: str,
    named: str,
    door: str,
    own_lines: list[str],
    neighbours: list[tuple[str, str, str]],
    unit_dead: bool,
) -> list[str]:
    """One unit read whole: the header, the scoped unit's own
    lines, and its adjoining units' verdicts.

    ``neighbours`` carries (name, verdict, relation) triples in
    name order; relation is ``importer`` (the neighbour's
    members import this unit's), ``importee`` (this unit
    reaches the neighbour's — by an import edge or a string
    edge alike), or ``importer+importee``.
    """
    scope_line = f"facade-graph: scoped read — unit {door}"
    if named != door:
        scope_line += f" (named by its member {named})"
    lines = [header, scope_line]
    lines.extend(own_lines)
    for name, verdict, relation in neighbours:
        lines.append(
            f"NEIGHBOUR\t{door}\t{name}\tverdict={verdict}"
            f"\trelation={relation}"
        )
    if unit_dead:
        lines.append(CLOSING)
    return lines


def miss_lines(header: str, named: str, unit_count: int) -> list[str]:
    """A scoped name nothing matches: the miss stated, the
    tree's counts standing beside it, nothing else served."""
    return [
        header,
        f"facade-graph: no unit or module named '{named}' "
        f"stands under the tree's code roots — {unit_count} "
        "unit(s) stand; name a unit's door or one of its "
        "member modules.",
    ]


def neighbour_rows(
    door: str,
    importers_of: set[str],
    importees_of: set[str],
    verdicts: dict[str, str],
) -> list[tuple[str, str, str]]:
    """A unit's adjoining units as (name, verdict, relation)
    triples in name order."""
    rows = []
    for name in sorted(importers_of | importees_of):
        if name == door:
            continue
        if name in importers_of and name in importees_of:
            relation = "importer+importee"
        elif name in importers_of:
            relation = "importer"
        else:
            relation = "importee"
        rows.append((name, verdicts[name], relation))
    return rows


def serve_form(
    *,
    header: str,
    units: list,
    unit_head: dict[str, list[str]],
    unit_detail: dict[str, list[str]],
    dead: list[str],
    duplicated: int,
    parallel: int,
    verdicts: dict[str, str],
    unit_external: dict[str, set[str]],
    out_edges: dict[str, set[str]],
    unit_of: dict[str, str],
    unit: str | None,
    show_all: bool,
) -> tuple[list[str], str, dict]:
    """(lines, status, extra fields) for the read's served form.

    The scoped form's verdict is its own unit's: a dead named
    unit fails it, and the tree's other dead units are the
    summary's and the whole form's read (their count stands in
    the scoped read's header). The whole and summary forms fail
    on any dead unit, as the check has always failed.
    """
    if unit is not None:
        if unit not in unit_of:
            return (
                miss_lines(header, unit, len(units)),
                "FAIL",
                {"error": "unit-not-found", "unit": unit},
            )
        door = unit_of[unit]
        neighbours = neighbour_rows(
            door,
            unit_external[door],
            out_edges.get(door, set()),
            verdicts,
        )
        extra = {
            "unit": door,
            "unit_verdict": verdicts[door],
            "neighbours": len(neighbours),
        }
        lines = scoped_lines(
            header,
            unit,
            door,
            unit_head[door] + unit_detail[door],
            neighbours,
            verdicts[door] == "dead",
        )
        return lines, "FAIL" if verdicts[door] == "dead" else "PASS", extra
    if show_all:
        composed = {
            door: unit_head[door] + unit_detail[door] for door, _m in units
        }
        return (
            whole_lines(header, units, composed, dead),
            "FAIL" if dead else "PASS",
            {},
        )
    return (
        summary_lines(header, duplicated, parallel, dead),
        "FAIL" if dead else "PASS",
        {},
    )
