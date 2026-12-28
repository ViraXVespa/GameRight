"""``gameright sweep retire-act`` and ``retire-restore``:
the handlers (issue #1048).

The doors into the retirement actuator. ``retire-act``
gathers each named directory's evidence through the
verifier's own collectors (``retirecollect`` judged
against the run's shared surfaces from ``retirewatch``,
exactly as ``retire-verify`` gathers it), renders the
verdict through the verifier's fixed table, and hands
the verdict — never a bare path — to the actuator core
in ``retireact``. A directory the conjunction passes is
trashed recoverably; anything else stands, held with its
reason, and every act and hold is audit-recorded by the
core. The handler refuses, in plain words and before
verifying anything, only on its own inputs: no directory
named, a consumer surface or process table that does
not stand, or a trash store that cannot be opened (an
act that cannot be recorded is not an act this tool
makes). A run that completes is a PASS however the
verdicts fall; the counts say how they fell.

``retire-restore`` restores one store entry whole, by
its recorded trash id, through the same core: an unknown
id, a spent record, an expired entry or an occupied
original path is a refusal in plain words, and the
refusal is audit-recorded too.

MCP classification (see ``gameright.core.mcp.ACCESS``):
both are **write** — retire-act moves directories and
fetches origin refs; retire-restore moves a directory
back.
"""
from __future__ import annotations

import os
from pathlib import Path

from . import (retireact, retirecollect, retirestore,
               retireverify, retirewatch)


def _split(raw: str) -> list[str]:
    return [part.strip() for part in raw.split(",") if part.strip()]


def default_trash_root() -> Path:
    """The store the acts record into when none is named:
    ``--trash-root``, else ``$GAMERIGHT_TRASH_ROOT``, else
    the house trash store the standard trash tooling
    reads (``Trash/hatch`` under the XDG data home), so
    acts here are restorable there."""
    named = os.environ.get("GAMERIGHT_TRASH_ROOT", "").strip()
    if named:
        return Path(named)
    xdg = os.environ.get("XDG_DATA_HOME", "").strip()
    base = Path(xdg) if xdg else Path.home() / ".local" / "share"
    return base / "Trash" / "hatch"


def _store(ctx) -> retirestore.TrashStore:
    named = str(getattr(ctx.args, "trash_root", "") or "").strip()
    return retirestore.TrashStore(
        Path(named) if named else default_trash_root())


def _open_store(ctx, store: retirestore.TrashStore,
                verb: str) -> tuple[str, dict] | None:
    """The store must stand and its audit log must be
    openable before any act: an act that cannot be
    recorded is not an act this tool makes."""
    try:
        store.root.mkdir(parents=True, exist_ok=True)
        with open(store.root / retirestore.AUDIT_NAME, "a",
                  encoding="utf-8"):
            pass
    except OSError as exc:
        ctx.out.line(
            f"sweep {verb}: trash store {store.root} cannot "
            f"be opened ({exc}) — nothing was done.")
        return "FAIL", {"error": "trash-store-unavailable"}
    return None


def retire_act(ctx) -> tuple[str, dict]:
    """Handler for ``gameright sweep retire-act``."""
    paths = _split(str(getattr(ctx.args, "paths", "") or ""))
    main = str(getattr(ctx.args, "main", "") or "main").strip()
    fetch = not bool(getattr(ctx.args, "no_fetch", False))
    roots = [Path(r) for r in
             _split(str(getattr(ctx.args, "consumer_root", "") or ""))]
    table_arg = str(getattr(ctx.args, "process_table", "") or "")
    expiry_raw = getattr(ctx.args, "expiry_days", None)
    expiry_days = (retirestore.DEFAULT_EXPIRY_DAYS
                   if expiry_raw is None else int(expiry_raw))

    def refuse(message: str, error: str) -> tuple[str, dict]:
        ctx.out.line(f"sweep retire-act: {message}")
        return "FAIL", {"error": error}

    if not paths:
        return refuse("no directory named — nothing was verified "
                      "or moved.", "no-paths")
    for root in roots:
        if not root.is_dir():
            return refuse(
                f"consumer surface {root} does not stand — "
                "nothing was verified or moved.",
                "consumer-root-missing")
    table_path = Path(table_arg) if table_arg else None
    if table_path is not None and not table_path.is_file():
        return refuse(
            f"process table {table_path} does not stand — "
            "nothing was verified or moved.",
            "process-table-missing")
    store = _store(ctx)
    unopened = _open_store(ctx, store, "retire-act")
    if unopened is not None:
        return unopened

    candidates = [Path(p) for p in paths]
    rows = retirewatch.read_process_table(table_path)
    consumers: dict[str, tuple[list[str], list[str]]] = {}
    if roots:
        names = [c.name for c in candidates]
        consumers = retirewatch.consumer_refs(names, roots, candidates)

    ctx.out.line(
        f"retire-act: {len(candidates)} director"
        f"{'y' if len(candidates) == 1 else 'ies'}; main branch "
        f"'{main}'; refs {'fetched' if fetch else 'as found'}; "
        f"process table: "
        f"{'supplied' if table_path else (retirewatch.table_source() if rows is not None else 'unreadable')}; "
        f"consumer surfaces: "
        f"{len(roots) if roots else 'none named'}; "
        f"trash store: {store.root}; "
        f"restorable for {expiry_days} days")
    fetched: set[str] = set()
    counts = {"trashed": 0, "held": 0}
    for candidate in candidates:
        ev = retirecollect.collect(
            candidate, main=main, fetch=fetch, fetched=fetched,
            process_rows=rows,
            consumers=consumers.get(candidate.name),
            consumer_surfaces=len(roots),
        )
        verdict = retireact.verdict_for(ev)
        ctx.out.line(f"{ev.path}")
        ctx.out.line(
            f"  disposition: {verdict.cls} — {verdict.reason}")
        try:
            outcome = retireact.act(verdict, store,
                                    expiry_days=expiry_days)
        except retirestore.StoreError as exc:
            ctx.out.line(f"  act: stopped — {exc}")
            return "FAIL", {
                "error": "trash-store-failed",
                "acted": counts["trashed"],
                "held": counts["held"],
            }
        counts[outcome.action] += 1
        if outcome.action == "trashed":
            ctx.out.line(
                f"  act: trashed — recoverable as "
                f"{outcome.trash_id} until {outcome.expiry_date}; "
                "audit record appended")
        else:
            ctx.out.line(f"  act: held — {outcome.reason}")
    return "PASS", {
        "verified": len(candidates),
        "acted": counts["trashed"],
        "held": counts["held"],
    }


def retire_restore(ctx) -> tuple[str, dict]:
    """Handler for ``gameright sweep retire-restore``."""
    trash_id = str(getattr(ctx.args, "id", "") or "").strip()

    def refuse(message: str, error: str) -> tuple[str, dict]:
        ctx.out.line(f"sweep retire-restore: {message}")
        return "FAIL", {"error": error}

    if not trash_id:
        return refuse("no trash id named — nothing was restored.",
                      "no-id")
    store = _store(ctx)
    unopened = _open_store(ctx, store, "retire-restore")
    if unopened is not None:
        return unopened
    try:
        record = store.restore(trash_id)
    except retirestore.Refusal as refusal:
        return refuse(str(refusal), refusal.error)
    ctx.out.line(
        f"restored: {record.original_path} — whole, from trash "
        f"record {record.trash_id}; audit record appended")
    return "PASS", {
        "restored": record.original_path,
        "trash_id": record.trash_id,
    }
