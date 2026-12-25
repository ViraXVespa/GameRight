from __future__ import annotations
import re
from .fold import Fold
from .lifecycle import gpu_section
from .desks import item_ref
from .vocabulary import norm_type, ts_ms


_SCAFFOLD_LABEL = re.compile(r"^TASK\s*\([^)]*\)\s*:?\s*$", re.IGNORECASE)


_TURN_STATES = {"nothing_to_do"}


def _mini(event: dict | None) -> dict | None:
    """An item's standing movement as the page reads it: its
    type and its moment — the only fields of latest /
    workLatest any view consumes."""
    if event is None:
        return None
    return {"type": event.get("type"),
            "occurred_at": event.get("occurred_at")}


def _worker_start(w: dict):
    """The page's workerStart: the earliest standing
    started's moment from the worker's lifecycles, or its
    open job's start, else None."""
    start = None
    for lc in w["lifecycles"].values():
        if lc["last"] == "worker started" and lc["startedAt"] and \
                (start is None or lc["startedAt"] < start):
            start = lc["startedAt"]
    if start is not None:
        return start
    cur = w["open_item"] if w["open"] else None
    if cur is not None and cur["kind"] == "job":
        return cur["job_started_min"]
    return None


def _worker_sort_start(w: dict) -> float:
    """The page's workerSortStart: any lifecycle's earliest
    stated start, else the first direct movement's moment,
    else 0 — a place derived from identity, never arrival."""
    start = None
    for lc in w["lifecycles"].values():
        if lc["startedAt"] and (start is None or lc["startedAt"] < start):
            start = lc["startedAt"]
    if start is not None:
        return start
    if w["direct"]:
        return ts_ms(w["direct"][0].get("occurred_at"))
    return 0.0


def _worker_scan_ref(w: dict) -> str:
    """The reference scan of workerRef: the newest reference
    the worker's own movements carry, read backwards — a
    desk-emitted lifecycle names its issue in refs, and that
    is the record's own word for the work."""
    for e in reversed(w["direct"]):
        r = item_ref(e)
        if r is not None and r["kind"] != "job" and r["repo"] and \
                r["number"] is not None:
            return f"{r['repo']} #{r['number']}"
    return ""


def _worker_face(w: dict) -> dict:
    """The direct-derived fields of the page's workerFace:
    the newest stated label (a scaffolding label refused, as
    the face refuses it), the newest authored-or-derived
    line, the newest real activity (a turn-state is an
    absence, never an act), the newest screen text with its
    status and moment, and the last movement's moment. The
    face's item-dependent half (its name, its line fallback)
    stays the page's, run over the standing records."""
    label = ""
    line = ""
    activity = ""
    screen = ""
    screen_status = ""
    screen_at = 0.0
    last_move = None
    last_move_ms = 0.0
    for e in w["direct"]:
        if e.get("label") and not _SCAFFOLD_LABEL.match(
                str(e["label"]).strip()):
            label = e["label"]
        if e.get("line"):
            line = e["line"]
        at = ts_ms(e.get("occurred_at"))
        if at > last_move_ms:
            last_move_ms = at
            last_move = e.get("occurred_at")
        n = norm_type(e.get("type"))
        if n == "worker activity" and \
                str(e.get("summary") or "").strip() not in _TURN_STATES:
            activity = e.get("summary") or ""
        if n == "worker screen":
            screen = e.get("summary") or ""
            screen_status = (e.get("refs") or {}).get("screen_status") or ""
            screen_at = at
    return {"label": label, "line": line, "activity": activity,
            "screen": screen, "screenStatus": screen_status,
            "screenAt": screen_at, "lastMove": last_move}


def _worker_record(w: dict) -> dict:
    start = _worker_start(w)
    past_start = False
    if start is not None:
        past_start = any(
            ts_ms(e.get("occurred_at")) > start and
            norm_type(e.get("type")) != "worker started"
            for e in w["direct"])
    return {
        "key": w["key"], "desk": w["desk"], "name": w["name"],
        "shade": w["shade"], "open": w["open"],
        "jobHolder": w["job_holder"],
        "readonly": w["readonly"],
        "flagStop": w.get("flag_stop"),
        "runtimeDead": bool(w.get("runtime_dead")),
        "runtimeSeen": bool(w.get("runtime_seen")),
        "stale": False, "staleSince": None,
        "openItem": w["open_item"]["key"] if w["open_item"] else None,
        "statedPhase": w["stated_phase"], "statedDoor": w["stated_door"],
        "lifecycles": {lk: dict(lc) for lk, lc in w["lifecycles"].items()},
        "last": w["last"],
        "items": [item["key"] for item in w["items"]],
        "face": _worker_face(w),
        "scanRef": _worker_scan_ref(w),
        "sortStart": _worker_sort_start(w),
        "directPastStart": past_start,
    }


def _item_record(item: dict) -> dict:
    return {
        "key": item["key"], "repo": item["repo"],
        "number": item["number"], "kind": item["kind"],
        "url": item["url"], "title": item["title"],
        "latest": _mini(item["latest"]),
        "workLatest": _mini(item["work_latest"]),
        "prState": item["pr_state"], "desk": item["desk"],
        "worker": item["worker"], "line": item["line"],
        "lineSource": item["line_source"],
        "jobStartedAt": item["job_started_min"],
    }


def _gpu_record(fold: Fold) -> dict:
    return gpu_section(fold.gpu_jobs, fold.gpu_idle, fold.gpu_read)


def serialize_subjects(fold: Fold) -> dict:
    """The state record's subjects: items, workers, desks and
    the GPU channel, keyed as the page's maps are keyed."""
    return {
        "items": {key: _item_record(item)
                  for key, item in fold.items.items()},
        "workers": {key: _worker_record(w)
                    for key, w in fold.workers.items()},
        "desks": {name: {"name": d["name"], "style": d["style"],
                         "workers": [w["key"] for w in d["workers"]],
                         "last": d["last"]}
                  for name, d in fold.desks.items()},
        "gpu": _gpu_record(fold),
    }
