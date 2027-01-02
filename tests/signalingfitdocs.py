"""The signaling fit suite's worlds, stated as the
bindings documents the read layer serves (GR #3214).

The retired kit stated its worlds as journal events and
translated them into the document; the journal life the
translation served is retired whole, so the suite's
fixtures now state the document itself, in the shapes
the read layer's views state (standing_scene_workers,
the Board's panels, standing_queue_lanes,
standing_work_window, standing_triggers, the enrolments,
the notices, the flow, the series). Every row is stated
in the view's own fields — the translation derives
nothing, and neither do these fixtures.
"""
from __future__ import annotations

import time
from datetime import datetime, timezone


def _iso(seconds: float) -> str:
    return datetime.fromtimestamp(
        seconds, timezone.utc).isoformat()


def _base(now: float) -> dict:
    return {
        "envelope": "signaling-state/1",
        "presentation": {"generation": _iso(now)},
        "state": {
            "workers": [], "issues": [], "pull_requests": [],
            "flag_stops": [], "triggers": [], "queue": [],
            "work_records": [], "conditions": [],
            "condition_kinds": [], "corrections": [],
            "correction_kinds": [], "figures": [],
            "flow": [], "enrolments": [],
            "surface_activity": [], "presence": [],
            "notices": [],
            "extents": {"workers": 0, "desks": 0, "stopped": 0},
        },
        "served_at": now,
        "viewers": 1,
        "view_scope": None,
        "series": {"t0": (now - 600) * 1000, "t1": now * 1000,
                   "pts": []},
    }


def _desk(wid, name, last, stale=False):
    return {"id": wid, "name": name, "kind": "desk",
            "standing": "open", "parent_id": None,
            "desk_name": name, "current_item": None,
            "last_movement": _iso(last), "stale": stale,
            "stale_since": _iso(last) if stale else None,
            "quiet_kind": None, "quiet_object": None,
            "door": None, "assignment_steps": None,
            "assignment_routing": None}


def _worker(wid, name, desk, parent, item, last, steps=None,
            door=None, stale=False):
    return {"id": wid, "name": name, "kind": "",
            "standing": "open", "parent_id": parent,
            "desk_name": desk, "current_item": item,
            "last_movement": _iso(last), "stale": stale,
            "stale_since": _iso(last) if stale else None,
            "quiet_kind": None, "quiet_object": None,
            "door": door, "assignment_steps": steps,
            "assignment_routing": None}


def house_document(now: float | None = None) -> dict:
    """The house at work: two desks standing with
    workers (one blocked by a flag stop), one desk
    quiet, a finished work in the last hour, the
    queues with a job running, and every panel's
    members standing."""
    now = now or time.time()
    doc = _base(now)
    s = doc["state"]
    s["workers"] = [
        _desk(1, "GameRight", now - 60),
        _desk(2, "DepthDriver", now - 120),
        _desk(3, "WhatDwellsBelow", now - 9000, stale=True),
        _worker(11, "gr-100-page", "GameRight", 1,
                "GameRight#100", now - 30, steps="DU"),
        _worker(12, "dd-50-art", "DepthDriver", 2,
                "DepthDriver#50", now - 90, steps="UG"),
        _worker(13, "dd-51-sound", "DepthDriver", 2,
                None, now - 45),
    ]
    s["extents"] = {"workers": 3, "desks": 3, "stopped": 1}
    s["flag_stops"] = [{
        "id": 1, "worker_id": 12, "worker_name": "dd-50-art",
        "species": "approval", "act": "a specimen run",
        "tree": "seat/50", "stopped_at": _iso(now - 80),
        "open": True}]
    s["issues"] = [
        {"id": 1, "repo_owner": "ViraXVespa",
         "repo_name": "GameRight", "number": 100,
         "title": "The page, rebuilt", "state": "open",
         "milestone": "6", "is_claimed": True,
         "claimed_by": 11, "claimed_by_name": "gr-100-page",
         "claimed_by_desk_name": "GameRight",
         "claimed_at": _iso(now - 300)},
        {"id": 2, "repo_owner": "ViraXVespa",
         "repo_name": "GameRight", "number": 101,
         "title": "A waiting piece", "state": "open",
         "milestone": None, "is_claimed": False,
         "claimed_by": None, "claimed_by_name": None,
         "claimed_by_desk_name": None, "claimed_at": None},
        {"id": 3, "repo_owner": "ViraXVespa",
         "repo_name": "DepthDriver", "number": 50,
         "title": "The art pass", "state": "open",
         "milestone": "2", "is_claimed": True,
         "claimed_by": 12, "claimed_by_name": "dd-50-art",
         "claimed_by_desk_name": "DepthDriver",
         "claimed_at": _iso(now - 400)},
    ]
    s["pull_requests"] = [{
        "repo_owner": "ViraXVespa", "repo_name": "GameRight",
        "number": 102, "title": "The page PR", "state": "open"}]
    s["queue"] = [
        {"id": 1, "queue": "gpu", "state": "started",
         "worker_name": None, "kind": "",
         "started_at": _iso(now - 600), "issue_number": None},
        {"id": 2, "queue": "gpu", "state": "queued",
         "worker_name": None, "kind": "",
         "started_at": None, "issue_number": None},
    ]
    s["work_records"] = [{
        "repo_owner": "ViraXVespa", "repo_name": "GameRight",
        "number": 99, "title": "The finished piece",
        "worker_name": "gr-99-done", "desk": "GameRight",
        "door": None, "finished_at": _iso(now - 900),
        "outcome": "finished"}]
    s["triggers"] = [
        {"id": 1, "name": "webhook", "config": {},
         "last_success_at": _iso(now - 120),
         "failed_fires": 2, "last_fire_at": _iso(now - 300)},
        {"id": 2, "name": "queue-poller", "config": {},
         "last_success_at": _iso(now - 60),
         "failed_fires": 0, "last_fire_at": None},
    ]
    s["notices"] = [{
        "id": 1, "channel": "gameright_domain",
        "payload": "a claim stood", "fired_at": _iso(now - 30),
        "source": "domain"}]
    s["condition_kinds"] = [{
        "condition": "wake-route-blocker", "standing": 1,
        "oldest": _iso(now - 80), "newest": _iso(now - 80)}]
    s["conditions"] = [{
        "condition": "wake-route-blocker", "table": "workers",
        "row_id": 12, "key": "dd-50-art",
        "ground": "the wake route is blocked",
        "since": _iso(now - 80)}]
    s["figures"] = [{"flag": "facepalm", "hits": 2}]
    s["flow"] = [
        {"stream": "movement", "kind": "started",
         "stage": None, "at": _iso(now - 30), "desk": "GameRight",
         "actor": "gr-100-page", "subject": "GameRight#100",
         "gist": "gr-100-page started GameRight#100",
         "detail": "the claim and the started emission stand",
         "id": 3},
        {"stream": "movement", "kind": "finished",
         "stage": None, "at": _iso(now - 900), "desk": "GameRight",
         "actor": "gr-99-done", "subject": "GameRight#99",
         "gist": "gr-99-done finished GameRight#99",
         "detail": "the landing stands", "id": 2},
    ]
    s["enrolments"] = [
        {"surface": "muse", "standing": "renewed",
         "at": _iso(now - 86400), "source": "surface-store",
         "kind": "muse", "shape": "local", "host": None},
        {"surface": "grok-bot", "standing": "enrolled",
         "at": _iso(now - 86400), "source": "registry",
         "kind": "grok-bot", "shape": "cloud", "host": None},
        {"surface": "grok-cli", "standing": "expired",
         "at": _iso(now - 86400), "source": "surface-store",
         "kind": "grok-cli", "shape": "local", "host": None},
        {"surface": "bottie-boop", "standing": "enrolled",
         "at": _iso(now - 86400), "source": "registry",
         "kind": "persona", "shape": "persona",
         "host": "grok-bot"},
    ]
    s["presence"] = [{
        "user": "ViraXVespa", "surface": "muse",
        "desk": "GameRight", "last_act": "a read",
        "at": _iso(now - 300), "source": "on-need-pull"}]
    doc["series"]["pts"] = [
        {"t": (now - 600 + i * 150) * 1000, "desks": 3,
         "workers": 3, "users": 1}
        for i in range(5)]
    return doc


def tall_document(count: int = 24,
                  now: float | None = None) -> dict:
    """One desk with many workers: the fit's stress
    world — the whole set stands in the tree's area at
    the Author's target, or the fit fails."""
    now = now or time.time()
    doc = _base(now)
    s = doc["state"]
    workers = [_desk(1, "DepthDriver", now - 60)]
    for i in range(count):
        workers.append(_worker(
            100 + i, f"dd-w{i:02d}", "DepthDriver", 1,
            f"DepthDriver#{200 + i}", now - 60 - i,
            steps="DU"))
    s["workers"] = workers
    s["extents"] = {"workers": count, "desks": 1, "stopped": 0}
    s["enrolments"] = [{
        "surface": "muse", "standing": "renewed",
        "at": _iso(now - 86400), "source": "surface-store",
        "kind": "muse", "shape": "local", "host": None}]
    return doc


def quiet_document(now: float | None = None) -> dict:
    """A quiet house: every desk stale, no worker
    standing — the scene stands with the Author and her
    surfaces, and the counts read zero with units."""
    now = now or time.time()
    doc = _base(now)
    s = doc["state"]
    s["workers"] = [
        _desk(1, "GameRight", now - 9000, stale=True),
        _desk(2, "DepthDriver", now - 9000, stale=True),
    ]
    s["extents"] = {"workers": 0, "desks": 2, "stopped": 0}
    s["enrolments"] = [{
        "surface": "muse", "standing": "renewed",
        "at": _iso(now - 86400), "source": "surface-store",
        "kind": "muse", "shape": "local", "host": None}]
    return doc


def direction_document(now: float | None = None) -> dict:
    """The house with a livestream period standing
    open: the answer carries the texts member beside
    the state, the Author's words at the period's
    start or after."""
    doc = house_document(now)
    now = doc["served_at"]
    doc["texts"] = [{
        "id": 1, "source_ref": "gist:1",
        "body": "watching the page stand up",
        "flags": [], "created_at": _iso(now - 20)}]
    return doc


def salience_document(now: float | None = None) -> dict:
    """The house with movements standing on both sides
    of salience's bound (GR #3215): a blocker and a
    landing and a worker-stopped inside fifteen
    minutes, a blocker outside it, a principal's
    comment and a movement inside it standing plain
    by design, a worker freshly stopped, a death
    freshly standing and one long standing, and the
    Author's words under an open period — one fresh,
    one aged past the bound."""
    now = now or time.time()
    doc = _base(now)
    s = doc["state"]
    s["workers"] = [
        _desk(1, "GameRight", now - 60),
        _worker(11, "gr-200-fresh", "GameRight", 1,
                "GameRight#200", now - 30, steps="DU"),
        _worker(12, "gr-201-quiet", "GameRight", 1,
                "GameRight#201", now - 300, steps="UG"),
    ]
    s["extents"] = {"workers": 2, "desks": 1, "stopped": 1}
    s["flag_stops"] = [{
        "id": 1, "worker_id": 11, "worker_name": "gr-200-fresh",
        "species": "approval", "act": "a specimen run",
        "tree": "seat/200", "stopped_at": _iso(now - 80),
        "open": True}]
    s["issues"] = [
        {"id": 1, "repo_owner": "ViraXVespa",
         "repo_name": "GameRight", "number": 200,
         "title": "The fresh piece", "state": "open",
         "milestone": "6", "is_claimed": True,
         "claimed_by": 11, "claimed_by_name": "gr-200-fresh",
         "claimed_by_desk_name": "GameRight",
         "claimed_at": _iso(now - 300)},
    ]
    s["flow"] = [
        {"stream": "wake", "kind": "blocker-card",
         "stage": "entered", "at": _iso(now - 60),
         "desk": "", "actor": "",
         "subject": "GameRight#200 entered carrying priority:high",
         "gist": "GameRight#200 entered carrying priority:high",
         "detail": "", "id": 6},
        {"stream": "delivery", "kind": "pr.settled",
         "stage": "written", "at": _iso(now - 120),
         "desk": "GameRight", "actor": "gr-199-landing",
         "subject": None,
         "gist": "gr-199-landing — GameRight#199 has settled",
         "detail": "", "id": 5},
        {"stream": "wake", "kind": "worker-stopped",
         "stage": "entered", "at": _iso(now - 200),
         "desk": "", "actor": "",
         "subject": "gr-200-fresh stopped",
         "gist": "gr-200-fresh stopped",
         "detail": "", "id": 4},
        {"stream": "wake", "kind": "principal-comment",
         "stage": "entered", "at": _iso(now - 30),
         "desk": "", "actor": "",
         "subject": "a comment on GameRight#200",
         "gist": "the Author commented on GameRight#200",
         "detail": "", "id": 3},
        {"stream": "movement", "kind": "started",
         "stage": None, "at": _iso(now - 30),
         "desk": "GameRight", "actor": "gr-201-quiet",
         "subject": "GameRight#201",
         "gist": "gr-201-quiet started GameRight#201",
         "detail": "", "id": 2},
        {"stream": "wake", "kind": "blocker-card",
         "stage": "entered", "at": _iso(now - 3600),
         "desk": "", "actor": "",
         "subject": "GameRight#198 entered carrying priority:critical",
         "gist": "GameRight#198 entered carrying priority:critical",
         "detail": "", "id": 1},
    ]
    s["conditions"] = [
        {"condition": "died-unexpectedly", "table": "workers",
         "row_id": 21, "key": "session-fresh-death",
         "ground": "the worker died unexpectedly: shutdown",
         "since": _iso(now - 50)},
        {"condition": "open-course-silence", "table": "workers",
         "row_id": 12, "key": "gr-201-quiet",
         "ground": "a watch stands over an open course",
         "since": _iso(now - 40)},
        {"condition": "died-unexpectedly", "table": "workers",
         "row_id": 22, "key": "session-old-death",
         "ground": "the worker died unexpectedly: shutdown",
         "since": _iso(now - 7200)},
    ]
    s["condition_kinds"] = [
        {"condition": "died-unexpectedly", "standing": 2,
         "oldest": _iso(now - 7200), "newest": _iso(now - 50)},
        {"condition": "open-course-silence", "standing": 1,
         "oldest": _iso(now - 40), "newest": _iso(now - 40)},
    ]
    s["enrolments"] = [{
        "surface": "muse", "standing": "renewed",
        "at": _iso(now - 86400), "source": "surface-store",
        "kind": "muse", "shape": "local", "host": None}]
    doc["texts"] = [
        {"id": 2, "source_ref": "gist:2",
         "body": "the fresh word, just sent",
         "flags": [], "created_at": _iso(now - 20)},
        {"id": 1, "source_ref": "gist:1",
         "body": "an earlier word, still standing",
         "flags": [], "created_at": _iso(now - 1800)},
    ]
    return doc


def empty_document(now: float | None = None) -> dict:
    """The record standing empty: every member an
    empty list, the extents zero — the page stands and
    states the emptiness, inventing nothing."""
    return _base(now or time.time())


def replay_world(now: float | None = None):
    """The replay's world (GR #3216): a window index
    over two change moments forty and twenty minutes
    back, and the frame at each — one desk with one
    worker whose item turns between the moments, and
    a blocker wake five minutes before the first
    moment (inside salience's bound at that moment,
    far outside it by the wall clock, so the frame's
    emphasis proves the derivation follows the
    rendered moment). The index's frame states no
    period in the window and the four absences, in
    the read layer's own terms. Returns the index
    and the frames keyed by their moments' ISO
    text."""
    now = now or time.time()
    m1 = now - 2400
    m2 = now - 1200
    absent = [
        {"member": "triggers",
         "why": "the triggers' past standings do not stand"},
        {"member": "conditions",
         "why": "the standing conditions are a derivation "
                "over the record as it stands"},
        {"member": "condition_kinds",
         "why": "the condition kinds count the standing "
                "conditions"},
        {"member": "surface_activity",
         "why": "the surface activity derives over the "
                "registry's rows as they stand"},
    ]
    index = {
        "window": {"from": _iso(now - 3600), "to": _iso(now)},
        "moments": [_iso(m1), _iso(m2)],
        "frame": {
            "record_from": _iso(now - 86400),
            "window_before_record": False,
            "crosses_fold": False,
            "fold_line": _iso(now - 90 * 86400),
            "periods": [],
            "direction": {"periods_in_window": 0,
                          "streamed_texts_in_window": 0},
            "absent": absent,
            "track_bounded": False,
            "track_cap": 1000,
        },
        "timings": {"twins": 1.0, "flow": 1.0, "records": 1.0},
    }

    def frame(moment, item, flow):
        doc = _base(now)
        doc["presentation"] = {"generation": _iso(moment)}
        doc["served_at"] = now
        s = doc["state"]
        s["workers"] = [
            _desk(1, "GameRight", moment - 60),
            _worker(21, "gr-90-replayed", "GameRight", 1,
                    item, moment - 30, steps="DU"),
        ]
        s["extents"] = {"workers": 1, "desks": 1, "stopped": 0}
        s["enrolments"] = [
            {"surface": "muse", "standing": "renewed",
             "at": _iso(now - 86400), "source": "surface-store",
             "kind": "muse", "shape": "local", "host": None},
        ]
        s["flow"] = flow
        doc["series"] = {
            "t0": (moment - 600) * 1000, "t1": moment * 1000,
            "pts": [{"t": (moment - 600 + i * 150) * 1000,
                     "desks": 1, "workers": 1, "users": 0}
                    for i in range(5)]}
        doc["replay"] = {
            "at": _iso(moment), "period": None,
            "direction": {"in_period": False},
            "absent": absent, "timings": {"workers": 1.0},
        }
        return doc

    frames = {
        _iso(m1): frame(m1, "GameRight#90", [
            {"stream": "wake", "kind": "blocker-card",
             "stage": "entered", "at": _iso(m1 - 300),
             "desk": "", "actor": "",
             "subject": "GameRight#200 entered",
             "gist": "GameRight#200 entered the blocker",
             "detail": "", "id": 9},
        ]),
        _iso(m2): frame(m2, "GameRight#91", []),
    }
    return index, frames
