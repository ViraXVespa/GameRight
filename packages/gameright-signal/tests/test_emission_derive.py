"""The intake's single conversion point (issue #1577):
``derive_emission`` — every standing shape of an emission
record deriving through the shipped derivers, and every
record in no standing shape refused in plain words.

The seam this cures: the deployment poller's intake read
only the flat contract (the deployment-local emit form's
shape), so every record the shipped wrapper wrote — the
nested shape, ``act`` over the worker's own record dict —
died at the intake on a missing ``kind``, silently, the
cursor saved past it. The two verbatim records below are
the filing's own specimens, read from the deployment's
emissions file: the nested one dropped, the flat one
carried. Both derive here; the nested one's derived event
is the same event the adapter's own file intake derives
from the same record — one conversion, two doors, one key.
"""

from __future__ import annotations

import pytest

from gameright.signal.envelope import DIRECTED_TYPE
from gameright.signal.runtimeadapter import (
    EmissionRefused,
    RuntimeAdapter,
    derive_emission,
)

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


# -- the nested shape converts ---------------------------------------


def test_nested_started_derives_the_wrappers_event():
    desk, event = derive_emission(NESTED_STARTED, NOW)
    assert desk == "DepthDriver"
    assert event.type == "worker.started"
    assert event.worker == "dd-2599-detachment-rehome"
    assert event.sub_contact == "DepthDriver"
    assert event.dedupe_key == (
        "worker.started|runtime:dd-2599-detachment-rehome"
        ":started:1797750937.403")
    assert event.line == NESTED_STARTED["worker"]["line"]
    assert event.label == "DD #2599 detachment re-home build"
    assert event.phase == "implement"
    assert event.refs["issue_ref"] == "DepthDriver#2599"


def test_nested_conversion_keys_identically_to_the_file_intake():
    """The poller's door and the adapter's own file intake
    derive the same movement from the same nested record —
    the journal's dedupe fires it once, however it arrived."""
    import json

    _, via_point = derive_emission(NESTED_STARTED, NOW)
    via_file = RuntimeAdapter()._event_from_emission(
        json.dumps(NESTED_STARTED), NOW)
    assert via_file is not None
    assert via_point.dedupe_key == via_file.dedupe_key


def test_nested_finished_derives_with_its_proof():
    record = {
        "act": "finished",
        "proof_ref": "PR #1505",
        "worker": {
            **NESTED_STARTED["worker"],
            "state": "finished",
            "finished_at": 1797750763.7401059,
            "worker_id": "4ba34fdb",
            "issue_ref": "GameRight#1505",
        },
    }
    desk, event = derive_emission(record, NOW)
    assert desk == "DepthDriver"
    assert event.type == "worker.finished"
    assert event.dedupe_key == (
        "worker.finished|runtime:4ba34fdb:finished:1797750763.740")
    assert event.refs["proof_ref"] == "PR #1505"


def test_nested_readonly_standing_rides_the_started_refs():
    record = {"act": "started", "proof_ref": "",
              "worker": {**NESTED_STARTED["worker"], "readonly": True}}
    _, event = derive_emission(record, NOW)
    assert event.refs["readonly"] is True


# -- the flat shape passes as it stood -------------------------------


def test_flat_started_derives_as_it_stood():
    desk, event = derive_emission(FLAT_STARTED, NOW)
    assert desk == "GameRight"
    assert event.type == "worker.started"
    assert event.worker == "6909ffe0"
    assert event.dedupe_key == (
        "worker.started|runtime:6909ffe0:started:1797730980.256")
    assert event.line == FLAT_STARTED["line"]


def test_flat_finished_stamps_from_its_finished_at():
    record = {**FLAT_STARTED, "kind": "finished",
              "finished_at": 1797731000.5, "proof_ref": "PR #9"}
    desk, event = derive_emission(record, NOW)
    assert desk == "GameRight"
    assert event.type == "worker.finished"
    assert event.dedupe_key.endswith("finished:1797731000.500")
    assert event.refs["proof_ref"] == "PR #9"


def test_flat_started_falls_back_to_the_emitted_stamp():
    record = {k: v for k, v in FLAT_STARTED.items() if k != "started_at"}
    _, event = derive_emission(record, NOW)
    assert event.dedupe_key.endswith("started:1797730980.256")


# -- the directed shape still derives through its builder ------------


def test_directed_record_derives_through_the_direction_builder():
    record = {
        "actor": "gameright", "desk": "GameRight", "worker": "",
        "kind": "directed", "issue_ref": "GameRight#1082",
        "line": "Take the rename chain next",
        "emitted_at": 1797730980.256024,
    }
    desk, event = derive_emission(record, NOW)
    assert desk == "GameRight"
    assert event.type == DIRECTED_TYPE
    assert event.dedupe_key == (
        f"{DIRECTED_TYPE}|principal:directed:GameRight:1797730980.256")


# -- refusals, in plain words -----------------------------------------


def test_a_record_in_no_standing_shape_is_refused():
    with pytest.raises(EmissionRefused, match="neither"):
        derive_emission({"kind": "teleported"}, NOW)
    with pytest.raises(EmissionRefused, match="neither"):
        derive_emission({}, NOW)


def test_a_non_object_record_is_refused():
    with pytest.raises(EmissionRefused, match="not an object"):
        derive_emission(["act", "started"], NOW)


def test_a_nested_record_without_a_worker_id_is_refused():
    record = {"act": "started", "worker": {"sub_contact": "DepthDriver"}}
    with pytest.raises(EmissionRefused, match="no worker record"):
        derive_emission(record, NOW)


def test_a_nested_act_outside_the_two_is_refused():
    record = {"act": "heartbeat",
              "worker": dict(NESTED_STARTED["worker"])}
    with pytest.raises(EmissionRefused, match="started and finished"):
        derive_emission(record, NOW)


def test_a_nested_finish_without_finished_at_is_refused():
    record = {"act": "finished", "proof_ref": "",
              "worker": dict(NESTED_STARTED["worker"])}
    with pytest.raises(EmissionRefused, match="no finished_at"):
        derive_emission(record, NOW)


def test_a_flat_record_without_a_worker_id_is_refused():
    record = {k: v for k, v in FLAT_STARTED.items() if k != "worker"}
    with pytest.raises(EmissionRefused, match="no worker id"):
        derive_emission(record, NOW)
