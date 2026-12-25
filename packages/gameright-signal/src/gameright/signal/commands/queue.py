from __future__ import annotations
import time
from gameright.core.found import Found
from ..resourcequeue import QueueConfig, QueueRefusal, ResourceQueue
from ..resourcemonitor import monitor_snapshot, render_snapshot
from .common import _emit, _journal_for


def _queue_config(ctx) -> QueueConfig:
    config = getattr(ctx.args, "config", None)
    return QueueConfig.load(config) if config else QueueConfig.packaged()


def _queue(ctx) -> ResourceQueue:
    config = _queue_config(ctx)
    return ResourceQueue(config.entry(getattr(ctx.args, "resource")))


def queue_resources_cmd(ctx) -> tuple[str, dict]:
    config = _queue_config(ctx)
    lines = []
    for entry in config.entries.values():
        classes = ", ".join(
            rule.name + ("" if rule.counts_against_cap else " (off-cap)")
            for rule in entry.classes) or "none"
        lines.append(
            f"{entry.name}: cap {entry.cap}, enforcement {entry.enforcement}, "
            f"classes {classes} — state {entry.state_dir}, "
            f"journal {entry.journal or 'no carriage declared'}")
    lines.append(f"config: {config.source}")
    return _emit(ctx, Found(lines=lines, status="PASS",
                            fields={"resources": sorted(config.entries)}))


def queue_submit_cmd(ctx) -> tuple[str, dict]:
    args = ctx.args
    try:
        queue = _queue(ctx)
        record = queue.submit(
            title=args.title, submitted_by=args.by, job_class=args.job_class,
            command=getattr(args, "job_command", "") or "",
            cwd=getattr(args, "cwd", "") or "",
            issue=getattr(args, "issue", "") or "",
            door=getattr(args, "door", "") or "",
            priority=int(getattr(args, "priority", 0) or 0))
    except QueueRefusal as refusal:
        return _emit(ctx, Found(lines=[f"refused: {refusal}"], status="FAIL",
                                fields={"ok": False, "refusal": str(refusal)}))
    lines = [f"submitted {record['id']} to {queue.entry.name} ({record['status']})"]
    fields = {"ok": True, "job": record["id"], "resource": queue.entry.name}
    started = queue.admit()
    if started:
        lines.append(f"admitted: {', '.join(started)}")
    if getattr(args, "wait", False):
        code = queue.wait(record["id"], timeout=getattr(args, "timeout", None))
        outcome = (queue.record(record["id"]) or {}).get("status", "unknown")
        lines.append(f"wait: {outcome} (exit {code})")
        fields.update({"outcome": outcome, "exit_code": code})
        return _emit(ctx, Found(lines=lines, status="PASS" if code == 0 else "FAIL",
                                fields=fields))
    return _emit(ctx, Found(lines=lines, status="PASS", fields=fields))


def queue_status_cmd(ctx) -> tuple[str, dict]:
    queue = _queue(ctx)
    job = getattr(ctx.args, "job", "") or ""
    face = queue.status(job)
    if job:
        record = face.get("job")
        if record is None:
            return _emit(ctx, Found(lines=[face.get("unknown", "unknown job")],
                                    status="FAIL", fields={"ok": False}))
        lines = [f"{record['id']}: {record['status']} — {record['title']} "
                 f"(class {record['class']}, by {record['submitted_by']})"]
        if record.get("exit_code") is not None:
            lines.append(f"exit {record['exit_code']}")
        if record.get("reason"):
            lines.append(f"reason: {record['reason']}")
        return _emit(ctx, Found(lines=lines, status="PASS",
                                fields={"job": record["id"], "outcome": record["status"]}))
    counts = ", ".join(f"{k} {v}" for k, v in sorted(face["counts"].items())) or "no jobs"
    lines = [
        f"{face['resource']}: enforcement {face['enforcement']}, cap {face['cap']} — {counts}",
        f"running: {', '.join(face['running']) or 'none'}",
        f"waiting: {', '.join(face['waiting']) or 'none'}",
        f"journal: {face['journal']}",
    ]
    if face["carriage_error"]:
        lines.append(f"carriage error: {face['carriage_error']}")
    return _emit(ctx, Found(lines=lines, status="PASS",
                            fields={"resource": face["resource"], "counts": face["counts"]}))


def queue_wait_cmd(ctx) -> tuple[str, dict]:
    queue = _queue(ctx)
    job = ctx.args.job
    code = queue.wait(job, timeout=getattr(ctx.args, "timeout", None))
    record = queue.record(job)
    if record is None:
        return _emit(ctx, Found(lines=[f"unknown job {job} in the {queue.entry.name} queue"],
                                status="FAIL", fields={"ok": False, "exit_code": 2}))
    lines = [f"{job}: {record['status']} (exit {code})"]
    tail = int(getattr(ctx.args, "tail", 0) or 0)
    if tail:
        from pathlib import Path as _Path

        log = _Path(queue.entry.state_dir) / "logs" / f"{job}.log"
        if log.is_file():
            lines.extend(log.read_text(encoding="utf-8", errors="replace")
                         .splitlines()[-tail:])
    return _emit(ctx, Found(lines=lines, status="PASS" if code == 0 else "FAIL",
                            fields={"ok": code == 0, "job": job,
                                    "outcome": record["status"], "exit_code": code}))


def queue_run_cmd(ctx) -> tuple[str, dict]:
    queue = _queue(ctx)
    if not getattr(ctx.args, "serve", False):
        started = queue.admit()
        lines = [f"admitted: {', '.join(started)}" if started else "no jobs admitted"]
        return _emit(ctx, Found(lines=lines, status="PASS",
                                fields={"admitted": started}))
    interval = float(getattr(ctx.args, "interval", 2.0) or 2.0)
    ctx.out.append(f"runner standing on {queue.entry.name} (interval {interval}s)")
    try:
        while True:
            queue.admit()
            time.sleep(interval)
    except KeyboardInterrupt:
        return _emit(ctx, Found(lines=["runner stood down"], status="PASS", fields={}))


def queue_monitor_cmd(ctx) -> tuple[str, dict]:
    journal, _config = _journal_for(ctx)
    snapshot = monitor_snapshot(journal, getattr(ctx.args, "resource", "") or "")
    journal.close()
    return _emit(ctx, Found(lines=render_snapshot(snapshot), status="PASS",
                            fields={"resources": snapshot["resources"],
                                    "events_folded": snapshot["events_folded"]}))
