"""The fit suite's parity corpus builder, kept under the name
tests/test_signaling_fit.py: the stateview suite lifted the parity
builders from this file until GR #2037 archived that suite with
the journal's Postgres store, and tests/signalingfitparity.py
carries the rest of the suite (issue #1942 split it)."""
from __future__ import annotations

import time


def parity_feed():
    """The parity corpus (GR #1260): the fixture journal the
    state fold and the event fold must agree on, view by
    view — the split lifecycle forms and the duplicate
    started (#1222), the GPU alias learned late (#1179),
    trigger payload evidence (firing events, a webhook
    delivery, the reported stream), a stated phase and door,
    a derived prove standing on a PR's title, desk-level
    work no worker holds, a screen text past its freshness,
    and a worker whose standing start is older than any
    recent slice. Every event stands in occurred order, the
    order both folds read."""
    now = int(time.time())

    def ev(seq, type_, ago, **fields):
        base = {
            "event_id": f"parity-{seq}",
            "type": type_,
            "occurred_at": now - ago,
            "observed_at": now - ago,
            "provenance": "reported",
            "source_key": f"parity:{seq}",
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
        ev(1, "worker started", 20000, worker="w-old",
           sub_contact="GameRight",
           refs={"issue_ref": "GameRight#1255"},
           summary="worker started"),
        ev(2, "gpu.tenant_idle", 9000, provenance="observed",
           ingress="queue-poller", summary="GPU tenant idle"),
        ev(3, "issue opened", 5400, repo="ViraXVespa/GameRight",
           refs={"issue": 1260},
           summary="ViraXVespa/GameRight#1260 Issue opened: "
                   "Serve the signal page its standing state"),
        ev(4, "worker started", 5300, worker="w-alpha",
           sub_contact="GameRight",
           refs={"issue_ref": "GameRight#1260"},
           summary="worker started", label="State feed build",
           line="Building the state-shaped feed",
           line_source="authored", phase="implement",
           door="state batch"),
        ev(5, "worker activity", 5200, worker="w-alpha",
           sub_contact="GameRight", summary="Editing the state fold"),
        ev(6, "worker started", 5150, worker="w-beta",
           sub_contact="GameRight",
           refs={"issue_ref": "GameRight#1261"},
           summary="worker started"),
        ev(7, "pr opened", 5100, repo="ViraXVespa/GameRight",
           refs={"pr": 78},
           summary="ViraXVespa/GameRight#78 PR opened: "
                   "Serve the state record (#1261)"),
        ev(8, "gpu.job_started", 5000, provenance="observed",
           ingress="queue-poller",
           refs={"job_id": "job-7", "job_title": "Mesh bake",
                 "job_class": "productive",
                 "issue": "DepthDriver#2340"},
           summary="GPU job started"),
        ev(9, "gpu.job_queued", 4900, provenance="observed",
           ingress="feeder",
           refs={"job_id": "job-7", "feeder_entry": "entry-3",
                 "job_title": "Mesh bake"},
           summary="GPU job queued"),
        ev(10, "gpu.job_queued", 4800, provenance="observed",
           ingress="feeder",
           refs={"job_id": "job-8", "feeder_entry": "entry-8",
                 "job_title": "Smoke pass"},
           summary="GPU job queued"),
        ev(11, "trigger fired", 4700, ingress="warden",
           refs={"trigger": "warden", "outcome": "quiet",
                 "detail": ""},
           summary="Warden fired and found nothing to do"),
        ev(12, "trigger fired", 4600, ingress="github-webhook",
           repo="ViraXVespa/GameRight",
           refs={"trigger": "webhook", "outcome": "refused",
                 "detail": "a delivery's signature did not verify"},
           summary="GitHub webhook: a delivery was refused"),
        ev(13, "issue opened", 4500, ingress="github-webhook",
           repo="ViraXVespa/DepthDriver", refs={"issue": 999},
           summary="ViraXVespa/DepthDriver#999 Issue opened: "
                   "A desk-level piece of work"),
        ev(14, "worker started", 4400, worker="w-split",
           sub_contact="GameRight", refs={},
           summary="worker started"),
        ev(15, "worker finished", 4300, worker="w-split",
           sub_contact="GameRight",
           refs={"issue_ref": "GameRight#1262"},
           summary="worker finished"),
        ev(16, "worker started", 4200, worker="w-dupe",
           sub_contact="GameRight",
           refs={"issue_ref": "GameRight#1263"},
           summary="worker started"),
        ev(17, "worker started", 4140, worker="w-dupe",
           sub_contact="GameRight",
           refs={"issue_ref": "GameRight#1263"},
           summary="worker started"),
        ev(18, "worker started", 4000, worker="w-pair",
           sub_contact="GameRight",
           refs={"issue_ref": "GameRight#1260", "parent": "p-pair"},
           summary="worker started"),
        ev(19, "worker started", 3950, worker="w-pair",
           sub_contact="GameRight",
           refs={"issue_ref": "GameRight#1260", "parent": ""},
           summary="worker started"),
        ev(20, "worker finished", 3900, worker="w-pair",
           sub_contact="GameRight",
           refs={"issue_ref": "GameRight#1260"},
           summary="worker finished"),
        ev(21, "worker screen", 3800, worker="w-alpha",
           provenance="observed", ingress="activity-poller",
           sub_contact="GameRight",
           refs={"screen_status": "Running"},
           summary="Editing statefold.py"),
        ev(22, "pr merged", 240, repo="ViraXVespa/GameRight",
           refs={"pr": 79},
           summary="ViraXVespa/GameRight#79 PR merged: "
                   "A landed piece"),
    ]
    return {"events": events, "served_at": now, "viewers": 1}
