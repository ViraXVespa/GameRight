from __future__ import annotations
from ..statefold import (
    FIG_KIND_TYPES,
    HOUSE_DESKS,
    STALE_AGE_SECONDS,
    TRACKED_FIRING_OUTCOMES,
    desk_for,
    desk_name,
    desk_style,
    item_ref,
    item_title,
    norm_type,
    type_class,
)
from .vocabulary import SERIES_MAX_POINTS, _DB


def _figures(c: _DB, now: float) -> dict:
    hour = [0] * len(FIG_KIND_TYPES)
    day = [0] * len(FIG_KIND_TYPES)
    for kind, n in c.all(
        "SELECT kind, COUNT(*) FROM standing_figure_hits"
        " WHERE at >= ? GROUP BY kind",
        (now - 86400.0,),
    ):
        idx = int(kind)
        if 0 <= idx < len(day):
            day[idx] = int(n)
    for kind, n in c.all(
        "SELECT kind, COUNT(*) FROM standing_figure_hits"
        " WHERE at >= ? GROUP BY kind",
        (now - 3600.0,),
    ):
        idx = int(kind)
        if 0 <= idx < len(hour):
            hour[idx] = int(n)
    return {
        "types": [list(types) for types in FIG_KIND_TYPES],
        "hour": hour,
        "day": day,
    }


def series(db, *, postgres: bool) -> dict:
    """The samples series in the page's shape. The series
    is not part of the state composition (GR #1690, the
    Author's ruling: a state read carries current state
    only) — it answers behind its own route, and past
    SERIES_MAX_POINTS the points stride, so that read
    stays bounded however long the history stands."""
    rows = _DB(db, postgres).all(
        "SELECT at, desks, workers, users FROM standing_samples"
        " ORDER BY at, id"
    )
    pts = [
        {
            "t": float(at) * 1000.0,
            "desks": int(desks),
            "workers": int(workers),
            "users": int(users),
        }
        for at, desks, workers, users in rows
    ]
    if not pts:
        return {"t0": 0.0, "t1": 0.0, "pts": []}
    if len(pts) > SERIES_MAX_POINTS:
        # The bound (GR #1690): stride the points to the
        # cap, first and last kept — the chart's shape
        # stands over the whole span, and the read's body
        # stops growing with the journal.
        stride = -(-len(pts) // SERIES_MAX_POINTS)
        bounded = pts[::stride]
        if bounded[-1] is not pts[-1]:
            bounded.append(pts[-1])
        pts = bounded
    return {"t0": pts[0]["t"], "t1": pts[-1]["t"], "pts": pts}


def counts_at(db, at: float, *, postgres: bool) -> dict:
    row = _DB(db, postgres).one(
        "SELECT desks, workers FROM standing_samples"
        " WHERE at <= ? ORDER BY at DESC, id DESC LIMIT 1",
        (float(at),),
    )
    if row is None:
        return {"desks": 0, "workers": 0}
    return {"desks": int(row[0]), "workers": int(row[1])}
