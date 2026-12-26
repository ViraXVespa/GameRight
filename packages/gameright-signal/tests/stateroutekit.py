from __future__ import annotations
import copy
import sys
import time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal.envelope import make_event  # noqa: E402




NOW = time.time()


def event(source_key, type_, at, **fields):
    fields.setdefault("provenance", "reported")
    fields.setdefault("ingress", "test")
    return make_event(type_, occurred_at=at, observed_at=at,
                      source_key=source_key, source_record={}, **fields)


def apply_patch_answer(held, patch):
    """The page's applyPatchAnswer, mirrored: the merged
    sections upserted and removed per key, the replaced
    sections and aggregates taken whole."""
    held = copy.deepcopy(held)
    subjects = patch.get("subjects") or {}
    removals = patch.get("removals") or {}
    for section in ("items", "workers", "desks"):
        for key, value in (subjects.get(section) or {}).items():
            held[section][key] = value
        for key in removals.get(section) or []:
            held[section].pop(key, None)
    if subjects.get("gpu"):
        held["gpu"] = subjects["gpu"]
    if subjects.get("triggers"):
        held["triggers"] = subjects["triggers"]
    held["figures"] = patch["figures"]
    held["counts"] = patch["counts"]
    held["windowEvents"] = patch["windowEvents"]
    if patch.get("journal"):
        held["journal"] = patch["journal"]
    return held
