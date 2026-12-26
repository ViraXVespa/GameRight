from __future__ import annotations
from .vocabulary import DESK_NO_JOURNAL, Divergence, GRACE_SECONDS, LiveSeat, SEAT_DUPLICATED, SEAT_NO_RECORD, STANDING_NO_SEAT, StandingWorker, canonical_ids
from .reported import _fingerprint


def compare(standing: list[StandingWorker], live: list[LiveSeat],
            now: float, grace: float = GRACE_SECONDS,
            reported_desks: set[str] | None = None
            ) -> list[Divergence]:
    """The comparison, pure: the divergences standing between
    the two sets at ``now``, each judged against the grace.
    Both sides canonicalize over their union, so a seat's two
    id forms meet under one name whichever side carries
    which. Standing workers under a desk declared
    reported-path-only (``reported_desks``, issue #1389) are
    not judged here at all: their ingress declared no
    readable substrate, so the seat comparison's verdicts
    (a seat that failed to dissolve, above all) do not
    apply to them — :func:`compare_reported` is their only
    judge. With no declarations passed, the comparison is
    exactly what it was before the mode existed."""
    reported = reported_desks or set()
    canon = canonical_ids(
        [w.name for w in standing] + [s.worker_id for s in live])
    standing_by: dict[str, list[StandingWorker]] = {}
    for worker in standing:
        if worker.desk in reported:
            continue
        standing_by.setdefault(canon[worker.name], []).append(worker)
    live_by: dict[str, LiveSeat] = {}
    for seat in live:
        live_by.setdefault(canon[seat.worker_id], seat)

    divergences: list[Divergence] = []
    for canonical, records in sorted(standing_by.items()):
        forms = sorted({r.name for r in records})
        desks = sorted({r.desk for r in records if r.desk})
        desk = desks[0] if len(desks) == 1 else ""
        if len(records) > 1:
            evidence = {
                "standing": [r.record_dict() for r in records],
                "forms": forms,
            }
            divergences.append(Divergence(
                form=SEAT_DUPLICATED, canonical=canonical, desk=desk,
                detail=(f"seat {canonical} stands {len(records)} times in "
                        f"the state record, under the forms "
                        f"{', '.join(forms)}"),
                evidence=evidence,
                fingerprint=_fingerprint(SEAT_DUPLICATED, evidence),
            ))
        if canonical not in live_by:
            last = max((r.last or 0.0) for r in records)
            if last and now - last < grace:
                continue  # a finish may be in flight; not yet a divergence
            evidence = {
                "standing": [r.record_dict() for r in records],
                "last": last or None,
            }
            divergences.append(Divergence(
                form=STANDING_NO_SEAT, canonical=canonical, desk=desk,
                detail=(f"seat {canonical} stands open in the state "
                        f"record with no live seat in the runtime's "
                        f"record — a finished seat that failed to "
                        f"dissolve"),
                evidence=evidence,
                fingerprint=_fingerprint(STANDING_NO_SEAT, evidence),
            ))
    for canonical, seat in sorted(live_by.items()):
        if canonical in standing_by:
            continue
        if seat.started_at and now - seat.started_at < grace:
            continue  # a start may be in flight; not yet a divergence
        evidence = {"live": seat.record_dict()}
        divergences.append(Divergence(
            form=SEAT_NO_RECORD, canonical=canonical, desk=seat.desk,
            detail=(f"seat {canonical} stands live in the runtime's "
                    f"record with no standing record in the state "
                    f"computation — a seat the state never formed"),
            evidence=evidence,
            fingerprint=_fingerprint(SEAT_NO_RECORD, evidence),
        ))
    return divergences


def compare_desks(live: list[LiveSeat], journal_desks: set[str],
                  now: float, grace: float = GRACE_SECONDS
                  ) -> list[Divergence]:
    """The desk-scale comparison, pure: the live seats
    grouped by their desk, read against the journal's desk
    set. A desk holding live seats and standing absent from
    the journal's set flags — by desk, not by worker. The
    grace is the seat classes' own, applied at the desk's
    oldest seat: a desk whose every live seat started inside
    the grace may simply not have been heard from yet; a
    desk with a seat standing past it has had its chance to
    arrive. A seat the runtime's record attributes to no
    desk groups under no desk — an unattributed seat is the
    worker classes' matter, and a desk is never guessed."""
    by_desk: dict[str, list[LiveSeat]] = {}
    for seat in live:
        if seat.desk:
            by_desk.setdefault(seat.desk, []).append(seat)
    divergences: list[Divergence] = []
    for desk, seats in sorted(by_desk.items()):
        if desk in journal_desks:
            continue
        oldest = min(s.started_at or now for s in seats)
        if now - oldest < grace:
            continue  # the desk's first word may be in flight
        evidence = {
            "live": [s.record_dict() for s in seats],
            "journal_desks": sorted(journal_desks),
        }
        divergences.append(Divergence(
            form=DESK_NO_JOURNAL, canonical=desk, desk=desk,
            detail=(f"desk {desk} holds {len(seats)} live seat(s) in "
                    f"the runtime's record and no presence at all in "
                    f"the journal's desk set — a desk the signaling "
                    f"system never provisioned"),
            evidence=evidence,
            fingerprint=_fingerprint(DESK_NO_JOURNAL, evidence),
            by_desk=True,
        ))
    return divergences
