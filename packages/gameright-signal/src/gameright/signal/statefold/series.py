from __future__ import annotations
from .vocabulary import DEFAULT_SERIES_POINTS, DEFAULT_SERIES_SPAN_MS, FIG_DAY_MS, FIG_HOUR_MS, FIG_KIND_TYPES, LONG_SERIES_POINTS, LONG_SERIES_SPAN_MS, norm_type, ts_ms
from .fold import Fold


def figures(ordered: list[dict], now_ms: float) -> dict:
    """The movement figures' counts (#1081) over the window:
    per counted kind, the last hour's count and the last
    day's — the page's movementFigures counting, with the
    window choice and the rate left to the page's own words."""
    hour = [0] * len(FIG_KIND_TYPES)
    day = [0] * len(FIG_KIND_TYPES)
    for e in ordered:
        n = norm_type(e.get("type"))
        age = now_ms - ts_ms(e.get("occurred_at"))
        for i, types in enumerate(FIG_KIND_TYPES):
            if n in types:
                if age <= FIG_HOUR_MS:
                    hour[i] += 1
                if age <= FIG_DAY_MS:
                    day[i] += 1
    return {"types": [list(types) for types in FIG_KIND_TYPES],
            "hour": hour, "day": day}


def users_at(samples: list, t_ms: float):
    """The Users count as observed at a moment: the last
    sample at or before it, else the first sample — the
    page's usersAt over the endpoint's own read samples
    (each /feed and /state read notes its viewer count)."""
    if not samples:
        return 0
    value = samples[0][1]
    for at, v in samples:
        if at * 1000.0 <= t_ms:
            value = v
        else:
            break
    return value


def _series(ordered: list[dict], times: list[float],
            samples: list) -> dict:
    """The monitors' series over the given sample times: one
    incremental fold, finished at each sample, counting the
    prefix as the page's countsAt folds it — the same fold,
    so the chart and the scene cannot disagree."""
    fold = Fold()
    pts = []
    index = 0
    for t in times:
        while index < len(ordered) and \
                ts_ms(ordered[index].get("occurred_at")) <= t:
            fold.add(ordered[index])
            index += 1
        fold.finish()
        counts = fold.counts()
        pts.append({"t": t, "desks": counts["desks"],
                    "workers": counts["workers"],
                    "users": users_at(samples, t)})
    return {"t0": times[0], "t1": times[-1], "pts": pts}


def default_series(ordered: list[dict], now_ms: float,
                   samples: list) -> dict:
    """The monitors' default window: the last 10 minutes
    ending at the serve, 41 points at 15-second spacing."""
    step = DEFAULT_SERIES_SPAN_MS / (DEFAULT_SERIES_POINTS - 1)
    times = [now_ms - DEFAULT_SERIES_SPAN_MS + i * step
             for i in range(DEFAULT_SERIES_POINTS)]
    return _series(ordered, times, samples)


def long_series(ordered: list[dict], now_ms: float,
                samples: list) -> dict:
    """The expansion's reach: the standing 24-hour window as
    97 computed points at 15-minute spacing — points and
    counts, never events."""
    step = LONG_SERIES_SPAN_MS / (LONG_SERIES_POINTS - 1)
    times = [now_ms - LONG_SERIES_SPAN_MS + i * step
             for i in range(LONG_SERIES_POINTS)]
    return _series(ordered, times, samples)


def point_counts(ordered: list[dict], t_ms: float) -> dict:
    """The scrub's exact read: the counts as they stood at
    one moment, folded from the journal at that moment.
    The read's shape is the two figures it has always
    carried — the standing desks and the desk workers;
    the record's counts carry the job holders beside
    them, and the point read is not that record."""
    fold = Fold()
    for e in ordered:
        if ts_ms(e.get("occurred_at")) <= t_ms:
            fold.add(e)
    fold.finish()
    counts = fold.counts()
    return {"desks": counts["desks"], "workers": counts["workers"]}
