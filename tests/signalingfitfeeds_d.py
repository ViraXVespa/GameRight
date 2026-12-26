from signalingfitfeeds_a import *  # noqa: F401,F403


def convening_feed(convened: bool) -> dict:
    """The convening specimen (GR #1350): four desks, each
    with a worker of its own on its own work — and, while
    the convening stands, a second worker holding one
    shared proceeding (Theoviralogy#8) open alongside the
    other desks' workers on the same proceeding. In the
    dissolved form the convening workers' lifecycles on
    the proceeding stand finished; the desks' own work
    stands untouched in both."""
    now = int(time.time())
    desks = [("DepthDriver", "DepthDriver#2401"),
             ("GameRight", "GameRight#1001"),
             ("WhatDwellsBelow", "WhatDwellsBelow#501"),
             ("Marketing", "GameRight#1002")]
    events: list[dict] = []
    for i, (name, ref) in enumerate(desks):
        events.append(_worker(
            name, f"w-own-{i}", ref, now - 2000 + i * 60,
            line=f"{name} work is moving" if i == 0 else None))
        events.append(_worker(
            name, f"w-conv-{i}", "Theoviralogy#8",
            now - 1500 + i * 60))
        if not convened:
            events.append({
                "type": "worker finished",
                "occurred_at": now - 300 + i * 10,
                "sub_contact": name, "worker": f"w-conv-{i}",
                "refs": {"issue_ref": "Theoviralogy#8"}})
    events.sort(key=lambda e: e["occurred_at"])
    return {"events": events, "served_at": now, "viewers": 1}


def convening_never_feed() -> dict:
    """The convening specimen's control (GR #1350): the
    same four desks with the same work of their own, and
    the convening workers never present at all — the
    standing set the dissolved scene must read back to,
    place for place."""
    now = int(time.time())
    desks = [("DepthDriver", "DepthDriver#2401"),
             ("GameRight", "GameRight#1001"),
             ("WhatDwellsBelow", "WhatDwellsBelow#501"),
             ("Marketing", "GameRight#1002")]
    events = [
        _worker(name, f"w-own-{i}", ref, now - 2000 + i * 60,
                line=f"{name} work is moving" if i == 0 else None)
        for i, (name, ref) in enumerate(desks)
    ]
    events.sort(key=lambda e: e["occurred_at"])
    return {"events": events, "served_at": now, "viewers": 1}


def working_shaped_feed() -> dict:
    """The current-work panel's specimen (#1081): two open
    workers — one carrying its own authored line and a
    stated phase, one with neither, standing by the
    reference its record carries — and one finished worker,
    who stands nowhere on the page."""
    now = int(time.time())
    events = [
        _worker("GameRight", "w-lined", "GameRight#1081",
                now - 1200, line="Building the current-work view",
                phase="prove"),
        _worker("DepthDriver HQ", "w-plain", "DepthDriver#2401",
                now - 900),
        _worker("GameRight", "w-done", "GameRight#1079",
                now - 600),
        {"type": "worker finished", "occurred_at": now - 300,
         "sub_contact": "GameRight", "worker": "w-done",
         "refs": {"issue_ref": "GameRight#1079"}},
    ]
    events.sort(key=lambda e: e["occurred_at"])
    return {"events": events, "served_at": now, "viewers": 1}


def figures_hour_feed() -> dict:
    """Hand-counted movement inside the last hour: 2 issues
    opened, 1 PR opened, 1 PR merged, 3 workers started,
    1 worker finished — the feed whose movement would have
    filled both tile rows, standing as the no-tiles
    specimen's input after the batch (#1165)."""
    now = int(time.time())
    events: list[dict] = []
    for i in range(2):
        events.append({
            "type": "issue.opened", "occurred_at": now - 1500 + i * 60,
            "repo": "ViraXVespa/GameRight",
            "refs": {"issue": 2101 + i},
            "summary": f"ViraXVespa/GameRight#{2101 + i} Issue opened: "
                       "A specimen piece of work"})
    events.append({
        "type": "pr.opened", "occurred_at": now - 1200,
        "repo": "ViraXVespa/GameRight", "refs": {"pr": 1201},
        "summary": "ViraXVespa/GameRight#1201 PR opened: "
                   "A specimen change"})
    events.append({
        "type": "pr.merged", "occurred_at": now - 1100,
        "repo": "ViraXVespa/GameRight", "refs": {"pr": 1200},
        "summary": "ViraXVespa/GameRight#1200 PR merged: "
                   "A specimen landing"})
    for i in range(3):
        events.append(_worker("GameRight", f"w-fig{i + 1}",
                              f"GameRight#{2201 + i}",
                              now - 900 + i * 60))
    events.append({
        "type": "worker finished", "occurred_at": now - 300,
        "sub_contact": "GameRight", "worker": "w-fig3",
        "refs": {"issue_ref": "GameRight#2203"}})
    events.sort(key=lambda e: e["occurred_at"])
    return {"events": events, "served_at": now, "viewers": 1}


def figures_day_feed() -> dict:
    """Hand-counted movement in the last day and none in
    the last hour (#1081): the row falls back to the day
    together — 12 issues opened (0.5 an hour), 24 PRs
    opened (1 an hour), 48 PRs merged (2 an hour), 12
    workers started (0.5 an hour), none finished (0)."""
    now = int(time.time())
    at = now - 3 * 3600
    events: list[dict] = []
    for i in range(12):
        events.append({
            "type": "issue.opened", "occurred_at": at + i * 30,
            "repo": "ViraXVespa/GameRight",
            "refs": {"issue": 3101 + i},
            "summary": f"ViraXVespa/GameRight#{3101 + i} Issue opened: "
                       "A specimen piece of work"})
    for i in range(24):
        events.append({
            "type": "pr.opened", "occurred_at": at + i * 30,
            "repo": "ViraXVespa/GameRight", "refs": {"pr": 3201 + i},
            "summary": f"ViraXVespa/GameRight#{3201 + i} PR opened: "
                       "A specimen change"})
    for i in range(48):
        events.append({
            "type": "pr.merged", "occurred_at": at + i * 30,
            "repo": "ViraXVespa/GameRight", "refs": {"pr": 3301 + i},
            "summary": f"ViraXVespa/GameRight#{3301 + i} PR merged: "
                       "A specimen landing"})
    for i in range(12):
        events.append(_worker("GameRight", f"w-day{i + 1}",
                              f"GameRight#{3401 + i}", at + i * 30))
    events.sort(key=lambda e: e["occurred_at"])
    return {"events": events, "served_at": now, "viewers": 1}


def board_shaped_feed() -> dict:
    """The Board panel's specimen (GR #1351): four items
    standing in the journal's window — an open issue a
    worker holds, an open issue nobody holds, an issue
    closed inside the hour, and a PR merged inside the
    hour, the merge the newest movement of the four."""
    now = int(time.time())
    repo = "ViraXVespa/GameRight"
    events: list[dict] = [
        {"type": "issue.opened", "occurred_at": now - 3000,
         "repo": repo, "refs": {"issue": 2403},
         "summary": "Issue #2403 opened — "
                    "The closed specimen"},
        {"type": "pr.opened", "occurred_at": now - 2000,
         "repo": repo, "refs": {"pr": 2404},
         "summary": "PR #2404 opened — "
                    "The merged specimen"},
        {"type": "issue.opened", "occurred_at": now - 1500,
         "repo": repo, "refs": {"issue": 2401},
         "summary": "Issue #2401 opened — "
                    "The held specimen"},
        _worker("GameRight", "w-board", "GameRight#2401",
                now - 1400),
        {"type": "issue.opened", "occurred_at": now - 1300,
         "repo": repo, "refs": {"issue": 2402},
         "summary": "Issue #2402 opened — "
                    "The waiting specimen"},
        {"type": "issue.closed", "occurred_at": now - 1200,
         "repo": repo, "refs": {"issue": 2403},
         "summary": "Issue #2403 closed — "
                    "The closed specimen"},
        {"type": "pr.merged", "occurred_at": now - 600,
         "repo": repo, "refs": {"pr": 2404},
         "summary": "PR #2404 merged — "
                    "The merged specimen"},
    ]
    events.sort(key=lambda e: e["occurred_at"])
    return {"events": events, "served_at": now, "viewers": 1}
