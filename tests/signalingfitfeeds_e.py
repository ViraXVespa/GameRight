from signalingfitfeeds_a import *  # noqa: F401,F403


def ghost_feed() -> dict:
    """The ghost specimen (GR #1697), live-shaped from the
    journal's own rows: the canary diag-page-1040, started
    on GameRight#1656 and finished against GameRight#1690 —
    a mis-keyed finish, flagged worker.orphan_finish in the
    act — beside the DepthDriver #1884 form (a finish, its
    duplicate, and the orphan flag standing as the item's
    latest work event), and one worker genuinely standing.
    The projection closes the canary whole (its rows key
    by desk and name), so the serve counts one worker; the
    page's fold must read the same one, list the same one,
    and stand neither ghost item on the board."""
    now = int(time.time())
    events: list[dict] = [
        {"type": "issue.opened", "occurred_at": now - 3000,
         "repo": "ViraXVespa/DepthDriver", "refs": {"issue": 1884},
         "summary": "Issue #1884 opened — "
                    "The orphan specimen"},
        _worker("DepthDriver", "w-orphan", "DepthDriver#1884",
                now - 2900),
        {"type": "worker.finished", "occurred_at": now - 1200,
         "sub_contact": "DepthDriver", "worker": "w-orphan",
         "refs": {"issue_ref": "DepthDriver#1884"},
         "summary": "worker finished"},
        {"type": "worker.finished", "occurred_at": now - 1190,
         "sub_contact": "DepthDriver", "worker": "w-orphan",
         "refs": {"issue_ref": "DepthDriver#1884"},
         "summary": "worker finished"},
        {"type": "worker.orphan_finish",
         "occurred_at": now - 1180,
         "sub_contact": "DepthDriver", "worker": "w-orphan",
         "refs": {"issue_ref": "DepthDriver#1884",
                  "form": "duplicate"},
         "summary": "worker orphan finish"},
        _worker("GameRight", "w-canary", "GameRight#1656",
                now - 2400),
        {"type": "worker.finished", "occurred_at": now - 600,
         "sub_contact": "GameRight", "worker": "w-canary",
         "refs": {"issue_ref": "GameRight#1690"},
         "summary": "worker finished"},
        {"type": "worker.orphan_finish", "occurred_at": now - 540,
         "sub_contact": "GameRight", "worker": "w-canary",
         "refs": {"issue_ref": "GameRight#1690",
                  "form": "mis-keyed"},
         "summary": "worker orphan finish"},
        _worker("GameRight", "w-standing", "GameRight#1701",
                now - 300),
    ]
    events.sort(key=lambda e: e["occurred_at"])
    return {"events": events, "served_at": now, "viewers": 1}


def grouped_workers_feed() -> dict:
    """The Workers grouping specimen (GR #1351, over
    #1453's marking): two workers standing open on one
    desk — one dispatched read-only, its started carrying
    the marking in its refs, and one unmarked, standing
    active by the record's own rule."""
    now = int(time.time())
    events = [
        _worker("GameRight", "w-active", "GameRight#2301",
                now - 900),
        _worker("GameRight", "w-reader", "GameRight#2302",
                now - 600, readonly=True),
    ]
    events.sort(key=lambda e: e["occurred_at"])
    return {"events": events, "served_at": now, "viewers": 1}


def _seq_event(seq, type_, at, **fields):
    ev = {
        "event_id": f"seq-{seq}",
        "type": type_,
        "occurred_at": at,
        "observed_at": at,
        "provenance": "reported",
        "source_key": f"seq:{seq}",
        "ingress": "script-reader",
        "sub_contact": None,
        "worker": None,
        "refs": {},
        "summary": type_,
        "repo": None,
        "seq": seq,
    }
    ev.update(fields)
    return ev


def staged_feed(small=False):
    """The sequence contract's window (#1223): events carry
    their journal seq, and the envelope's head stands as
    `latest`. The large form holds 2,600 events — a first
    slice of 1,500 cannot contain the worker whose start
    stands at seq 5, so its standing on the scene proves
    the backfill walked; the small form holds one worker's
    start in six events, for the delta specimen."""
    now = int(time.time())
    if small:
        events = [
            _seq_event(i, "issue opened", now - 600 + i,
                       repo="ViraXVespa/GameRight",
                       refs={"issue": 1222},
                       summary=f"ViraXVespa/GameRight#1222 filler {i}")
            for i in range(1, 6)
        ]
        events.append(_seq_event(
            6, "worker started", now - 300, worker="w-first",
            sub_contact="GameRight", summary="worker started",
            refs={"issue_ref": "GameRight#1223"}))
        return {"envelope": "signaling-journal/1",
                "served_at": now, "viewers": 1, "events": events}
    events = []
    for i in range(1, 2601):
        if i == 5:
            events.append(_seq_event(
                i, "worker started", now - 1100, worker="w-old",
                sub_contact="GameRight", summary="worker started",
                refs={"issue_ref": "GameRight#1223"}))
        elif i == 2595:
            events.append(_seq_event(
                i, "worker started", now - 120, worker="w-new",
                sub_contact="GameRight", summary="worker started",
                refs={"issue_ref": "GameRight#1222"}))
        else:
            events.append(_seq_event(
                i, "issue opened", now - 1200 + i // 3,
                repo="ViraXVespa/GameRight",
                refs={"issue": 4000 + i},
                summary=f"ViraXVespa/GameRight#{4000 + i} filler"))
    return {"envelope": "signaling-journal/1",
            "served_at": now, "viewers": 1, "events": events}
