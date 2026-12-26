from __future__ import annotations


NOW = 1797790000.0


# The filing's verbatim nested specimen (the deployment's
# emissions file, byte offset 110385): a DepthDriver seat's
# started record, dropped at the intake as it stood.
NESTED_STARTED = {
    "act": "started",
    "proof_ref": "",
    "worker": {
        "door": "",
        "finished_at": None,
        "heartbeat_interval": 900.0,
        "issue_ref": "DepthDriver#2599",
        "label": "DD #2599 detachment re-home build",
        "last_heartbeat": 1797750937.4028566,
        "line": "Building the deterministic detachment check, "
                "retiring the VL pass to advisory.",
        "parent": "",
        "phase": "implement",
        "readonly": False,
        "started_at": 1797750937.4028566,
        "state": "running",
        "sub_contact": "DepthDriver",
        "worker_id": "dd-2599-detachment-rehome",
    },
}


# The filing's verbatim flat specimen (byte offset 100376):
# a GameRight seat's started record in the deployment-local
# emit form's contract, carried as it stood.
FLAT_STARTED = {
    "actor": "gameright",
    "desk": "GameRight",
    "door": "",
    "emitted_at": 1797730980.256024,
    "finished_at": None,
    "issue_ref": "GameRight#1309",
    "kind": "started",
    "label": "",
    "line": "Building the staffing consumer: failure and "
            "divergence wakes first",
    "phase": "",
    "proof_ref": "",
    "readonly": False,
    "started_at": 1797730980.256024,
    "worker": "6909ffe0",
}
