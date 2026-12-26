"""The fit suite's day and quiet parity corpus builders, split from
tests/test_signaling_fit.py (issue #1942)."""
from __future__ import annotations

import time


def parity_day_feed():
    """The parity corpus' day form: every counted movement
    stands in the last day and none in the last hour, so the
    figures read their fallback window — and the state
    record's counts must read it identically."""
    now = int(time.time())

    def ev(seq, type_, ago, **fields):
        base = {
            "event_id": f"parity-day-{seq}",
            "type": type_,
            "occurred_at": now - ago,
            "observed_at": now - ago,
            "provenance": "reported",
            "source_key": f"parity-day:{seq}",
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
        ev(1, "issue opened", 9000, repo="ViraXVespa/GameRight",
           refs={"issue": 1270},
           summary="ViraXVespa/GameRight#1270 Issue opened: "
                   "A day-window piece"),
        ev(2, "worker started", 8900, worker="w-day1",
           sub_contact="GameRight",
           refs={"issue_ref": "GameRight#1270"},
           summary="worker started"),
        ev(3, "worker finished", 8800, worker="w-day1",
           sub_contact="GameRight",
           refs={"issue_ref": "GameRight#1270"},
           summary="worker finished"),
        ev(4, "pr opened", 8700, repo="ViraXVespa/GameRight",
           refs={"pr": 90},
           summary="ViraXVespa/GameRight#90 PR opened: A day piece"),
        ev(5, "pr merged", 8600, repo="ViraXVespa/GameRight",
           refs={"pr": 90},
           summary="ViraXVespa/GameRight#90 PR merged: A day piece"),
        ev(6, "worker started", 8500, worker="w-day2",
           sub_contact="GameRight",
           refs={"issue_ref": "GameRight#1271"},
           summary="worker started"),
    ]
    return {"events": events, "served_at": now, "viewers": 1}


def parity_quiet_feed():
    """The quiet-receipt corpus (GR #1514): a webhook
    delivery that derived an event, then a later quiet
    receipt for the same repo, and a quiet receipt for a
    repo no delivery reached. The receipt is the intake's
    own firing — the record's webhook delivery evidence
    must stand at the derived event's moment alone, in the
    fold and the view alike, while the receipts stand in
    the fired evidence as what they are."""
    now = int(time.time())

    def ev(seq, type_, ago, **fields):
        base = {
            "event_id": f"parity-quiet-{seq}",
            "type": type_,
            "occurred_at": now - ago,
            "observed_at": now - ago,
            "provenance": "reported",
            "source_key": f"parity-quiet:{seq}",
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
        ev(1, "issue opened", 1000, ingress="github-webhook",
           repo="ViraXVespa/GameRight", refs={"issue": 1514},
           summary="ViraXVespa/GameRight#1514 Issue opened: "
                   "The webhook's quiet receipt"),
        ev(2, "trigger fired", 500, ingress="github-webhook",
           repo="ViraXVespa/GameRight",
           refs={"trigger": "webhook", "outcome": "quiet",
                 "detail": "a check_run delivery carried no "
                           "movement the journal records"},
           summary="GitHub webhook: a check_run delivery from "
                   "ViraXVespa/GameRight carried no movement "
                   "the journal records."),
        ev(3, "trigger fired", 400, ingress="github-webhook",
           repo="ViraXVespa/DepthDriver",
           refs={"trigger": "webhook", "outcome": "quiet",
                 "detail": "an issues delivery carried no "
                           "movement the journal records"},
           summary="GitHub webhook: an issues delivery from "
                   "ViraXVespa/DepthDriver carried no movement "
                   "the journal records."),
    ]
    return {"events": events, "served_at": now, "viewers": 1}
