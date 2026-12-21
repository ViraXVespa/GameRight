"""The landing wake's address (issue #1519).

A merge reads the predecessor's successor declaration
(``conventions.parse_successor`` / ``assigner.read_declaration``,
the §4.2 form) and delivers one wake. An issue target
delivers to that issue's holder. An act target — a
release, a handover, a desk-level signal, with no issue
reference — delivers to the holder the declaration names
(its ``owner``), with the same payload. A missing
declaration, an explicit terminal, a trigger that is not
this merge, or an act that names no holder delivers to
no one. The count says which of those happened, so a
silent act is not recorded as a delivery and a delivery
is not recorded as silence.
"""

from __future__ import annotations

import re

_ISSUE_REF = re.compile(r"#(\d+)")

DELIVERED_TO_ACT = "delivered-to-act"
DELIVERED_TO_ISSUE = "delivered-to-issue"
DELIVERED_TO_NONE = "none"


def successor_ref(successor) -> str | None:
    """The issue reference in the successor's target, or
    None when the target names no issue. An act is None
    here on purpose — no issue number is invented."""
    if successor is None or getattr(successor, "terminal", False):
        return None
    match = _ISSUE_REF.search(getattr(successor, "target", "") or "")
    if not match:
        return None
    return f"#{match.group(1)}"


def landing_wake_address(successor, *, trigger: str = "on-merge") -> str:
    """``delivered-to-issue``, ``delivered-to-act``, or
    ``none``."""
    if successor is None or getattr(successor, "terminal", False):
        return DELIVERED_TO_NONE
    named = getattr(successor, "trigger", "") or ""
    if named and named != trigger:
        return DELIVERED_TO_NONE
    target = (getattr(successor, "target", "") or "").strip()
    if not target:
        return DELIVERED_TO_NONE
    if successor_ref(successor):
        return DELIVERED_TO_ISSUE
    owner = (getattr(successor, "owner", "") or "").strip()
    if owner:
        return DELIVERED_TO_ACT
    return DELIVERED_TO_NONE


def landing_wake_count(delivery) -> str:
    """The pass's addressing count. A delivery that did
    not happen is ``landing-wake:none``, never an omitted
    count."""
    if not delivery:
        return f"landing-wake:{DELIVERED_TO_NONE}"
    return str(delivery.get("count") or f"landing-wake:{DELIVERED_TO_NONE}")


def landing_wake_delivery(*, pr, merged_at, predecessor, successor,
                          staging_form, issue_holder: str = ""):
    """The wake, or None when the address is none.

    The payload is the same for an issue and an act: the
    PR, its merged-at, the predecessor, the successor,
    and the staging form. An act is addressed to the
    declaration's owner. An issue is addressed to the
    holder the caller read, or to the declaration's owner
    when the caller has not named a separate holder."""
    address = landing_wake_address(successor)
    if address == DELIVERED_TO_NONE:
        return None
    if address == DELIVERED_TO_ACT:
        inbox = (successor.owner or "").strip()
    else:
        inbox = (issue_holder or successor.owner or "").strip()
        if not inbox:
            inbox = successor_ref(successor) or ""
        if not inbox:
            return None
    return {
        "addressing": address,
        "count": f"landing-wake:{address}",
        "inbox": inbox,
        "payload": {
            "pr": pr,
            "merged_at": merged_at,
            "predecessor": predecessor,
            "successor": successor.target,
            "staging_form": staging_form,
        },
    }
