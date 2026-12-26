from __future__ import annotations
from gameright.signal.sources import (
    CommentRecord,
    FlagRecord,
    GateRecord,
    IssueRecord,
    JobRecord,
    PRRecord,
    WorkerRecord,
)
from suitekit import OBSERVED_BUDGET, R, R2, REPORTED_BUDGET, T0, World, check_bar


CLAIM = """## Claim record (§4.1)
- **Claimant:** GameRight desk
- **Claimed at:** 2026-12-17 06:00 CST
- **Expected next movement:** PR opened
- **By when:** 2026-12-17 09:00 CST
- **GUIP step:** Implement
"""


SUCCESSOR = """## Successor declaration (§4.2)
- **Successor:** open GR #11 (owner: HQ desk) on-merge
"""


PROOF = """## Proof packet (§4.3)
- **PR:** #20
- **CI:** success on the merged head
- **Verification:** the suite's items, run locally, all green
"""


def issue(number: int, **kw) -> IssueRecord:
    return IssueRecord(repo=R, number=number, title=kw.pop("title", f"issue {number}"),
                       state=kw.pop("state", "open"), **kw)


def qjob(job_id: str, **kw) -> dict:
    base = {"id": job_id, "title": job_id, "kind": "dd", "created_at": T0}
    base.update(kw)
    return base


def qentry(entry_id: str, **kw) -> dict:
    base = {"id": entry_id, "title": entry_id, "staged_at": T0, "status": "staged", "kind": "dd"}
    base.update(kw)
    return base


PACKET_DEFAULT = """## Decision packet
- **Question:** Which store backs the journal?
- **Options:** SQLite; JSONL
- **Recommendation:** SQLite
- **Default:** SQLite
- **Deadline:** 2026-12-17 07:00 CST
"""


PACKET_RESERVED = """## Decision packet
- **Question:** May the listings be published?
- **Options:** yes; no
- **Recommendation:** no
- **Reserved:** yes
- **Deadline:** 2026-12-17 07:00 CST
"""


def world_journal(tmp_path):
    from gameright.signal.journal import SqliteJournal

    return SqliteJournal(tmp_path / "concurrent.db")
