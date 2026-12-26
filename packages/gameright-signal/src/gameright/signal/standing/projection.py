from __future__ import annotations
import dataclasses
import json
from .. import claiming, worktreepool
from ..gpustanding import ensure_gpu, project_gpu, read_gpu
from ..statefold import (
    FIG_KIND_TYPES,
    HOUSE_DESKS,
    STALE_AGE_SECONDS,
    TRACKED_FIRING_OUTCOMES,
    desk_for,
    desk_name,
    desk_style,
    item_ref,
    item_title,
    norm_type,
    type_class,
)
from .vocabulary import _DB, _as_dict
from .reads import _population


def project(db, event, seq: int, *, postgres: bool) -> list:
    """Project one appended event onto the standing rows.

    The caller is inside the append's transaction. This does
    not commit and does not read the events log.

    Returns the claim changes the event effected (GR #1729,
    claiming/): the append's caller owes each change its
    SQL notification — pg_notify on a Postgres journal,
    the in-process listeners on a SQLite one — once the
    transaction commits. Every other projection is silent
    in this respect; the list is empty for an event that
    moved no claim.
    """
    c = _DB(db, postgres)
    e = _as_dict(event)
    n = norm_type(e.get("type"))
    claim_changes: list = []
    change = claiming.claim_change(e)
    if change is not None and claiming.apply_change(c, change, seq):
        claim_changes.append(dataclasses.replace(change, seq=int(seq)))
    pool_movement = worktreepool.pool_change(e)
    if pool_movement is not None:
        worktreepool.apply_pool_change(c, pool_movement, seq)
    at = e.get("occurred_at")
    c.exec(
        "UPDATE journal_census SET last_type = ?, last_at = ? WHERE id = 1",
        (n, float(at) if isinstance(at, (int, float)) else None),
    )
    c.exec(
        "INSERT INTO standing_kinds (type, n) VALUES (?, 1)"
        " ON CONFLICT (type) DO UPDATE SET n = standing_kinds.n + 1",
        (n,),
    )
    ref = item_ref(e)
    desk = desk_for(e, ref)
    if not desk and e.get("worker"):
        desk = e.get("ingress") or ""
    if desk:
        desk = desk_name(desk)
    _project_item(c, e, ref, desk)
    if e.get("worker") and desk:
        _project_worker(c, e, n, desk, ref)
        if n in ("worker started", "worker finished", "worker departed"):
            c.exec(
                "INSERT INTO standing_desks (name, last_at) VALUES (?, ?)"
                " ON CONFLICT (name) DO UPDATE SET"
                " last_at = CASE WHEN standing_desks.last_at IS NULL"
                " OR excluded.last_at > standing_desks.last_at"
                " THEN excluded.last_at ELSE standing_desks.last_at END",
                (desk, at),
            )
    if n == "trigger fired":
        trig = (e.get("refs") or {}).get("trigger")
        outcome = str((e.get("refs") or {}).get("outcome")
                      or "delivered")
        # The receipts rule (GR #1728): the standing row is
        # the tracked population — the failed firings. A
        # successful firing's receipt (delivered, quiet,
        # latched, or one naming no outcome) projects no
        # row: it stands in the log as history, and the
        # trigger's standing row keeps its last failure.
        if trig and outcome in TRACKED_FIRING_OUTCOMES:
            c.exec(
                "INSERT INTO standing_triggers"
                " (tkey, repo, at, outcome, detail)"
                " VALUES (?, ?, ?, ?, ?)"
                " ON CONFLICT (tkey, repo) DO UPDATE SET"
                " at = excluded.at, outcome = excluded.outcome,"
                " detail = excluded.detail",
                (
                    str(trig),
                    str(e.get("repo") or ""),
                    float(at or 0.0),
                    outcome,
                    str((e.get("refs") or {}).get("detail") or ""),
                ),
            )
    for i, types in enumerate(FIG_KIND_TYPES):
        if n in types and isinstance(at, (int, float)):
            c.exec(
                "INSERT INTO standing_figure_hits (at, kind) VALUES (?, ?)",
                (float(at), i),
            )
            break
    if isinstance(at, (int, float)):
        desks, workers = _population(c)
        c.exec(
            "INSERT INTO standing_samples (at, desks, workers, users)"
            " VALUES (?, ?, ?, 0)",
            (float(at), desks, workers),
        )
    project_gpu(c, e)
    return claim_changes


def _project_item(c: _DB, e: dict, ref: dict | None, desk: str | None) -> None:
    if ref is None:
        return
    title = item_title(e)
    line = str(e.get("line") or "")
    worker = str(e.get("worker") or "") or None
    existing = c.one(
        "SELECT title, line, worker, desk FROM standing_items WHERE ikey = ?",
        (ref["key"],),
    )
    if existing is None:
        c.exec(
            "INSERT INTO standing_items"
            " (ikey, repo, number, kind, url, title, desk, worker,"
            " line, work_type, work_at)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                ref["key"], ref.get("repo") or "", ref.get("number"),
                ref.get("kind") or "", ref.get("url") or "", title,
                desk, worker, line, str(e.get("type") or ""),
                e.get("occurred_at"),
            ),
        )
        return
    c.exec(
        "UPDATE standing_items SET title = ?, line = ?,"
        " worker = ?, desk = ?, work_type = ?, work_at = ?,"
        " url = CASE WHEN ? != '' THEN ? ELSE url END"
        " WHERE ikey = ?",
        (
            title or existing[0],
            line or existing[1],
            worker or existing[2],
            desk or existing[3],
            str(e.get("type") or ""),
            e.get("occurred_at"),
            str(ref.get("url") or ""),
            str(ref.get("url") or ""),
            ref["key"],
        ),
    )


def _project_worker(c: _DB, e: dict, n: str, desk: str, ref: dict | None) -> None:
    name = str(e.get("worker"))
    key = desk + "|" + name
    item_key = ref["key"] if ref else None
    row = c.one(
        "SELECT open, line, activity, label, open_item, items, readonly"
        " FROM standing_workers WHERE wkey = ?",
        (key,),
    )
    items: list[str] = []
    open_flag = 0
    line = str(e.get("line") or "")
    activity = ""
    label = str(e.get("label") or "")
    open_item = item_key
    readonly = 0
    if row is not None:
        open_flag = int(row[0])
        line = line or str(row[1] or "")
        activity = str(row[2] or "")
        label = label or str(row[3] or "")
        open_item = item_key or row[4]
        try:
            items = list(json.loads(row[5] or "[]"))
        except (TypeError, ValueError):
            items = []
        readonly = int(row[6] or 0)
    if item_key and item_key not in items:
        items.append(item_key)
    if n == "worker started":
        open_flag = 1
        open_item = item_key or open_item
        readonly = 1 if (e.get("refs") or {}).get("readonly") else 0
    elif n in ("worker finished", "worker departed"):
        open_flag = 0
        open_item = None
    if n == "worker activity":
        summary = str(e.get("summary") or "").strip()
        if summary:
            activity = summary
    # The flag stop (GR #1693): the stop stands as its own
    # row beside the worker's — the species, the act blocked,
    # the tree, the moment — and stands until the state's own
    # closing movements: the clearance event, the worker's
    # finish or departure, or a fresh start (the resumption a
    # re-seating's start itself proves). A second stop over a
    # standing one replaces it: the row names the stop the
    # seat stands under now.
    if n == "worker flag stopped":
        refs = e.get("refs") or {}
        c.exec(
            "INSERT INTO standing_flag_stops"
            " (wkey, species, act, tree, at) VALUES (?, ?, ?, ?, ?)"
            " ON CONFLICT (wkey) DO UPDATE SET"
            " species = excluded.species, act = excluded.act,"
            " tree = excluded.tree, at = excluded.at",
            (
                key,
                str(refs.get("species") or ""),
                str(refs.get("act_blocked") or ""),
                str(refs.get("tree") or ""),
                e.get("occurred_at"),
            ),
        )
    elif n in (
        "worker flag cleared", "worker finished",
        "worker departed", "worker started",
    ):
        c.exec(
            "DELETE FROM standing_flag_stops WHERE wkey = ?",
            (key,),
        )
    at = e.get("occurred_at")
    payload = (
        key, desk, name, open_flag, at, line, activity, label,
        open_item, json.dumps(items), readonly,
    )
    if row is None:
        c.exec(
            "INSERT INTO standing_workers"
            " (wkey, desk, name, open, last_at, line, activity, label,"
            " open_item, items, readonly)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            payload,
        )
        return
    c.exec(
        "UPDATE standing_workers SET desk = ?, name = ?, open = ?,"
        " last_at = ?, line = ?, activity = ?, label = ?,"
        " open_item = ?, items = ?, readonly = ? WHERE wkey = ?",
        payload[1:] + (key,),
    )
