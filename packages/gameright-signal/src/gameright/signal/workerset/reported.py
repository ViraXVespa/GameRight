from __future__ import annotations
import hashlib
import json
from dataclasses import dataclass, field
from .vocabulary import Divergence, REPORTED_STALL, STALL_AFTER


def _fingerprint(form: str, basis: dict) -> str:
    """A fingerprint of the state the flag was computed
    from, in the board flags' discipline: a changed state
    yields a new fingerprint."""
    text = "|".join([form, json.dumps(basis, sort_keys=True)])
    return hashlib.sha1(text.encode("utf-8")).hexdigest()[:12]


@dataclass
class ReportedWorker:
    """One standing worker of a reported-path-only ingress
    (issue #1389): standing open, carrying lifecycles, under
    a desk a declaration covers — the record as the state
    computation serves it, in any name form (an outside
    ingress names its workers by its own task and slice
    ids, not by this runtime's agent ids, so the seat
    form's name test does not apply)."""

    name: str
    desk: str = ""
    open_item: str | None = None
    last: float | None = None  # the last movement's moment, epoch seconds
    lifecycles: int = 0

    def record_dict(self) -> dict:
        return {
            "name": self.name, "desk": self.desk,
            "open_item": self.open_item, "last": self.last,
            "lifecycles": self.lifecycles,
        }


def reported_from_record(record: dict,
                         desks: set[str]) -> list[ReportedWorker]:
    """The reported standing set in a state record: workers
    standing open, carrying lifecycles, under a desk a
    reported-path-only declaration covers (``ingressmodes``
    reads the declarations; this takes the desks they
    cover, as the comparison's staged input)."""
    out: list[ReportedWorker] = []
    if not desks:
        return out
    for worker in (record.get("workers") or {}).values():
        if not worker.get("open"):
            continue
        lifecycles = worker.get("lifecycles") or {}
        if not lifecycles:
            continue
        desk = str(worker.get("desk") or "")
        if desk not in desks:
            continue
        last = worker.get("last")
        out.append(ReportedWorker(
            name=str(worker.get("name") or ""),
            desk=desk,
            open_item=worker.get("openItem"),
            last=float(last) if isinstance(last, (int, float)) else None,
            lifecycles=len(lifecycles),
        ))
    return out


def compare_reported(workers: list[ReportedWorker], now: float,
                     stall_after: float = STALL_AFTER,
                     timers: dict[str, float] | None = None
                     ) -> list[Divergence]:
    """The reported comparison, pure (issue #1389): a
    reported-path-only ingress's standing workers, judged
    on their reported path alone. A worker whose last
    movement stands older than its desk's stall timer with
    its finish unreported reads as a **stall, marked
    observed** — the reading the declaration promises. No
    death is inferred: the class is a stall, its evidence
    carries the observed reading, and nothing in this
    family derives a died signal from a reported path.
    ``timers`` carries each desk's declared timer where a
    declaration states one; the default stands for the
    rest."""
    divergences: list[Divergence] = []
    for worker in sorted(workers, key=lambda w: (w.desk, w.name)):
        timer = (timers or {}).get(worker.desk, stall_after)
        last = worker.last or 0.0
        if last and now - last <= timer:
            continue  # inside its timer: a finish may still be coming
        evidence = {
            "standing": worker.record_dict(),
            "last": last or None,
            "stall_after": timer,
            "reading": "observed",
        }
        divergences.append(Divergence(
            form=REPORTED_STALL, canonical=worker.name,
            desk=worker.desk,
            detail=(f"reported worker {worker.name} at desk "
                    f"{worker.desk} stands open past its stall "
                    f"timer ({timer:.0f}s) with no finish "
                    f"reported — read as an observed stall; no "
                    f"death is inferred from a reported-path-only "
                    f"ingress"),
            evidence=evidence,
            fingerprint=_fingerprint(REPORTED_STALL, evidence),
            by_reported=True,
        ))
    return divergences
