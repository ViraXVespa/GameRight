from __future__ import annotations
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal.envelope import make_event  # noqa: E402
from gameright.signal.journal import (  # noqa: E402
    GENESIS,
    HEALTH_ADVANCE_BUDGET,
    SqliteJournal,
    _chain,
)




def event(source_key: str, occurred_at: float):
    return make_event(
        "worker.started",
        occurred_at=occurred_at,
        observed_at=occurred_at,
        provenance="reported",
        source_key=source_key,
        source_record={},
        ingress="test",
        repo="ViraXVespa/GameRight",
        summary=f"event {source_key}",
    )


def bulk_fill(journal: SqliteJournal, count: int, base: float = 1000.0) -> None:
    """Rows in the append path's own shape, inserted in bulk —
    the standing scale-specimen build."""
    prev = GENESIS
    rows = []
    for i in range(count):
        ev = event(f"bulk:{i}", base + i)
        prev = _chain(prev, ev)
        rows.append((ev.event_id, ev.dedupe_key, ev.type, ev.occurred_at,
                     ev.observed_at, ev.provenance, ev.repo,
                     ev.canonical(), prev))
    journal._db.executemany(
        "INSERT INTO events (event_id, dedupe_key, type, occurred_at,"
        " observed_at, provenance, repo, envelope, chain)"
        " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", rows)
    journal._db.commit()


class UnansweringJournal:
    """A journal whose store does not answer its probe."""

    def health(self):
        raise RuntimeError("the store is wedged")
