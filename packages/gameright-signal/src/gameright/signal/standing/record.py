from __future__ import annotations
import json
import time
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
from .vocabulary import WORKER_SILENCE_SECONDS, _DB
from .figures import _figures


def read_record(db, *, postgres: bool, now: float | None = None) -> tuple[int, dict]:
    """The page's record from the standing rows. No events scan."""
    c = _DB(db, postgres)
    moment = time.time() if now is None else float(now)
    census = c.one(
        "SELECT events_total, head_seq, last_type, last_at"
        " FROM journal_census WHERE id = 1"
    )
    total = int(census[0]) if census else 0
    head = int(census[1]) if census else 0
    last_type = str(census[2] or "") if census else ""
    last_at = census[3] if census else None
    # The flag stops (GR #1693), read off their own rows:
    # a stopped seat's record carries its stop — the species,
    # the act blocked, the tree, the moment — in the fold's
    # own shape, so the two derivations of the one record
    # state the stop identically.
    flag_stops = {
        r[0]: {"species": r[1], "act": r[2], "tree": r[3], "at": r[4]}
        for r in c.all(
            "SELECT wkey, species, act, tree, at"
            " FROM standing_flag_stops"
        )
    }
    workers = {}
    by_desk: dict[str, list[str]] = {}
    for row in c.all(
        "SELECT wkey, desk, name, open, last_at, line, activity, label,"
        " open_item, items, readonly FROM standing_workers ORDER BY wkey"
    ):
        try:
            item_keys = list(json.loads(row[9] or "[]"))
        except (TypeError, ValueError):
            item_keys = []
        workers[row[0]] = {
            "key": row[0],
            "desk": row[1],
            "name": row[2],
            "shade": 58,
            "open": bool(row[3]),
            "jobHolder": False,
            "readonly": bool(row[10]),
            "flagStop": flag_stops.get(row[0]),
            "runtimeDead": False,
            "runtimeSeen": False,
            "stale": False,
            "staleSince": None,
            "openItem": row[8],
            "statedPhase": "",
            "statedDoor": "",
            "lifecycles": {},
            "last": row[4],
            "items": item_keys,
            "face": {
                "label": row[7] or "",
                "line": row[5] or "",
                "activity": row[6] or "",
                "screen": "",
                "screenStatus": "",
                "screenAt": 0.0,
                "lastMove": row[4],
            },
            "scanRef": "",
            "sortStart": 0.0,
            "directPastStart": False,
        }
        by_desk.setdefault(row[1], []).append(row[0])
    desks = {}
    for name, last in c.all(
        "SELECT name, last_at FROM standing_desks ORDER BY name"
    ):
        desks[name] = {
            "name": name,
            "style": desk_style(name),
            "workers": by_desk.get(name, []),
            "last": last,
        }
    items = {}
    for row in c.all(
        "SELECT ikey, repo, number, kind, url, title, desk, worker,"
        " line, work_type, work_at FROM standing_items ORDER BY ikey"
    ):
        work = None
        if row[9]:
            work = {"type": row[9], "occurred_at": row[10]}
        items[row[0]] = {
            "key": row[0],
            "repo": row[1],
            "number": row[2],
            "kind": row[3],
            "url": row[4] or "",
            "title": row[5] or "",
            "latest": None,
            "workLatest": work,
            "prState": "",
            "desk": row[6],
            "worker": row[7],
            "line": row[8] or "",
            "lineSource": "",
            "jobStartedAt": None,
        }
    fired = [
        {
            "key": tkey,
            "repo": repo,
            "at": at,
            "outcome": outcome or "delivered",
            "detail": detail or "",
        }
        for tkey, repo, at, outcome, detail in c.all(
            "SELECT tkey, repo, at, outcome, detail"
            " FROM standing_triggers ORDER BY at"
        )
    ]
    kinds = [
        {"type": t, "count": int(n)}
        for t, n in c.all(
            "SELECT type, n FROM standing_kinds ORDER BY n DESC, type LIMIT 6"
        )
    ]
    gpu = read_gpu(c)
    # The record's derivations (GR #1690): the figures the
    # fold computed and this build read as constants — the
    # journal's trailing hour, the job holders, the stale
    # aging — derived here from the rows and the log's own
    # head, in the fold's own rules (statefold's counts and
    # _apply_stale, journal_evidence's hour). The corpus
    # head is the log's latest movement, as the fold reads
    # it: the figures are functions of the record's
    # contents, the same in every form that builds the
    # record over the same log.
    head_row = c.one("SELECT MAX(occurred_at) FROM events")
    head_at = (
        float(head_row[0])
        if head_row and head_row[0] is not None else None
    )
    last_hour = 0
    if head_at is not None:
        row = c.one(
            "SELECT COUNT(*) FROM events WHERE occurred_at >= ?",
            (head_at - 3600.0,),
        )
        last_hour = int(row[0]) if row else 0
    gpu_jobs = gpu.get("jobs") or {}
    for w in workers.values():
        if not w["open"] or w["desk"] in HOUSE_DESKS:
            continue
        # The fold's job holder: an open worker standing
        # on a job item, under no house desk — machinery,
        # whose standing is the chain's. The job item
        # stands on the channel's own job set where the
        # channel carries it, else on its latest movement
        # not being terminal (statefold._job_item_stands).
        keys = list(w["items"])
        if w["openItem"] and w["openItem"] not in keys:
            keys.append(w["openItem"])
        for key in keys:
            item = items.get(key)
            if item is None or item["kind"] != "job":
                continue
            job_key = key[4:] if key.startswith("job:") else key
            job = gpu_jobs.get(job_key)
            if job is not None:
                stands = job.get("status") in ("queued", "running")
            else:
                work = item.get("workLatest") or {}
                stands = type_class(work.get("type")) != "terminal"
            if stands:
                w["jobHolder"] = True
                break
    stale_count = 0
    for w in workers.values():
        if not w["open"] or w["jobHolder"] or w["last"] is None:
            continue
        if w["flagStop"]:
            # A stopped worker never ages stale (GR #1693):
            # its silence is the named state on its record,
            # not an absence — the stop explains it, and the
            # stale figure counts only the unexplained.
            continue
        # The fold's stale aging, the silent clause: the
        # standing record carries no runtime sighting, so
        # an open worker whose last movement stands more
        # than the stale age behind the corpus head is
        # stale, with staleSince its last movement.
        if head_at is not None and (
            head_at - float(w["last"]) > STALE_AGE_SECONDS
        ):
            w["stale"] = True
            w["staleSince"] = w["last"]
            stale_count += 1
    # The worker-silence measure (GR #1690): worker
    # traffic's latest movement, read off the standing
    # rows, against the log's own head — and the named
    # silent state, which stands only while the journal
    # itself still moves (its latest movement inside the
    # same bound): an absence read off the one source.
    worker_last = max(
        (float(w["last"]) for w in workers.values()
         if w["last"] is not None),
        default=None,
    )
    silent_seconds = (
        head_at - worker_last
        if head_at is not None and worker_last is not None else None
    )
    journal_fresh = (
        head_at is not None and last_at is not None
        and head_at - float(last_at) <= WORKER_SILENCE_SECONDS
    )
    worker_silent = bool(journal_fresh and (
        worker_last is None
        or (silent_seconds is not None
            and silent_seconds > WORKER_SILENCE_SECONDS)
    ))
    record = {
        "items": items,
        "workers": workers,
        "desks": desks,
        "gpu": gpu,
        "triggers": {"fired": fired, "webhooks": {}, "reported": None},
        "counts": {
            "desks": len(desks),
            "workers": sum(
                1 for w in workers.values()
                if w["open"] and not w["jobHolder"] and not w["stale"]
                and not w["flagStop"]
            ),
            "jobHolders": sum(
                1 for w in workers.values()
                if w["open"] and w["jobHolder"]
            ),
            "workersStale": stale_count,
            # The flag-stop figure (GR #1693): the stopped
            # stand counted as what they are — not working,
            # not vanished — beside the running figure, in
            # the fold's own form (_apply_flag_stops).
            "workersFlagStopped": sum(
                1 for w in workers.values()
                if w["open"] and not w["jobHolder"] and w["flagStop"]
            ),
        },
        "windowEvents": total,
        "journal": {
            "total": total,
            "window": total,
            "lastHour": last_hour,
            "latest": (
                {"type": last_type, "at": last_at} if last_type else None
            ),
            "kinds": kinds,
            "workerLastAt": worker_last,
            "workerSilentSeconds": silent_seconds,
            "workerSilent": worker_silent,
        },
        "figures": _figures(c, moment),
    }
    return head, record
