from __future__ import annotations
import sys
import time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal.envelope import make_event  # noqa: E402




R = "ViraXVespa/GameRight"


NOW = time.time()


def event(source_key, type_, at, **fields):
    fields.setdefault("provenance", "reported")
    fields.setdefault("ingress", "test")
    fields.setdefault("repo", R)
    return make_event(
        type_, occurred_at=at, observed_at=at,
        source_key=source_key, source_record={}, **fields)
