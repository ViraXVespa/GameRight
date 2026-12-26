from __future__ import annotations
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal.envelope import make_event  # noqa: E402
from gameright.signal.sources import CommentRecord, FixtureGitHub, IssueRecord  # noqa: E402
from gameright.signal.staffing import (  # noqa: E402
    DEFAULT_HOLD_SECONDS, buildable_heads, evaluate, issue_claimed,
    open_members, parse_pools,
)




R = "ViraXVespa/GameRight"


DD = "ViraXVespa/DepthDriver"


DESK = "GameRight desk"


T0 = 1_000_000.0


POOLS = parse_pools([
    {"name": "GameRight pool", "desk": DESK, "repos": [R], "order": 5},
])


def started(worker: str, at: float, desk: str = DESK, ref: str = ""):
    return make_event(
        "worker.started", occurred_at=at, observed_at=at, provenance="reported",
        source_key=f"test:{worker}:{at}", ingress="test", sub_contact=desk,
        worker=worker, refs={"issue_ref": ref} if ref else {},
        summary=f"{worker} started",
    )


def finished(worker: str, at: float, desk: str = DESK):
    return make_event(
        "worker.finished", occurred_at=at, observed_at=at, provenance="reported",
        source_key=f"test:{worker}:fin:{at}", ingress="test", sub_contact=desk,
        worker=worker, summary=f"{worker} finished",
    )


def board(heads: int = 3) -> FixtureGitHub:
    gh = FixtureGitHub(now=T0)
    for n in range(1, heads + 1):
        gh.add_issue(IssueRecord(repo=R, number=100 + n, title=f"buildable {n}", state="open"))
    return gh


def two_workers() -> list:
    return [started("w1", T0), started("w2", T0)]


def started_readonly(worker: str, at: float, desk: str = DESK, ref: str = ""):
    """A started event carrying the read-only standing in its
    refs — the form the runtime adapter derives from a worker
    record the dispatching desk stated read-only (#1453)."""
    return make_event(
        "worker.started", occurred_at=at, observed_at=at, provenance="reported",
        source_key=f"test:{worker}:{at}", ingress="test", sub_contact=desk,
        worker=worker, refs={"issue_ref": ref, "readonly": True} if ref
        else {"readonly": True},
        summary=f"{worker} started",
    )
