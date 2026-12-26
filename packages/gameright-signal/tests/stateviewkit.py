from __future__ import annotations
import ast
import sys
import time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))





DSN_ENV = "GAMERIGHT_TEST_POSTGRES_DSN"


_FIT_FILE = (Path(__file__).resolve().parents[3]
             / "tests" / "test_signaling_fit.py")
_FIT_PARITY_FILE = _FIT_FILE.with_name("signalingfitparity.py")


def _corpus_builders():
    """The fit suite's parity corpus builders, lifted from
    its AST: the same fixture journal, read by both gates."""
    tree = ast.parse(_FIT_FILE.read_text(encoding="utf-8"))
    tree.body += ast.parse(_FIT_PARITY_FILE.read_text(encoding="utf-8")).body
    wanted = {"parity_feed", "parity_day_feed", "parity_quiet_feed"}
    nodes = [n for n in tree.body
             if isinstance(n, ast.FunctionDef) and n.name in wanted]
    if {n.name for n in nodes} != wanted:
        raise AssertionError(
            "the fit suite's parity corpus builders moved — "
            "this gate reads them from tests/test_signaling_fit.py and tests/signalingfitparity.py")
    module = ast.Module(body=nodes, type_ignores=[])
    namespace = {"time": time}
    exec(compile(module, str(_FIT_FILE), "exec"), namespace)
    return (namespace["parity_feed"], namespace["parity_day_feed"],
            namespace["parity_quiet_feed"])


def _scale_feed(total: int = 63000) -> tuple[list, float]:
    """A faithful synthetic journal at the live scale
    (GR #1300): the production journal's shape as the desk
    read it — some seven in ten events trigger firings,
    two in ten worker activity, the rest the structured
    lifecycle / item / GPU stream over a 24-hour window,
    ~150 seats across four desks, ~380 items, ~90 GPU
    jobs. Deterministic (seeded), so the specimen reads
    the same journal on every run. Seats stand under one
    id form only: the canonical join (#1282) is its own
    specimen above, and this corpus holds the scale bar,
    where the view and the fold must agree whole."""
    import random
    import uuid as uuid_mod

    now = 1_797_700_000.0
    start = now - 86400.0
    rng = random.Random(1300)
    desks = [("GameRight", "gameright", 0.34),
             ("DepthDriver HQ", "depthdriver-hq", 0.38),
             ("WhatDwellsBelow hub", "wdb-hub", 0.16),
             ("Marketing", "marketing", 0.12)]
    repos = ["GameRight", "DepthDriver", "WhatDwellsBelow"]
    triggers = ["staffing-runner", "queue-poller",
                "runtime-poller", "script-reader", "safety-pass",
                "activity-poller", "staffing-listener",
                "emit-route", "board-reconciler", "warden",
                "boot-recovery", "router-timers",
                "postgres-notices", "board-event-router",
                "github-webhook-gameright",
                "github-webhook-depthdriver",
                "github-webhook-whatdwellsbelow"]
    tools = ["exec", "read", "write", "edit", "search",
             "browser search", "subagent spawn", "chat send",
             "memory search", "nothing_to_do"]
    items = [(repos[i % 3], 1000 + i * 7,
              "pr" if i % 4 == 3 else "issue") for i in range(380)]
    seats = []
    for _ in range(150):
        desk, ingress, _w = rng.choices(
            desks, weights=[d[2] for d in desks])[0]
        seats.append({
            "desk": desk, "ingress": ingress,
            "id": str(uuid_mod.UUID(int=rng.getrandbits(128),
                                    version=4)),
            "item": items[rng.randrange(len(items))],
        })
    structured = []

    def add(type_, when, **kw):
        structured.append((when, type_, kw))

    def at():
        return start + rng.random() * 86400.0

    for seat in seats:
        repo, num, _kind = seat["item"]
        wid = seat["id"]
        t0 = start + rng.random() * 86400.0 * 0.55
        add("worker.started", t0, ingress=seat["ingress"],
            sub=seat["desk"], worker=wid, provenance="reported",
            refs={"issue_ref": f"{repo}#{num}"},
            summary="worker started")
        r = rng.random()
        k = int(1400 * rng.random()) if r < 0.06 else (
            int(220 * rng.random()) if r < 0.35
            else int(28 * rng.random()))
        span = min(86400.0 * 0.4, 600 + k * 9.0)
        for _ in range(k):
            add("worker.activity", t0 + rng.random() * span,
                ingress=seat["ingress"], sub=seat["desk"],
                worker=wid, summary=rng.choice(tools))
        if rng.random() < 0.4:
            add("worker.screen", t0 + span * 0.5,
                ingress=seat["ingress"], sub=seat["desk"],
                worker=wid, refs={"screen_status": "standing"},
                summary="**Current screen**\nWorking the item")
        if rng.random() < 0.85:
            add("worker.finished", t0 + span + 60,
                ingress=seat["ingress"], sub=seat["desk"],
                worker=wid, provenance="reported",
                refs={"issue_ref": f"{repo}#{num}"},
                summary="worker finished")
    for repo, num, kind in items:
        t0 = at()
        seat = seats[rng.randrange(len(seats))]
        if kind == "issue":
            add("issue.opened", t0, ingress="github-webhook",
                repo=f"ViraXVespa/{repo}", refs={"issue": num},
                summary=f"{repo}#{num} Issue opened: a synthetic item")
            for j, t in enumerate(
                    ["comment.created", "claim.taken",
                     "gate.changed", "comment.created",
                     "claim.released"]):
                add(t, t0 + 300 * (j + 1) + rng.random() * 120,
                    ingress="github-webhook" if "comment" in t
                    else seat["ingress"],
                    sub="" if "comment" in t else seat["desk"],
                    worker="" if "comment" in t else seat["id"],
                    repo=f"ViraXVespa/{repo}",
                    refs={"issue": num} if "comment" in t else
                    {"issue_ref": f"{repo}#{num}"},
                    summary=f"{repo}#{num} {t}")
            if rng.random() < 0.4:
                add("issue.closed", t0 + 4000,
                    ingress="github-webhook",
                    repo=f"ViraXVespa/{repo}", refs={"issue": num},
                    summary=f"{repo}#{num} Issue closed")
        else:
            add("pr.opened", t0, ingress="github-webhook",
                repo=f"ViraXVespa/{repo}", refs={"pr": num},
                summary=f"{repo}#{num} PR opened: a synthetic change")
            add("pr.updated", t0 + 900, ingress="github-webhook",
                repo=f"ViraXVespa/{repo}", refs={"pr": num},
                summary=f"{repo}#{num} PR updated")
            if rng.random() < 0.6:
                add("pr.merged", t0 + 3000, ingress="github-webhook",
                    repo=f"ViraXVespa/{repo}", refs={"pr": num},
                    summary=f"{repo}#{num} PR merged")
    for j in range(90):
        t0 = at()
        refs = {"job_id": f"job-{j:03d}",
                "job_title": f"synthetic job {j}",
                "job_class": "gpu",
                "issue": f"DepthDriver#{2400 + j}"}
        if j % 3 == 0:
            refs["feeder_entry"] = f"feed-{j:03d}"
        add("gpu.job_queued", t0, ingress="queue-poller",
            refs=dict(refs), summary="job queued")
        add("gpu.job_started", t0 + 240, ingress="queue-poller",
            refs=dict(refs), summary="job started")
        add("gpu.job_finished" if j % 5 else "gpu.job_failed",
            t0 + 1500, ingress="queue-poller", refs=dict(refs),
            summary="job ended")
    add("gpu.tenant_idle", at(), ingress="queue-poller",
        summary="the channel stands idle")
    for _ in range(120):
        repo, num, _k = items[rng.randrange(len(items))]
        add("principal.commented", at(), ingress="github-webhook",
            repo=f"ViraXVespa/{repo}", refs={"issue": num},
            summary=f"{repo}#{num} principal commented")
    structured.sort(key=lambda row: row[0])
    merged = list(structured)
    fill = total - len(merged)
    trig = sorted((at(), triggers[j % len(triggers)], j)
                  for j in range(max(0, fill)))
    # The firings alternate by construction: the even ones
    # failed (the tracked population, GR #1728 — the fired
    # leg carries them on both derivations), the odd ones
    # quiet (successful firings standing as history, folded
    # by neither).
    merged.extend(
        (when, "trigger.fired",
         {"provenance": "reported", "ingress": "orchestrator",
          "refs": {"trigger": name,
                   "outcome": "failed" if j % 2 == 0 else "quiet",
                   "detail": "nothing to report"},
          "summary": f"{name}: fired and found nothing to do"})
        for when, name, j in trig)
    merged.sort(key=lambda row: row[0])
    events = []
    for i, (when, type_, kw) in enumerate(merged, 1):
        events.append({
            "event_id": f"syn-{i}", "type": type_,
            "occurred_at": when, "observed_at": when + 0.7,
            "provenance": kw.get("provenance", "observed"),
            "source_key": f"syn:{i}", "source_hash": "",
            "ingress": kw.get("ingress", ""),
            "sub_contact": kw.get("sub", ""),
            "worker": kw.get("worker", ""),
            "repo": kw.get("repo", ""),
            "refs": kw.get("refs", {}),
            "summary": kw.get("summary", ""),
            "seq": i,
        })
    return events, now
