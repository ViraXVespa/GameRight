from __future__ import annotations
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal.assigner import (  # noqa: E402
    FORM_COMPARED, FORM_COMPUTED, KIND,
    PoolIssue, Reading, bar_for, compare_dispatch, computed_event,
    compared_event, compute_shadow, parse_standing_order,
    read_declaration,
)




R = "ViraXVespa/GameRight"


NOW = 1_800_000_000.0


QUEUE_RECORD = 900


def issue(number, **kw):
    return PoolIssue(number=number, **kw)


def board(*issues):
    return {i.number: i for i in issues}


def shadow(issues, order, landed=10, declaration=None):
    if landed in issues and declaration is not None:
        issues[landed].declaration = declaration
    return compute_shadow(R, landed, "worker-1", 42, issues, order,
                          QUEUE_RECORD, NOW)
