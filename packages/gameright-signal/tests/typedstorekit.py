from __future__ import annotations
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal.envelope import make_event  # noqa: E402
from gameright.signal.sources import CommentRecord, IssueRecord  # noqa: E402




DSN_ENV = "GAMERIGHT_TEST_POSTGRES_DSN"


R = "ViraXVespa/GameRight"


T0 = 1_000_000.0


def worker_event(kind: str, at: float, number: int, worker: str):
    return make_event(
        kind, occurred_at=at, observed_at=at, provenance="reported",
        source_key=f"test:{kind}:{number}:{worker}:{at}",
        ingress="test", repo="GameRight", worker=worker,
        sub_contact="GameRight",
        refs={"issue_ref": f"GameRight#{number}"},
        summary=f"GameRight#{number} {kind}",
    )


def record(number: int, **kw) -> dict:
    base = IssueRecord(repo=R, number=number, title=f"issue {number}",
                       state="open", **kw)
    return base.record_dict()
