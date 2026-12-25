from __future__ import annotations
from pathlib import Path
from .. import roadmap_doors
from .. import roadmap_rows
from gameright.core.found import (
    Found,
    _action_result,
    _content_line,
    _fail,
    _folded_block,
    _gh,
    _gh_json,
    _gh_on_path,
    _git,
    _missing_root,
    _pass,
    github_stand_down,
    read_only_stand_down,
    read_routes,
)
from .constants import CODEMAP_REL
from .model import Roadmap
from .board_snapshot import _board_snapshot_text
from .evidence import _door_evidence, _load_codemap, _load_doors, _read_closing_prs, _row_evidence
from .board_snapshot_read import _read_board_full


def _derive_area(
    root: Path, rm: Roadmap, repo: str, records: dict[int, dict],
    replay: dict | None = None,
) -> tuple[
    dict[str, roadmap_rows.ItemRow], str,
    dict[str, roadmap_doors.ItemDoor], str,
    roadmap_doors.Join | None,
    dict,
]:
    """The derived area axes for every cited item — rows and
    doors — plus each axis's degradation note ("" when the
    axis ran whole), the tree's declared row→door join, and
    the evidence bundle the axes read (every cited issue's
    recorded prediction and the closing-PR map), which the
    caller captures into a board snapshot when one is being
    taken. The axes stand on the tree's code-map (rows) and
    routes file (doors) and two shared reads — the merged-PR
    read (measured rows and doors) and one view per cited
    issue (recorded predictions). When `replay` stands — the
    derivation is standing on a board snapshot — both reads
    come from the snapshot's bundle and no `gh` call is made:
    the snapshot is the one board read, whole (issue #1676).
    No code-map: the row axis is UNMEASURED and says so, while
    doors still derive (their record needs no map). No routes
    file: the door axis is UNMEASURED and says so. A failed PR
    read: both axes derive from predictions alone, and say
    so. No failure touches the state derivation — each axis
    degrades by naming itself, the way the board read does."""
    map_rows = _load_codemap(root)
    door_list, doorless, external, decl_problems, door_reason = (
        _load_doors(root)
    )
    join = None
    if map_rows:
        join = roadmap_doors.build_join(
            door_list, doorless, map_rows, decl_problems, external
        )
    cited = sorted({n for it in rm.items for n in it.cited_issues})
    if replay is not None:
        prs = replay["closing_prs"]
        evidence = _row_evidence(
            repo, cited, records, map_rows, prs,
            predictions=replay["predictions"],
        )
    else:
        prs = _read_closing_prs(repo)
        evidence = _row_evidence(repo, cited, records, map_rows, prs)
    extras = {
        "predictions": {num: evidence[num].prediction for num in cited},
        "closing_prs": prs,
    }
    rows: dict[str, roadmap_rows.ItemRow] = {}
    row_note = ""
    if map_rows is None:
        row_note = (
            f"area axis UNMEASURED: no {CODEMAP_REL} in this tree "
            "— rows not derived"
        )
    elif not map_rows:
        row_note = (
            f"area axis UNMEASURED: {CODEMAP_REL} declares no "
            "system rows — rows not derived"
        )
    else:
        rows = {
            it.id: roadmap_rows.item_row(
                [evidence[n] for n in it.cited_issues]
            )
            for it in rm.items if it.cited_issues
        }
    doors: dict[str, roadmap_doors.ItemDoor] = {}
    door_note = ""
    if door_reason:
        door_note = (
            f"door axis UNMEASURED: {door_reason} — doors not derived"
        )
    else:
        door_evidence = _door_evidence(
            repo, cited, evidence, prs, door_list
        )
        doors = {
            it.id: roadmap_doors.item_door(
                [door_evidence[n] for n in it.cited_issues]
            )
            for it in rm.items if it.cited_issues
        }
    if prs is None and rows:
        row_note = (
            "row measurement UNMEASURED: the merged-PR read did "
            "not run — rows are predicted-only"
        )
    if prs is None and doors and not door_note:
        door_note = (
            "door measurement UNMEASURED: the merged-PR read "
            "did not run — doors are predicted-only"
        )
    return rows, row_note, doors, door_note, join, extras


def _do_capture(root: Path, rm: Roadmap, opts: dict) -> Found:
    """The capture action (issue #1717): read the board —
    in the composed scoped form when it stands — and write
    the whole read (records, evidence, closing PRs) to the
    snapshot `--board-records-out` names, rendering nothing.
    The act `setup generate`'s gate stands on: the capture
    is the roadmap surface's board input, taken once, in one
    request, so the gate can price the surface's inputs
    before any render runs. A roadmap citing nothing has no
    board to capture and says so; a board that cannot be
    read whole captures nothing and names why — the INFO
    degradation form every board read in this module uses,
    with `captured` at 0 in the fields either way it fails."""
    out = str(opts.get("board_records_out") or "")
    if not out:
        return _fail(
            [
                "the capture writes a board snapshot, and "
                "--board-records-out names no file for it. "
                "Name the snapshot file, then run the act again."
            ],
            action="capture", changed=0,
        )
    if not any(it.cited_issues for it in rm.items):
        return Found(
            lines=[
                "The roadmap cites no issues, so there is no "
                "board to capture: a derivation over it reads "
                "nothing, and no snapshot stands."
            ],
            status="PASS",
            fields={"action": "capture", "captured": 0, "records": 0},
        )
    from gameright.core import scenarioprofile

    posture, posture_problem = scenarioprofile.recorded_posture(root)
    if posture_problem is None and posture.source_control != "github":
        return Found(
            lines=[
                "The tree's source-control posture is "
                f"{posture.source_control} (recorded in "
                "SETUP_NOTES.md), so the board is not read "
                "from GitHub and no snapshot stands."
            ],
            status="INFO",
            fields={"action": "capture", "captured": 0, "records": 0},
        )
    records, repo, reason, bundle, board_line = _read_board_full(
        root, rm, opts
    )
    if records is None:
        return Found(
            lines=[
                f"The board could not be read whole, so no "
                f"snapshot stands: {reason}"
            ],
            status="INFO",
            fields={"action": "capture", "captured": 0, "records": 0},
        )
    _rows, _rn, _doors, _dn, _join, extras = _derive_area(
        root, rm, repo, records, replay=bundle
    )
    try:
        Path(out).write_text(
            _board_snapshot_text(repo, records, extras),
            encoding="utf-8",
        )
    except OSError:
        return Found(
            lines=[
                f"The board snapshot could not be written to "
                f"{out}, so no snapshot stands."
            ],
            status="INFO",
            fields={"action": "capture", "captured": 0, "records": 0},
        )
    lines = []
    if board_line:
        lines.append(board_line[0].upper() + board_line[1:] + ".")
    lines.append(
        f"Board snapshot written to {out}: "
        f"{len(records)} issue record(s), "
        f"{len(extras['predictions'])} cited issue(s) with "
        f"evidence, {len(extras['closing_prs'] or {})} closing "
        "PR(s) in the map."
    )
    report = (bundle or {}).get("read_report") or {}
    return Found(
        lines=lines,
        status="PASS",
        fields={
            "action": "capture",
            "captured": 1,
            "records": len(records),
            "cited": len(extras["predictions"]),
            "requests": 1 if report.get("form") == "scoped" else "",
            "form": str(report.get("form") or "standing"),
        },
    )
