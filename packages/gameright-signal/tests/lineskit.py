from __future__ import annotations
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal.envelope import make_event  # noqa: E402




def event(summary="", line="", type="issue.updated"):
    return make_event(
        type,
        occurred_at=1000.0,
        observed_at=1000.5,
        provenance="reported",
        source_key=f"test:{type}:{summary[:12]}:{line[:12]}",
        source_record={},
        summary=summary,
        line=line,
    )
