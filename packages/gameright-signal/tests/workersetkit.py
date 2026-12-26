from __future__ import annotations
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal.workerset import (  # noqa: E402
    DESK_NO_JOURNAL, GRACE_SECONDS, OUT_OF_ORDER_FILL, REPORTED_STALL,
    SEAT_DUPLICATED, SEAT_NO_RECORD, STANDING_NO_SEAT, DeclaredOrder,
    Fill, LiveSeat, ReportedWorker, StandingWorker, canonical_ids,
    compare, compare_desks, compare_fills, compare_reported,
    desks_from_record, emit_worker_flags, flag_key, live_from_workers,
    reported_from_record, standing_from_record,
)




NOW = 1_800_000_000.0


HOUR = 3600.0


FULL = "c793378f-1fd9-4a17-b044-42102efe7b93"


SHORT = "c793378f"


OTHER = "24a61c82-29c3-4c7c-b302-2a056596ba5b"


THIRD = "0b2c22b2-1111-4222-8333-444455556666"


def standing(name, desk="GameRight", last=NOW - 2 * HOUR, lifecycles=1):
    return StandingWorker(name=name, desk=desk, open_item="GameRight#1",
                          last=last, lifecycles=lifecycles)


def live(worker_id, desk="GameRight", started_at=NOW - 2 * HOUR):
    return LiveSeat(worker_id=worker_id, desk=desk, started_at=started_at)
