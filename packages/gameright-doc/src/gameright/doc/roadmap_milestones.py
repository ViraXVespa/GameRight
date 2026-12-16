"""The native-milestone layer of ``gameright doc roadmap`` (#836).

A roadmap's groups — milestones in milestone mode, pillars in
pillar mode — are the units its issues tie to, but until this
layer the tie lived only inside the source: GitHub's native
Milestone field, the board's own grouping surface, carried
nothing, so no issue could be assigned to, filtered by, or
progress-tracked against the group it belongs to. (The label
simulation two consumer boards run — ``milestone:Mxx`` labels
with zero native milestones — is what a repo does when the
harness ships no capability; this layer is the capability.)

The field's discipline mirrors the roadmap itself: **the
roadmap of record is the source, the GitHub milestones are
its board surface** — derived from it, never a second truth
to hand-edit. Concretely:

- One GitHub milestone per declared group, titled by the one
  derived form ``<group id>: <group title>`` — the id rides
  in the title so the tie stays programmatic, the same reason
  the group labels carry it. A milestone created by the
  adoption carries a description naming this derivation, so a
  reader on the board can tell it is derived, and from what.
- An issue's milestone is the one its roadmap tie names: the
  item that cites it in its ``issue:`` field, and that item's
  group. The assignment is judged over OPEN issues — a closed
  issue's milestone is its history, not a live disagreement.
- Drift is the three disagreements the field can fall into:
  a roadmap group with no GitHub counterpart, a GitHub
  milestone no roadmap group names, and an open issue whose
  assignment differs from its tie (an assignment with no tie
  at all counts: the field claims a grouping the roadmap
  never made). The drift read (``issues``) names all three;
  the adoption act (``milestones``) settles the ones the
  roadmap's own authority settles — creating, renaming and
  assigning — and names the rest for a human, the way sync
  names its conflicts. It never deletes a milestone and never
  clears an assignment: those are a human's calls on the
  board, not the derivation's.

This module is the pure half: given the roadmap's groups,
the board's milestones and the issue records, it computes
the expected field and the plan. It does no I/O and imports
nothing from the roadmap module, so the rules can be tested —
and read — on their own, the way the label layer is.
"""
from __future__ import annotations

from dataclasses import dataclass, field as dc_field

# The description a created or renamed milestone carries:
# the stamp that says the field is derived, and from what.
DESCRIPTION = (
    "Derived from design/roadmap.yaml by `gameright doc roadmap "
    "milestones`; the roadmap is the source of truth — do not "
    "rename by hand."
)


def expected_title(group_id: str, group_title: str) -> str:
    """The one derived title of a group's GitHub milestone:
    the group id, then its title — ``P4: The completion
    programme``, ``M1: Core harness``."""
    return f"{group_id}: {group_title}"


@dataclass
class BoardMilestone:
    """One GitHub milestone as the layer reads it: its number
    (the board's own handle, needed to rename or assign), its
    title and its state."""

    number: int
    title: str
    state: str = ""


@dataclass
class Plan:
    """The adoption plan over one board read: the acts the
    roadmap's authority settles (creates, renames, assigns)
    and the findings it only names. ``counterparts`` maps a
    group id to its GitHub milestone's number where the
    milestone already stands in the derived form — the act's
    assignment step resolves the rest after its creates and
    renames land."""

    creates: list[tuple[str, str]] = dc_field(default_factory=list)
    renames: list[tuple[int, str, str]] = dc_field(default_factory=list)
    assigns: list[tuple[int, str, str]] = dc_field(default_factory=list)
    findings: list[str] = dc_field(default_factory=list)
    counterparts: dict[str, int] = dc_field(default_factory=dict)

    @property
    def acts(self) -> int:
        return len(self.creates) + len(self.renames) + len(self.assigns)


def _claims_group(title: str, group_id: str) -> bool:
    """Whether a GitHub milestone's title claims a group: the
    derived form's own prefix — the group id followed by the
    separator — or the bare id. (``P11: X`` does not claim
    ``P1``: the separator must follow the whole id.)"""
    return title == group_id or title.startswith(f"{group_id}: ")


def plan(
    groups: list[tuple[str, str]],
    noun: str,
    board: list[BoardMilestone],
    claims: dict[int, tuple[str, str]],
    issues: dict[int, dict],
) -> Plan:
    """The plan over one board read. ``groups`` is the
    roadmap's (id, title) pairs in source order; ``claims``
    maps an issue number to (item id, group id) for every
    issue an item's ``issue:`` field cites (group id ``""``
    for a holding-pen item); ``issues`` maps an issue number
    to its board record (``state``, ``milestone`` — the
    assigned milestone's title, ``""`` when unassigned)."""
    out = Plan()
    by_title: dict[str, BoardMilestone] = {}
    for ms in board:
        by_title.setdefault(ms.title, ms)
    claimed_by: dict[int, str] = {}
    for gid, gtitle in groups:
        want = expected_title(gid, gtitle)
        exact = by_title.get(want)
        if exact is not None:
            out.counterparts[gid] = exact.number
            claimed_by[exact.number] = gid
            continue
        candidates = [
            ms for ms in board
            if ms.number not in claimed_by and _claims_group(ms.title, gid)
        ]
        if len(candidates) == 1:
            ms = candidates[0]
            out.renames.append((ms.number, ms.title, want))
            claimed_by[ms.number] = gid
        elif len(candidates) > 1:
            names = ", ".join(
                f"#{ms.number} ({ms.title})" for ms in candidates
            )
            out.findings.append(
                f"GitHub milestones {names} all claim roadmap {noun} "
                f"{gid} — rename all but one into another shape on "
                "GitHub, so the one that tracks the group can take "
                f"the derived title {want!r}"
            )
        else:
            out.creates.append((gid, want))
    for ms in board:
        if ms.number in claimed_by:
            continue
        out.findings.append(
            f"GitHub milestone #{ms.number} ({ms.title}) is named by "
            f"no roadmap {noun} — rename it into the derived form of "
            f"the {noun} it tracks, or delete it on GitHub; the "
            "roadmap is the source"
        )
    titles = dict(groups)
    for num in sorted(issues):
        rec = issues[num]
        if rec.get("state") == "CLOSED":
            continue
        assigned = str(rec.get("milestone") or "")
        claim = claims.get(num)
        if claim is not None and claim[1] and claim[1] in titles:
            _item_id, gid = claim
            want = expected_title(gid, titles[gid])
            if assigned != want:
                out.assigns.append((num, gid, want))
        elif assigned:
            if claim is not None:
                out.findings.append(
                    f"issue #{num} carries milestone {assigned!r} but "
                    f"item {claim[0]} sits in the holding pen — assign "
                    "the item to a "
                    f"{noun}, or clear the issue's milestone"
                )
            else:
                out.findings.append(
                    f"issue #{num} carries milestone {assigned!r} but "
                    "no roadmap item claims it — cite it from the item "
                    "it tracks (`issue: "
                    f"{num}`), or clear the issue's milestone"
                )
    return out


def check_lines(p: Plan, noun: str) -> list[str]:
    """The plan rendered as drift lines for the read-only
    drift read: every act the adoption would perform is a
    disagreement the field currently stands in, named with
    the adoption as its remedy, ahead of the findings the
    adoption itself only names."""
    out: list[str] = []
    for gid, title in p.creates:
        out.append(
            f"roadmap {noun} {gid} has no GitHub milestone — run "
            "`gameright doc roadmap milestones` to create it from "
            f"the roadmap (derived title {title!r})"
        )
    for _number, old, new in p.renames:
        out.append(
            f"GitHub milestone {old!r} claims a roadmap {noun} but "
            f"does not carry its derived title {new!r} — run "
            "`gameright doc roadmap milestones` to rename it from "
            "the roadmap"
        )
    for num, _gid, title in p.assigns:
        out.append(
            f"issue #{num}'s roadmap tie names milestone {title!r} "
            "but the issue does not carry it — run `gameright doc "
            "roadmap milestones` to assign it from the tie"
        )
    out += p.findings
    return out
