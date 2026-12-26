from __future__ import annotations
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal.departure import (  # noqa: E402
    DEPARTED, GRACEFUL_EXIT, main, open_and_supervise, supervise,
)
from gameright.signal.envelope import make_event  # noqa: E402




def _canon(journal) -> list[str]:
    return [event.canonical() for _, event in journal.read().events]


def _finish(worker: str, desk: str = "Build"):
    return make_event(
        GRACEFUL_EXIT, occurred_at=10.0, observed_at=10.0, provenance="reported",
        source_key=f"grace:{worker}", source_record={"worker": worker},
        ingress="cli", sub_contact=desk, worker=worker,
        summary=f"{worker} stood down",
    )


def _start(worker: str, at: float, desk: str = "Build"):
    return make_event(
        "worker.started", occurred_at=at, observed_at=at,
        provenance="reported", source_key=f"start:{worker}:{at}",
        source_record={"worker": worker}, ingress="cli",
        sub_contact=desk, worker=worker, summary=f"{worker} started",
    )


def _finish_at(worker: str, at: float, desk: str = "Build"):
    return make_event(
        GRACEFUL_EXIT, occurred_at=at, observed_at=at, provenance="reported",
        source_key=f"grace:{worker}:{at}", source_record={"worker": worker},
        ingress="cli", sub_contact=desk, worker=worker,
        summary=f"{worker} stood down",
    )
