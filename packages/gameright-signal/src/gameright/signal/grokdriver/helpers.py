from __future__ import annotations
import datetime
import json
import re
from pathlib import Path


SURFACE = "grok-build"


#: Grok's ISO stamps carry nanosecond fractions; the
#: parse normalizes the fraction to microseconds.
_FRACTION = re.compile(r"(\.\d{6})\d+")


def _epoch_of(ts) -> float | None:
    if not ts:
        return None
    try:
        text = _FRACTION.sub(r"\1", str(ts)).replace("Z", "+00:00")
        return datetime.datetime.fromisoformat(text).timestamp()
    except (TypeError, ValueError):
        return None


def _iso_z(epoch: float) -> str:
    return datetime.datetime.fromtimestamp(
        epoch, datetime.timezone.utc).isoformat().replace("+00:00", "Z")


def _load_json(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return None
