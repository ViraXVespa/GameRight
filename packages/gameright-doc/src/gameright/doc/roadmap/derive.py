from __future__ import annotations
from dataclasses import dataclass, field as dc_field
from pathlib import Path
from .. import roadmap_doors
from .. import roadmap_labels
from .. import roadmap_rows
from .model import Item, Roadmap
from .board_snapshot import _board_snapshot_text
from .derive_area import _derive_area
from .board_claims import _derived, _derived_status
from .board_snapshot_read import _read_board_full


@dataclass
class Derivation:
    """One derivation attempt's outcome: the roadmap to render
    (derived when live, the source itself when not), whether the
    board was read, the degradation reason when it was not, and
    the items whose derived state differs from the stored one.
    `stated` is the #757 class: (item id, the board's
    derived status) for every item whose stored status stands
    ahead of that derivation on its `ahead:` stated evidence —
    those items render at their stored status, and they are
    named apart from `changed` wherever the two classes are
    reported, because their divergence is standing and named,
    not a lag the sync bridge remedies.
    `labels` is the label layer (#465): per cited item, the
    taxonomy labels its issues agree on, its triage state and
    its gate — empty when the board was not read, so a surface
    rendering labels from a non-live derivation renders none
    and leans on the derivation note to say so. `disputed`
    names the items carrying a disputed label family. `rows`
    is the derived row axis (#465 as re-keyed): per cited
    item, its derived system row and the kinds the evidence
    came in; `row_note` names the axis's own degradation when
    it could not run whole (no code-map, or the merged-PR read
    failed) — the axis degrades by naming itself, never by
    silently blanking. `doors` is the derived door axis
    (#469): per cited item, its derived door (doc-shaped
    items) and the exception class it carries when it has
    neither row nor door; `door_note` names that axis's own
    degradation (no routes file, or an unreadable one).
    `join` is the tree's declared row→door join, when its
    records stand to build one — the render's door naming
    for row items stands on it. `grounded` marks the one
    derivation that is no derivation at all: the roadmap
    check's sitting, where the stored source stands as the
    check's stated ground and no board is attempted — the
    check's verdict on it is whole (PASS, or FAIL on the
    source's own problems), where a derivation that merely
    failed to read the board degrades its surfaces to INFO
    confessions."""

    rm: Roadmap
    live: bool
    grounded: bool = False
    note: str = ""
    board_line: str = ""
    changed: list[str] = dc_field(default_factory=list)
    derived: list[tuple[str, str]] = dc_field(
        default_factory=list
    )
    labels: dict[str, roadmap_labels.ItemLabels] = dc_field(
        default_factory=dict
    )
    disputed: list[str] = dc_field(default_factory=list)
    rows: dict[str, roadmap_rows.ItemRow] = dc_field(default_factory=dict)
    row_note: str = ""
    doors: dict[str, roadmap_doors.ItemDoor] = dc_field(
        default_factory=dict
    )
    door_note: str = ""
    join: roadmap_doors.Join | None = None


def _stored_derivation(rm: Roadmap) -> Derivation:
    """The derivation the roadmap check sits on: the source
    itself, read from the tree, no board attempted (#2843).
    The check is a verdict on a PR, and the settled law
    (design/decoupling-the-division.md) is that no verdict
    on a PR reads main's generated state — the board-derived
    state is the generation actions' and the landing
    regeneration's to compute. So the check judges what
    stands in the checkout: the source as stored in
    design/roadmap.yaml, its citations and marks, the
    declared join, and the regeneration's input files.
    `grounded` names the sitting so the check's forms state
    that ground instead of confessing an unread board."""
    return Derivation(
        rm=rm, live=False, grounded=True,
        note="the check's ground is the tree: the source as stored",
    )


def _derive(root: Path, rm: Roadmap, opts: dict) -> Derivation:
    """The roadmap with cited items' states derived from the
    board. Manual items — and a roadmap citing nothing — keep
    their stored states: there is nothing to derive, so the
    result is live by construction. When the board cannot be
    read whole, the source comes back unchanged and `live` is
    False: the caller renders the fallback and names it."""
    if not any(it.cited_issues for it in rm.items):
        return Derivation(rm=rm, live=True)
    from gameright.core import scenarioprofile

    posture, posture_problem = scenarioprofile.recorded_posture(root)
    if posture_problem is None and posture.source_control != "github":
        # The posture's stored fallback (issue #944): under
        # a non-GitHub source-control posture the board is
        # not read at all — the stored states stand, named
        # as the fallback in the derivation's own idiom.
        return Derivation(
            rm=rm, live=False,
            note=(
                "the tree's source-control posture is "
                f"{posture.source_control} (recorded in "
                "SETUP_NOTES.md), so the board is not read "
                "from GitHub — the stored states stand"
            ),
        )
    records, repo, reason, bundle, board_line = _read_board_full(
        root, rm, opts
    )
    if records is None:
        return Derivation(rm=rm, live=False, note=reason)
    rows, row_note, doors, door_note, join, extras = _derive_area(
        root, rm, repo, records, replay=bundle
    )
    capture = str(opts.get("board_records_out") or "")
    if capture and not str(opts.get("board_records") or ""):
        # The snapshot is written here, not in the board read:
        # since issue #1676 it holds the whole board read —
        # the records and the area axes' evidence together —
        # and the evidence exists only once the axes have read.
        try:
            Path(capture).write_text(
                _board_snapshot_text(repo, records, extras),
                encoding="utf-8",
            )
        except OSError:
            return Derivation(
                rm=rm, live=False,
                note=(
                    f"the board snapshot could not be written to "
                    f"{capture} — a capture that fails leaves no "
                    "board for a later read to stand on, so the "
                    "derivation does not proceed on an unrecorded one"
                ),
            )
    states = {num: rec["state"] for num, rec in records.items()}
    items: list[Item] = []
    changed: list[str] = []
    derived: list[tuple[str, str]] = []
    labels: dict[str, roadmap_labels.ItemLabels] = {}
    disputed: list[str] = []
    for it in rm.items:
        if not it.cited_issues:
            items.append(it)
            continue
        board = _derived_status(
            [states[num] for num in it.cited_issues]
        )
        # A stated item (#757) renders at its stored
        # status, so the label layer reads the state the
        # surfaces will carry, not the derivation it stands
        # ahead of; the board's done still outranks every
        # label, and a stated evidence never presents done.
        honored = _derived(it, board)
        labels[it.id] = roadmap_labels.item_labels(
            [records[num]["labels"] for num in it.cited_issues],
            it.cited_issues, it.status if honored else board,
            it.needs,
        )
        if labels[it.id].disputed:
            disputed.append(it.id)
        if honored:
            derived.append((it.id, board))
            items.append(it)
            continue
        derived_status = board
        if derived_status == it.status:
            items.append(it)
            continue
        fields = dict(it.fields)
        fields["status"] = derived_status
        items.append(Item(fields=fields, spans=it.spans,
                          start=it.start, end=it.end))
        changed.append(it.id)
    return Derivation(
        rm=Roadmap(
            pillars=rm.pillars, milestones=rm.milestones, items=items,
            section_lines=rm.section_lines, mode_value=rm.mode_value,
            start=rm.start, deadline=rm.deadline, top_lines=rm.top_lines,
        ),
        live=True, changed=changed, derived=derived,
        labels=labels, disputed=disputed,
        rows=rows, row_note=row_note,
        doors=doors, door_note=door_note, join=join,
        board_line=board_line,
    )
