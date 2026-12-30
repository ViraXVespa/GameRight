from __future__ import annotations

"""The surface-activity read (GR #2753): a
surface's footprint composed whole from the store,
in the read the desk takes.

The composition is the read layer's derivation
(``standing_surface_activity``): one row per
(surface, instance, route) carrying whether the
layer records the route at all, how many acts
stand, the last act's moment, and — for the
deliveries-ack route — how many addressed rows
still stand undelivered. This module reads those
rows and the surfaces' own rows and shapes them
for a surface; it derives nothing itself, so the
read a desk takes and any panel the serve composes
from the same view cannot disagree about a
surface's footprint.

The enrolment standing rides the same read
(GR #2851): per surface, the latest derived row of
``standing_surface_enrolments`` — the standing, the
moment its primary record carries, and the source
it derived from — carried in the read's
``enrolments`` member, keyed by surface.
"""

_COLUMNS = (
    "surface, instance, route, recorded,"
    " acts, last_act, pending"
)

#: The routes in their standing order, as the view
#: names them.
ROUTES = (
    "observations",
    "publish",
    "deliveries-read",
    "deliveries-ack",
    "deliveries-written",
    "claims-read",
    "state-read",
)


def _row(row) -> dict:
    return {
        "surface": row[0],
        "instance": row[1],
        "route": row[2],
        "recorded": bool(row[3]),
        "acts": int(row[4]),
        "last_act": row[5],
        "pending": int(row[6]),
    }


def read_activity(db) -> dict:
    """Every surface's footprint whole from the
    store: the surfaces' own rows (key, shape, desk,
    host, the enrolment moment), the view's rows,
    and the layer's own clock — the moment the
    read's silences are measured against, taken
    from the layer so a reader's clock never
    enters the figure."""
    surfaces = [
        {
            "key": row[0],
            "shape": row[1],
            "desk": row[2],
            "host": row[3],
            "enrolled_at": row[4],
        }
        for row in db.execute(
            "SELECT key, shape, desk, host, enrolled_at"
            " FROM surfaces ORDER BY key").fetchall()
    ]
    rows = [
        _row(row)
        for row in db.execute(
            f"SELECT {_COLUMNS}"
            " FROM standing_surface_activity"
            " ORDER BY surface, instance, route").fetchall()
    ]
    enrolments = {
        row[0]: {
            "surface": row[0],
            "standing": row[1],
            "at": row[2],
            "source": row[3],
        }
        for row in db.execute(
            "SELECT surface, standing, at, source"
            " FROM standing_surface_enrolments"
            " ORDER BY surface").fetchall()
    }
    now = db.execute("SELECT now()").fetchone()[0]
    return {"surfaces": surfaces, "rows": rows,
            "enrolments": enrolments, "now": now}
