from __future__ import annotations
from dataclasses import dataclass, field as dc_field
from ..roadmap_rows import MEASURED, PREDICTED, slugify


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
