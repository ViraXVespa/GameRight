from __future__ import annotations
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))





R = "ViraXVespa/GameRight"


DESKS = {"GameRight": "GameRight", "DepthDriver": "DepthDriver",
         "WhatDwellsBelow": "WhatDwellsBelow"}


T0 = 2_000_000.0


def ev(kind, repo=R, refs=None, source_key="", summary=""):
    return {"type": kind, "repo": repo, "refs": refs or {},
            "source_key": source_key or f"fixture:{kind}",
            "event_id": f"eid-{kind}-{refs.get('issue', refs.get('pr', ''))}"
            if refs else f"eid-{kind}",
            "summary": summary or f"{repo} fixture {kind}",
            "occurred_at": T0}
