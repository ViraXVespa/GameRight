from signalingfitfeeds_a import *  # noqa: F401,F403


def supply_shaped_feed() -> dict:
    """The supply specimens (#1178, #1179): one desk, five
    standing workers, none stating a phase. w-moved has its
    own movements past its start (an activity event under
    its own name, carrying a tool ref — never its item's
    ref), so the derived read stands it implement; w-fresh
    has only started, and reads gather; w-proving's issue
    carries a standing PR whose title names it, and reads
    prove. w-labelled carries a brief label and a reference
    both — its tag is the number alone. w-noref's record
    carries no reference at all, only a label in prose —
    its tag stands empty, the gap shown as a gap."""
    now = int(time.time())
    events = [
        _worker("GameRight", "w-moved", "GameRight#1178",
                now - 3000),
        {"type": "worker activity", "occurred_at": now - 2000,
         "sub_contact": "GameRight", "worker": "w-moved",
         "refs": {"tool": "exec", "tool_status": "completed"},
         "summary": "Completed: the movement the derivation reads"},
        _worker("GameRight", "w-proving", "GameRight#1181",
                now - 2800),
        {"type": "pr opened", "occurred_at": now - 1500,
         "repo": "ViraXVespa/GameRight", "refs": {"pr": 1199},
         "summary": "ViraXVespa/GameRight#1199 PR opened: "
                    "Land the cure (#1181)"},
        _worker("GameRight", "w-fresh", "GameRight#1179",
                now - 900),
    ]
    labelled = _worker("GameRight", "w-labelled",
                       "GameRight#1180", now - 2400)
    labelled["label"] = "Build the thing with the long label"
    events.append(labelled)
    noref = {"type": "worker started", "occurred_at": now - 2100,
             "sub_contact": "GameRight", "worker": "w-noref",
             "refs": {"issue_ref": ""},
             "label": "Fix WhatDwellsBelow #375"}
    events.append(noref)
    events.sort(key=lambda e: e["occurred_at"])
    return {"events": events, "served_at": now, "viewers": 1}


def feeder_pair_feed() -> dict:
    """The feeder-pair specimen (#1179): one piece of GPU
    work standing in the journal on two surfaces — the
    feeder's own movement keys it by its entry id under the
    submitting seat's name, and the queue poller's catch-up
    keys the same work by the running job's id under the
    feeder's name, both movements carrying the same
    feeder_entry. One work: one job, one tenant, one
    standing entry in the current-work list."""
    now = int(time.time())
    title = "DD #2340 corpus v2 re-standing: the machine pass"
    base = {"issue": "DepthDriver#2340", "job_title": title,
            "job_class": "productive",
            "feeder_entry": "entry-2340-r6"}
    events = [
        {"type": "gpu.job_queued", "occurred_at": now - 1200,
         "sub_contact": "DepthDriver HQ", "worker": "hq-seat",
         "refs": {**base, "job_id": "entry-2340-r6",
                  "queue_surface": "feeder"}},
        {"type": "gpu.job_queued", "occurred_at": now - 1100,
         "sub_contact": "DepthDriver HQ", "worker": "gpu-feeder",
         "refs": {**base, "job_id": "job-2340-r6",
                  "catch_up": True, "queue_surface": "running"}},
        {"type": "gpu.job_started", "occurred_at": now - 1000,
         "sub_contact": "DepthDriver HQ", "worker": "gpu-feeder",
         "refs": {**base, "job_id": "job-2340-r6"}},
    ]
    return {"events": events, "served_at": now, "viewers": 1}


def numberless_job_feed() -> dict:
    """The numberless specimen (#1425): one desk, three
    workers. w-probe holds a queue job whose record carries
    no issue — the sshd probe's shape: the job's own title
    stands in the record, and its label in the work-in-hand
    list is that title. w-untitled holds a job with no
    title either: its label names its kind plainly.
    w-numbered holds an ordinary issue, its label the repo
    and number as ever. No "#null" stands anywhere."""
    now = int(time.time())
    events = [
        {"type": "worker started", "occurred_at": now - 900,
         "sub_contact": "GameRight", "worker": "w-probe",
         "refs": {"job_id": "job-probe-1",
                  "job_title": "sshd log probe for GR #1315"},
         "summary": "Worker started"},
        {"type": "worker started", "occurred_at": now - 800,
         "sub_contact": "GameRight", "worker": "w-untitled",
         "refs": {"job_id": "job-untitled-1"},
         "summary": "Worker started"},
        _worker("GameRight", "w-numbered", "GameRight#1425",
                now - 700),
    ]
    events.sort(key=lambda e: e["occurred_at"])
    return {"events": events, "served_at": now, "viewers": 1}


def stale_shaped_feed() -> dict:
    """The stale specimen (GR #1365): one desk with a live
    worker and a worker whose started stands three hours
    behind the feed's head with no movement since — past
    the stale age, twice over — and, on a second desk, a
    machinery identity whose standing comes only from a
    queue job still running. Three standings stand open;
    the monitors' worker count is the live desk worker
    alone: the job holder is machinery, not a seat, and
    the stale worker stands in the graph aged, not in the
    count as running."""
    now = int(time.time())

    def ev(seq, type_, at, **fields):
        base = {
            "event_id": f"stale-{seq}",
            "type": type_,
            "occurred_at": at,
            "observed_at": at,
            "provenance": "reported",
            "source_key": f"stale:{seq}",
            "source_hash": "",
            "ingress": "script-reader",
            "sub_contact": None,
            "worker": None,
            "refs": {},
            "summary": type_,
            "repo": None,
            "seq": seq,
        }
        base.update(fields)
        return base

    events = [
        ev(1, "worker started", now - 3 * 3600, worker="w-stale",
           sub_contact="GameRight",
           refs={"issue_ref": "GameRight#1255"},
           summary="worker started"),
        ev(2, "gpu.job_started", now - 1500, worker="gpu-feeder",
           sub_contact="DepthDriver HQ",
           refs={"job_id": "job-1365",
                 "job_title": "a long render",
                 "issue": "DepthDriver#2340"},
           summary="gpu.job_started"),
        ev(3, "worker started", now - 300, worker="w-live",
           sub_contact="GameRight",
           refs={"issue_ref": "GameRight#1365"},
           summary="worker started"),
    ]
    return {"events": events, "served_at": now, "viewers": 1}


def readonly_shaped_feed() -> dict:
    """The read-only specimen (GR #1455): one desk with
    two workers standing side by side — an audit worker
    whose started carries the read-only standing on its
    refs (the marking GR #1453 put there), and a build
    worker whose started carries no marking. The first
    draws hollow, the second filled: the page
    distinguishes only what the data marks, and an
    unmarked worker draws as a write worker."""
    now = int(time.time())

    def ev(seq, type_, at, **fields):
        base = {
            "event_id": f"ro-{seq}",
            "type": type_,
            "occurred_at": at,
            "observed_at": at,
            "provenance": "reported",
            "source_key": f"ro:{seq}",
            "source_hash": "",
            "ingress": "script-reader",
            "sub_contact": None,
            "worker": None,
            "refs": {},
            "summary": type_,
            "repo": None,
            "seq": seq,
        }
        base.update(fields)
        return base

    events = [
        ev(1, "worker started", now - 600, worker="w-audit",
           sub_contact="GameRight",
           refs={"issue_ref": "GameRight#1455",
                 "readonly": True},
           summary="worker started"),
        ev(2, "worker started", now - 500, worker="w-build",
           sub_contact="GameRight",
           refs={"issue_ref": "GameRight#1456"},
           summary="worker started"),
    ]
    return {"events": events, "served_at": now, "viewers": 1}
