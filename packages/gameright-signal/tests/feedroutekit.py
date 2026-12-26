from __future__ import annotations
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal.envelope import make_event  # noqa: E402




HOUR = 3600.0


def event(source_key: str, occurred_at: float):
    return make_event(
        "issue.updated",
        occurred_at=occurred_at,
        observed_at=occurred_at,
        provenance="reported",
        source_key=source_key,
        source_record={},
        ingress="test",
        repo="ViraXVespa/GameRight",
        summary=f"event {source_key}",
    )
