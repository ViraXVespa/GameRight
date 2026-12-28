from __future__ import annotations
from gameright.core.found import Found
from .common import _emit
from .relay import _relay_connect


def _row_fields(row):
    return {
        "id": row[0], "desk": row[1], "position": row[2],
        "item": row[3], "refs": row[4], "state": row[5],
        "queued_at": row[6], "taken_at": row[7],
        "finished_at": row[8], "outcome": row[9],
    }


def _row_line(row):
    return (f"#{row[0]} [{row[5]}] {row[1]} @{row[2]}: "
            f"{row[3]}")


def desk_queue_cmd(ctx) -> tuple[str, dict]:
    """A desk's pull-queue (issue #2304): the feed's
    items standing as `desk_queue` rows in the
    triaged order, and the acts over them — `stand`
    (triage writes an item, at the tail or a named
    position, held where its staging has not
    landed), `take` (the desk takes its head queued
    item; a taken item re-reads as its current
    work), `finish` (the taken item closes on its
    outcome and the act names the next standing),
    `hold` (a queued or taken item stands held —
    its place preserved, untakeable until released;
    a paused item holds its place without holding
    the queue, GR #2326), `finish` by `--id` (the
    named standing row closes on its outcome — a
    session's finish naming its own item, and a
    desk's supersede close of a standing item
    whose charge was re-formed elsewhere, the
    outcome naming the re-stand, GR #2331), `list`
    (the queue as it stands). Until the
    queue stood, a desk's feed was card text and
    its work arrived as pushes — deliveries consumed
    into an inbox, the surface idle when the push
    ran out. The DSN comes from --dsn, from a
    deployment that declares the domain layer, or
    from the DSN environment variable; it is never
    printed."""
    action = str(
        getattr(ctx.args, "action", "") or "list").strip()
    desk = str(getattr(ctx.args, "desk", "") or "").strip()
    if action not in ("stand", "list", "take", "finish",
                      "release", "hold"):
        return _emit(ctx, Found(
            lines=[f"the desk-queue's acts are stand | "
                   f"list | take | finish | release | "
                   f"hold, and {action!r} is none of "
                   f"them"],
            status="FAIL", fields={"ok": False}))
    if action in ("stand", "take", "finish", "release",
                  "hold") \
            and not desk:
        return _emit(ctx, Found(
            lines=["the act names its desk: --desk "
                   "carries the desk identity whose "
                   "queue it works"],
            status="FAIL", fields={"ok": False}))
    item = str(getattr(ctx.args, "item", "") or "").strip()
    if action == "stand" and not item:
        return _emit(ctx, Found(
            lines=["a stood item names its charge: "
                   "--item carries the item itself, in "
                   "plain words — the text the desk's "
                   "session is handed"],
            status="FAIL", fields={"ok": False}))
    outcome = str(
        getattr(ctx.args, "outcome", "") or "").strip()
    if action == "finish" and not outcome:
        return _emit(ctx, Found(
            lines=["a finish carries its outcome: "
                   "--outcome states what the item's "
                   "work came to, in plain words — an "
                   "item closes on its outcome's word, "
                   "never on silence"],
            status="FAIL", fields={"ok": False}))
    item_id = getattr(ctx.args, "id", None)
    if action == "release" and item_id is None:
        return _emit(ctx, Found(
            lines=["a release names its item: --id "
                   "carries the held row's id"],
            status="FAIL", fields={"ok": False}))
    if action == "hold" and item_id is None:
        return _emit(ctx, Found(
            lines=["a hold names its item: --id "
                   "carries the standing row's id"],
            status="FAIL", fields={"ok": False}))
    import json

    refs_text = str(
        getattr(ctx.args, "refs", "") or "").strip()
    refs: object = {}
    if refs_text:
        try:
            refs = json.loads(refs_text)
        except ValueError:
            return _emit(ctx, Found(
                lines=["--refs carries JSON (the refs "
                       "form the queue's rows stand "
                       "in) and this text does not "
                       "parse as JSON — the act refuses "
                       "it whole"],
                status="FAIL", fields={"ok": False}))
    db, refusal = _relay_connect(ctx)
    if refusal is not None:
        return _emit(ctx, refusal)
    assert db is not None
    try:
        from ..domainwrite import deskqueue

        if action == "list":
            rows = deskqueue.standings(db, desk or None)
            lines = [_row_line(row) for row in rows] \
                or ["the queue stands empty"]
            return _emit(ctx, Found(
                lines=lines, status="PASS",
                fields={"ok": True,
                        "rows": [_row_fields(r)
                                 for r in rows]}))
        if action == "stand":
            row = deskqueue.stand_item(
                db, desk, item, refs,
                held=bool(getattr(ctx.args, "held",
                                  False)),
                position=getattr(ctx.args, "position",
                                 None))
            db.commit()
            return _emit(ctx, Found(
                lines=[f"the item stands in {desk}'s "
                       f"queue: {_row_line(row)}"],
                status="PASS",
                fields={"ok": True,
                        "row": _row_fields(row)}))
        if action == "release":
            row = deskqueue.release_item(db, desk,
                                         int(item_id))
            if row is None:
                db.rollback()
                return _emit(ctx, Found(
                    lines=[f"no held row {item_id} "
                           f"stands in {desk}'s queue "
                           f"to release"],
                    status="FAIL", fields={"ok": False}))
            db.commit()
            return _emit(ctx, Found(
                lines=[f"the held item stands "
                       f"released: {_row_line(row)}"],
                status="PASS",
                fields={"ok": True,
                        "row": _row_fields(row)}))
        if action == "hold":
            row = deskqueue.hold_item(db, desk,
                                      int(item_id))
            if row is None:
                db.rollback()
                return _emit(ctx, Found(
                    lines=[f"no queued or taken row "
                           f"{item_id} stands in "
                           f"{desk}'s queue to hold"],
                    status="FAIL", fields={"ok": False}))
            db.commit()
            return _emit(ctx, Found(
                lines=[f"the item stands held, its "
                       f"place preserved: "
                       f"{_row_line(row)}"],
                status="PASS",
                fields={"ok": True,
                        "row": _row_fields(row)}))
        if action == "take":
            row = deskqueue.take_next(db, desk)
            if row is None:
                db.rollback()
                return _emit(ctx, Found(
                    lines=[f"{desk}'s queue stands "
                           f"empty: no queued item to "
                           f"take — idle is correct "
                           f"only on this read"],
                    status="PASS",
                    fields={"ok": True, "row": None}))
            db.commit()
            return _emit(ctx, Found(
                lines=[f"{desk} takes its current "
                       f"work: {_row_line(row)}"],
                status="PASS",
                fields={"ok": True,
                        "row": _row_fields(row)}))
        if item_id is not None:
            finished, head = deskqueue.finish_item(
                db, desk, int(item_id), outcome)
            refusal = (f"no standing row {item_id} "
                       f"stands in {desk}'s queue "
                       f"to finish")
        else:
            finished, head = deskqueue.finish_taken(
                db, desk, outcome)
            refusal = (f"no taken item stands in "
                       f"{desk}'s queue to finish")
        if finished is None:
            db.rollback()
            return _emit(ctx, Found(
                lines=[refusal],
                status="FAIL", fields={"ok": False}))
        db.commit()
        lines = [f"the item stands finished: "
                 f"{_row_line(finished)} — "
                 f"outcome: {outcome}"]
        if head is not None:
            lines.append(
                f"the queue advances: next standing "
                f"is {_row_line(head)}")
        else:
            lines.append(
                "the queue stands drained past it")
        return _emit(ctx, Found(
            lines=lines, status="PASS",
            fields={"ok": True,
                    "row": _row_fields(finished),
                    "next": _row_fields(head)
                    if head is not None else None}))
    except Exception as exc:
        return _emit(ctx, Found(
            lines=[f"the desk-queue act failed: {exc}"],
            status="FAIL", fields={"ok": False}))
    finally:
        db.close()
