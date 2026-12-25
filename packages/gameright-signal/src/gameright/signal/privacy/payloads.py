from __future__ import annotations

from .censor import censor_event, censor_key, censor_subjects
from .marks import PrivacyMarks


def censor_record(record: dict, marks: PrivacyMarks) -> dict:
    """The state record in censored form — the record is a
    subjects dict with aggregates standing beside it, and
    the aggregates are numbers, so the subjects censorship
    is the whole act."""
    return censor_subjects(record, marks)


def censor_removals(removals: dict, marks: PrivacyMarks) -> dict:
    """A patch's removals: the item keys under their
    censored forms, so a removed private item's key names
    the marker, never the repo. Other sections' keys are
    the house's own and stand."""
    if not marks or not removals:
        return removals
    items = removals.get("items")
    if not items:
        return removals
    new_items = [censor_key(key, marks) for key in items]
    if new_items == list(items):
        return removals
    out = dict(removals)
    out["items"] = new_items
    return out


def censor_state_payload(payload: dict, marks: PrivacyMarks) -> dict:
    """One /state answer in censored form, in whichever of
    its forms the answer stands: the full or bounded record
    under ``state``, or a patch's ``subjects``, ``removals``
    and ``transients``. Forms carrying no content (the long
    series, the point read) pass through untouched, as does
    any answer with no marked repo in it."""
    if not marks:
        return payload
    out = payload
    if isinstance(payload.get("state"), dict):
        state = censor_record(payload["state"], marks)
        if state is not payload["state"]:
            out = dict(payload)
            out["state"] = state
    if isinstance(payload.get("subjects"), dict):
        subjects = censor_subjects(payload["subjects"], marks)
        if subjects is not payload["subjects"]:
            if out is payload:
                out = dict(payload)
            out["subjects"] = subjects
    if isinstance(payload.get("removals"), dict):
        removals = censor_removals(payload["removals"], marks)
        if removals is not payload["removals"]:
            if out is payload:
                out = dict(payload)
            out["removals"] = removals
    if payload.get("transients"):
        transients = [censor_event(ev, marks)
                      for ev in payload["transients"]]
        if any(new is not old for new, old in
               zip(transients, payload["transients"])):
            if out is payload:
                out = dict(payload)
            out["transients"] = transients
    return out
