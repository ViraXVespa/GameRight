"""Shared constants and observation normalization for the Grok Bot surface."""
from __future__ import annotations

import datetime
import time

from ..envelope import Event, hash_record, make_event

SURFACE = "grok-bot"

OBSERVATION_KINDS = ("started", "finished", "activity", "screen")

EVENT_TYPE_BY_KIND = {
    "started": "worker.started",
    "finished": "worker.finished",
    "activity": "worker.activity",
    "screen": "worker.screen",
}

KIND_BY_EVENT_TYPE = {v: k for k, v in EVENT_TYPE_BY_KIND.items()}

SIGNATURE_HEADER = "X-Grok-Bot-Signature"


def parse_timestamp(value, default: float) -> float:
    """Parse an epoch number or ISO-8601 timestamp into float seconds."""
    if value is None or value == "":
        return float(default)
    if isinstance(value, (int, float)):
        return float(value)
    text = str(value).strip()
    try:
        return float(text)
    except ValueError:
        pass
    try:
        if text.endswith("Z"):
            text = text[:-1] + "+00:00"
        return datetime.datetime.fromisoformat(text).timestamp()
    except ValueError as exc:
        raise ValueError(f"invalid observation timestamp: {value!r}") from exc


def normalize_observation(
    raw: dict,
    *,
    now: float | None = None,
    default_desk: str = "",
    surface: str = "",
) -> Event:
    """Validate and normalize one Grok Bot observation record into an Event.

    Both the pull-side IngestionDriver and the push-side POST /observations
    route use this single normalizer so both paths emit identical
    worker.<kind> Events with stable source_keys and canonical desk/worker
    ids ready for DomainSurfaceSink.append().
    """
    if not isinstance(raw, dict):
        raise ValueError("observation record must be a JSON object")

    raw_kind = str(raw.get("kind") or "").strip().lower()
    raw_type = str(raw.get("type") or "").strip().lower()
    if raw_kind:
        kind = raw_kind
    elif raw_type in KIND_BY_EVENT_TYPE:
        kind = KIND_BY_EVENT_TYPE[raw_type]
    else:
        kind = ""

    if kind not in EVENT_TYPE_BY_KIND:
        allowed = ", ".join(OBSERVATION_KINDS)
        raise ValueError(
            f"invalid observation kind {kind or raw_type!r}: "
            f"expected one of {allowed}"
        )

    worker = str(raw.get("worker") or "").strip()
    if not worker:
        raise ValueError("observation requires a non-empty 'worker' field")

    desk = str(
        raw.get("desk") or raw.get("sub_contact") or default_desk or ""
    ).strip()
    obs_now = float(time.time() if now is None else now)
    ts_raw = raw.get("occurred_at") if "occurred_at" in raw else raw.get("ts")
    occurred_at = parse_timestamp(ts_raw, obs_now)
    summary = str(raw.get("summary") or "")
    label = str(raw.get("label") or "")

    raw_refs = raw.get("refs")
    if raw_refs is None:
        refs = {}
    elif isinstance(raw_refs, dict):
        refs = dict(raw_refs)
    else:
        raise ValueError("observation 'refs' must be a JSON object")

    issue_ref = str(raw.get("issue_ref") or refs.get("issue_ref") or "").strip()
    if issue_ref:
        refs["issue_ref"] = issue_ref
    if surface:
        refs["surface"] = surface
    else:
        refs.setdefault("surface", SURFACE)
    surface = surface or SURFACE
    if desk:
        refs.setdefault("desk", desk)

    identity = {
        "surface": surface,
        "desk": desk,
        "worker": worker,
        "kind": kind,
        "occurred_at": occurred_at,
        "summary": summary,
        "label": label,
        "issue_ref": issue_ref,
    }
    source_key = str(raw.get("source_key") or "").strip()
    if not source_key:
        seq = raw.get("seq")
        if seq is not None and str(seq).strip():
            source_key = f"{surface}:{desk or worker}:{worker}:{kind}:{seq}"
        else:
            digest = hash_record(identity)[:16]
            source_key = f"{surface}:{desk or worker}:{worker}:{kind}:{digest}"

    return make_event(
        EVENT_TYPE_BY_KIND[kind],
        occurred_at=occurred_at,
        observed_at=obs_now,
        provenance="observed",
        source_key=source_key,
        source_record=identity,
        ingress=surface,
        worker=worker,
        sub_contact=desk,
        summary=summary,
        label=label,
        refs=refs,
    )
