from __future__ import annotations
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal import statefold  # noqa: E402
from gameright.signal.envelope import make_event  # noqa: E402




NOW = 1_800_000_000.0


def ev(type_, at, **fields):
    fields.setdefault("provenance", "reported")
    fields.setdefault("ingress", "test")
    return make_event(
        type_, occurred_at=at, observed_at=at,
        source_key=fields.pop("source_key", f"{type_}:{at}:{len(str(fields))}"),
        source_record={}, **fields)


def record(events, now=NOW, samples=(), journal_total=None):
    pairs = [(i + 1, e) for i, e in enumerate(events)]
    return statefold.build_record(pairs, now=now, samples=list(samples),
                                  journal_total=journal_total)
