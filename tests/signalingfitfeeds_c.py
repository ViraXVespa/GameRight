from signalingfitfeeds_a import *  # noqa: F401,F403


def gap_shaped_feed() -> dict:
    """The gapped-reconstruction specimen (GR #1478): three
    desk workers stand open over two desks — two on
    GameRight, one on DepthDriver — and the state counts
    all three over both desks. The record the page holds
    in the test (the holder's gap) carries two of the
    three in its counts but not in its subjects: the
    reconstruction class the Author's "down to two
    workers" read stood in (2026-12-19 — the page said 2
    over a state counting 13), where the page's held
    subjects understated the state its counts carried."""
    now = int(time.time())

    def ev(seq, type_, at, **fields):
        base = {
            "event_id": f"gap-{seq}",
            "type": type_,
            "occurred_at": at,
            "observed_at": at,
            "provenance": "reported",
            "source_key": f"gap:{seq}",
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
        ev(1, "worker started", now - 900, worker="w-one",
           sub_contact="GameRight",
           refs={"issue_ref": "GameRight#1478"},
           summary="worker started"),
        ev(2, "worker started", now - 800, worker="w-two",
           sub_contact="GameRight",
           refs={"issue_ref": "GameRight#1478"},
           summary="worker started"),
        ev(3, "worker started", now - 700, worker="w-three",
           sub_contact="DepthDriver",
           refs={"issue_ref": "DepthDriver#1478"},
           summary="worker started"),
    ]
    return {"events": events, "served_at": now, "viewers": 1}


def lane_gap_feed() -> dict:
    """The lane's no-issue case (#1241): a tenant whose
    queue record states no issue, and a staged job whose
    record states one. The tenant's tag stands empty — the
    gap shown as a gap — and the flyout states the case in
    words; the staged point carries its number like the
    rest of the graph."""
    now = int(time.time())
    events = [
        {"type": "gpu.job_started", "occurred_at": now - 900,
         "refs": {"job_id": "job-unlinked",
                  "job_title": "An unlinked GPU piece",
                  "job_class": "productive"}},
        {"type": "gpu.job_queued", "occurred_at": now - 800,
         "refs": {"job_id": "job-linked",
                  "job_title": "A linked GPU piece",
                  "job_class": "productive",
                  "issue": "DepthDriver#2355"}},
    ]
    return {"events": events, "served_at": now, "viewers": 1}


def prefixing_feed() -> dict:
    """The card's remainder specimen (#1271): one worker
    whose label is the opening of its line, and one whose
    label and line differ. The first card shows the opening
    once and the remainder after it; the second shows both
    whole."""
    now = int(time.time())
    prefix = _worker(
        "GameRight", "w-prefix", "GameRight#1271", now - 600,
        line="DD #2340 smoke corpus v2 BAR RUN: 15 specimens")
    prefix["label"] = "DD #2340 smoke corpus v2 BAR RUN"
    distinct = _worker(
        "GameRight", "w-differ", "GameRight#1270", now - 500,
        line="The line says something else")
    distinct["label"] = "A different label"
    return {"events": [prefix, distinct],
            "served_at": now, "viewers": 1}


def restating_feed() -> dict:
    """The card's one-saying specimen (#1242): one worker
    whose current activity restates its viewer line word
    for word, and one whose activity says something the
    line does not. The first card shows the text once; the
    second keeps its "Now:" line."""
    now = int(time.time())
    events = [
        _worker("GameRight", "w-echo", "GameRight#1242", now - 600,
                line="Tuning the bar run"),
        {"type": "worker activity", "occurred_at": now - 300,
         "sub_contact": "GameRight", "worker": "w-echo",
         "summary": "Tuning the bar run"},
        _worker("GameRight", "w-distinct", "GameRight#1241",
                now - 600, line="Tuning the bar run"),
        {"type": "worker activity", "occurred_at": now - 300,
         "sub_contact": "GameRight", "worker": "w-distinct",
         "summary": "Edited the cure in"},
    ]
    return {"events": events, "served_at": now, "viewers": 1}


def directed_feed() -> dict:
    """One standing worker, and one direction already in
    the journal (#1082): the Author directed the GameRight
    desk at this very work two minutes ago — recorded
    before any viewing, while the mode stands off, so it
    stands nowhere on the page, and no viewing the page
    serves stands under the mode to retro-show it
    (#1449)."""
    now = int(time.time())
    events = [
        _worker("GameRight", "w-standing", "GameRight#1082",
                now - 900, line="Building the livestream mode"),
        {"type": "principal.directed", "event_id": "dir-old",
         "occurred_at": now - 120, "sub_contact": "GameRight",
         "refs": {"issue_ref": "GameRight#1082"},
         "line": "Take the rename chain next, ahead of the sweep",
         "line_source": "authored",
         "summary": "The Author directed GameRight at GameRight#1082"},
    ]
    events.sort(key=lambda e: e["occurred_at"])
    return {"events": events, "served_at": now, "viewers": 1}


def live_shaped_feed(tall: int = 14) -> dict:
    """A live-shaped set: several desks, one tall column, the
    GPU branch standing, authored movement lines."""
    now = int(time.time())
    events: list[dict] = []
    words = ["alpha", "bravo", "charlie", "delta", "echo", "foxtrot",
             "golf", "hotel", "india", "juliet", "kilo", "lima",
             "mike", "november", "oscar", "papa", "quebec", "romeo",
             "sierra", "tango", "uniform", "victor", "whiskey", "xray"]
    for i in range(tall):
        events.append(_worker(
            "DepthDriver HQ", f"dd-w{i + 1}", f"DepthDriver#{2401 + i}",
            now - 3000 + i * 60,
            line=f"DepthDriver {words[i % len(words)]} work is moving"
            if i % 4 == 0 else None))
    for i in range(5):
        events.append(_worker(
            "GameRight", f"gr-w{i + 1}", f"GameRight#{1001 + i}",
            now - 2000 + i * 60,
            line="GameRight harness work is moving" if i == 0 else None))
    events.append({
        "type": "pr.opened", "occurred_at": now - 900,
        "repo": "ViraXVespa/WhatDwellsBelow", "refs": {"pr": 382},
        "summary": "ViraXVespa/WhatDwellsBelow#382 PR opened: "
                   "The hub's standing work"})
    events.append({
        "type": "gpu.job_started", "occurred_at": now - 1500,
        "refs": {"job_id": "job-tenant",
                 "job_title": "DepthDriver mesh pass for the contest store",
                 "job_class": "productive", "issue": "DepthDriver#2340"}})
    for i in range(3):
        events.append({
            "type": "gpu.job_queued", "occurred_at": now - 1400 + i * 60,
            "refs": {"job_id": f"job-staged-{i + 1}",
                     "job_title": f"Staged GPU piece {i + 1}",
                     "job_class": "productive",
                     "issue": f"DepthDriver#{2350 + i}"}})
    events.sort(key=lambda e: e["occurred_at"])
    return {"events": events, "served_at": now, "viewers": 3}


def wide_shaped_feed() -> dict:
    """A wide, short set: many desks, one worker each — the
    fit is width-bound in portrait and height-bound turned,
    so a viewport change moves the scale by construction."""
    now = int(time.time())
    desks = [("DepthDriver HQ", "DepthDriver#2401"),
             ("GameRight", "GameRight#1001"),
             ("WDB hub", "WhatDwellsBelow#501"),
             ("Marketing", "GameRight#1002"),
             ("The Critic", "GameRight#1003"),
             ("Grok", "GameRight#1004"),
             ("Man on the Street", "GameRight#1005")]
    events = [
        _worker(name, f"w-{i}", ref, now - 1000 + i * 60,
                line=f"{name} work is moving" if i < 2 else None)
        for i, (name, ref) in enumerate(desks)
    ]
    events.append({
        "type": "gpu.job_started", "occurred_at": now - 500,
        "refs": {"job_id": "job-tenant", "job_title": "A GPU piece",
                 "job_class": "productive", "issue": "DepthDriver#2340"}})
    events.sort(key=lambda e: e["occurred_at"])
    return {"events": events, "served_at": now, "viewers": 1}
