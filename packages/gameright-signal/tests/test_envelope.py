"""Envelope properties: identity, dedupe, provenance, schema."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal.envelope import Event, UnknownSchema, hash_record, make_event  # noqa: E402


def sample(**overrides):
    fields = dict(
        type="pr.merged",
        occurred_at=1000.0,
        observed_at=1000.5,
        provenance="observed",
        source_key="github:R:pr:7:merged",
        source_record={"number": 7, "merged_at": 1000.0},
        repo="ViraXVespa/GameRight",
        refs={"pr": 7},
        summary="PR #7 merged",
    )
    fields.update(overrides)
    return make_event(**fields)


def test_same_source_movement_keys_identically_across_paths():
    # The same merge derived by the webhook path and by the polling
    # path carries the same source identity: one dedupe key, one id.
    via_webhook = sample()
    via_poll = sample(observed_at=1042.0)  # the fallback saw it later
    assert via_webhook.dedupe_key == via_poll.dedupe_key
    assert via_webhook.event_id == via_poll.event_id


def test_source_hash_tracks_the_record():
    a = sample()
    b = sample(source_record={"number": 7, "merged_at": 1001.0})
    assert a.source_hash == hash_record({"number": 7, "merged_at": 1000.0})
    assert a.source_hash != b.source_hash


def test_round_trip_and_provenance_vocabulary():
    event = sample(provenance="reported", ingress="main", worker="w-1")
    assert Event.from_dict(event.to_dict()) == event
    with pytest.raises(ValueError):
        sample(provenance="rumoured")


def test_unknown_schema_is_refused_not_half_parsed():
    data = sample().to_dict()
    data["schema"] = 99
    with pytest.raises(UnknownSchema):
        Event.from_dict(data)
