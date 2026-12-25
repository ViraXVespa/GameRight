from __future__ import annotations
from pathlib import Path
from .. import roadmap_doors
from .. import roadmap_labels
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
from .constants import CODEMAP_REL, ROUTES_REL
from .derive import Derivation
from .model import Item
from .triage import _batch_qualifier, _issue_suffix, _status_word, _triage_suffix
from .evidence import _load_codemap, _load_doors


def _doc_digest(root: Path, rel: str, cap: int = 8) -> list[str]:
    """A design doc's heading lines, for a door card: the
    doc's own map of itself, capped — the packet names the
    doc and its shape; the full text is the batch's reading,
    not the packet's."""
    path = root / rel
    if not rel or not path.is_file():
        return []
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return []
    heads = [
        line.strip() for line in text.splitlines()
        if line.startswith("#")
    ]
    return heads[:cap]


def _do_batch(root: Path, d: Derivation, opts: dict) -> Found:
    """`batch --row <system>`: the door-batch packet for one
    code-map row (#469) — the one ingestion a batch owner
    performs under the adopted door/row triage: the row (from
    the tree's code-map), the door card of the door(s) the
    declared join gives it (from design/routes.yaml, with
    the design doc's own heading digest), and the row's
    queue from the roadmap derivation — every open item with
    its state, gate and resource markers named. Each line
    names its provenance (the record it was read from, the
    kind its area evidence came in); the closing lines carry
    the derivation notes, so a packet assembled from a
    degraded read says so on its face.

    The packet refuses, in plain words, rather than assemble
    half of itself: no --row, a row the code-map does not
    declare, no code-map, no readable routes file, a join
    declaration with problems, or — the batch context's loud
    rule — a row with NO join decision (no door declares it,
    and it is not declared doorless): a batch is never
    silently doorless. A row declared doorless assembles
    without a door card, and says so on its face."""
    rm = d.rm
    row_arg = str(opts.get("row") or "").strip()
    if not row_arg:
        return _fail(
            [
                "`batch` needs --row <system>: the code-map row "
                "whose door-batch packet to assemble."
            ],
            row="", items=0,
        )
    map_rows = _load_codemap(root)
    if map_rows is None:
        return _fail(
            [
                f"no {CODEMAP_REL} in this tree — a batch packet "
                "keys on a code-map row; the map is the row's "
                "record, so there is nothing to assemble from"
            ],
            row=row_arg, items=0,
        )
    target = None
    for r in map_rows:
        if (
            roadmap_rows.slugify(r.system)
            == roadmap_rows.slugify(row_arg)
            or r.system.split(" — ", 1)[0] == row_arg
        ):
            target = r
            break
    if target is None:
        names = ", ".join(
            roadmap_rows.slugify(r.system) for r in map_rows
        )
        return _fail(
            [
                f"no row {row_arg!r} in {CODEMAP_REL} — the map "
                f"declares: {names}"
            ],
            row=row_arg, items=0,
        )
    slug = roadmap_rows.slugify(target.system)
    door_list, doorless, external, decl_problems, reason = _load_doors(root)
    if reason:
        return _fail(
            [
                "the batch packet reads its door card from "
                f"{ROUTES_REL}: {reason} — declare the tree's "
                "doors there first"
            ],
            row=slug, items=0,
        )
    join = roadmap_doors.build_join(
        door_list, doorless, map_rows, decl_problems, external
    )
    if join.problems:
        return _fail(
            ["the declared row→door join has problems:"]
            + [f"- {p}" for p in join.problems],
            row=slug, items=0,
        )
    governing = join.doors_for(slug)
    is_doorless = slug in join.doorless
    if not governing and not is_doorless:
        return _fail(
            [
                f"row {slug} has no join decision: no door in "
                f"{ROUTES_REL} declares it in `systems:`, and "
                "it is not declared in `doorless_systems:` — "
                "a batch is never silently doorless: declare "
                "the governing door's `systems:`, or record "
                "the deliberate no-door decision"
            ],
            row=slug, items=0,
        )
    by_name = {door.name: door for door in door_list}
    lines = [f"# door-batch packet: row {slug} under {root}"]
    system_name = target.system.split(" — ", 1)[0]
    lines.append(
        f"row: {slug} — {system_name} ({CODEMAP_REL})"
    )
    live = target.live.strip()
    if live:
        lines.append(f"row files: {live[:240]}")
    if governing:
        for name in governing:
            door = by_name[name]
            lines.append(
                f"door: {name} — {door.file} (join declared in "
                f"{ROUTES_REL})"
            )
            if door.read_when:
                lines.append(f"  read_when: {door.read_when}")
            heads = _doc_digest(root, door.file)
            if heads:
                lines.append(
                    "  design doc headings: " + "; ".join(heads)
                )
            elif door.file:
                lines.append(
                    f"  design doc: {door.file} — not in the "
                    "tree (prove load-graph names this too)"
                )
    else:
        lines.append(
            f"door: (none — row {slug} is declared doorless in "
            f"{ROUTES_REL}; the batch ingests the code-map row "
            "and the queue alone)"
        )
    members = [
        it for it in rm.items
        if (d.rows.get(it.id) is not None
            and d.rows[it.id].slug == slug)
    ]
    qualifier = _batch_qualifier(d, members)
    if qualifier:
        lines.append(f"batch:{qualifier}")
    open_members = [
        it for it in members if _status_word(d, it) != "done"
    ]
    done_n = len(members) - len(open_members)
    if not d.live:
        lines.append(
            f"queue: not derived — {d.note}; the board was "
            "not read, so no item's row is known (source-state, "
            "UNMEASURED against the board)"
        )
    elif not open_members:
        lines.append("queue: no open items derive this row")
    else:
        order = {
            name: i
            for i, name in enumerate(roadmap_labels.TRIAGE_STATE_ORDER)
        }
        by_state: dict[str, list[Item]] = {}
        for it in open_members:
            by_state.setdefault(_status_word(d, it), []).append(it)
        for state in sorted(
            by_state, key=lambda s: (order.get(s, 99), s)
        ):
            group = by_state[state]
            lines.append(f"queue — {state} ({len(group)}):")
            for it in group:
                lines.append(
                    f"  {it.id} — {it.title} "
                    f"({_status_word(d, it)})"
                    f"{_issue_suffix(it)}"
                    f"{_triage_suffix(d, it, 'row')}"
                )
    if done_n and d.live:
        lines.append(
            f"done: {done_n} item(s) already done (counted, "
            "not listed)"
        )
    # The dispatcher appends the derivation, row-axis and
    # door-axis provenance lines, as for every derived action.
    return _pass(lines, row=slug, items=len(members), done=done_n)
