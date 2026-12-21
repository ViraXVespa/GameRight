"""Delivery read-back for one drain (issue #1357).

The board router's delivery route verified by reading a
signal back, and that read failed on a different signal
each drain. One recorded failure was a PowerShell scratch
file whose body was a CLIXML error record (``#< CLIXML``)
rather than the signal. The signal was fine — a later
drain read it — so the flake is the read, not the
delivery. A read is idempotent. This module retries the
read only, and the drain record counts every retry and
names the condition. It does not write, and it does not
deliver again.
"""

from __future__ import annotations

from dataclasses import dataclass

#: The marker PowerShell writes when an error record is
#: serialized into a captured stream or a scratch file.
CLIXML_MARK = "#< CLIXML"
_BOM = "\ufeff"


def read_contaminated(body: object) -> bool:
    """True when a read came back as a CLIXML error record
    instead of the signal. A real signal is not this."""
    if not isinstance(body, str):
        return False
    text = body.lstrip(_BOM).lstrip()
    if text.startswith(CLIXML_MARK):
        return True
    head = text[:80]
    return "CLIXML" in head and "<Objs" in text[:200]


@dataclass
class DrainRecord:
    """One signal's read-back on a drain. ``retries`` counts
    reads after the first. ``condition`` names why a retry
    was needed, empty when the first read verified."""

    signal_id: str
    verified: bool
    retries: int
    condition: str


def verify_read(signal_id: str, reader, *, attempts: int = 3) -> DrainRecord:
    """Read ``signal_id`` back by calling ``reader``.

    ``reader`` returns the signal's body, or a contaminated
    scratch read, or None when the read missed. A
    contaminated body or a miss is a failed read: it is
    retried, and only the read is retried. ``attempts`` is
    the total number of reads, including the first."""
    retries = 0
    condition = ""
    total = attempts if attempts > 0 else 1
    for attempt in range(total):
        got = reader()
        if read_contaminated(got) or got is None:
            condition = ("powershell-clixml" if read_contaminated(got)
                         else "read-miss")
            if attempt + 1 < total:
                retries += 1
                continue
            return DrainRecord(signal_id, False, retries, condition)
        return DrainRecord(
            signal_id, True, retries, condition if retries else "")
    return DrainRecord(signal_id, False, retries, condition or "read-miss")


def verify_drain(signals: list, *, attempts: int = 3) -> list[DrainRecord]:
    """One drain: ``signals`` is ``(signal_id, reader)``
    pairs, each verified on its own. A flake on one signal
    does not fail the signal beside it, and does not
    re-deliver either."""
    return [verify_read(signal_id, reader, attempts=attempts)
            for signal_id, reader in signals]
