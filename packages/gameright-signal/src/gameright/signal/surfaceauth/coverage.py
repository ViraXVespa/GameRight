"""Setup coverage, read as one composition over the
registry's two tables (GR #2743's settlement, GR #2766's
build): per instance, its type's setup population with
each element's standing and ground.

The machinery half is derived from the layer's own
record — the row's enrolment for the credential, the
surface observations and the deliveries for the route
forms, the same record the standing surface-activity
read (GR #2753) reads — never a second store. Two
route forms stand with no layer record to derive
from — the claims read and the signed state read
leave none (the hole GR #2753's pricing named, its
record's build GR #2760's) — and their standing reads
open with that ground stated, not papered over. The
stated half — the bundle taken up, and its cadence —
stands on the row's uptake columns, recorded by the
enroll act's statement form; the layer fabricates
neither element."""
from __future__ import annotations


def _split(text: str) -> list[str]:
    """A type row's list fact, stored comma-joined, as
    its members."""
    return [part for part in (p.strip() for p in (text or "").split(",")) if part]


def read_coverage(rows) -> list[dict]:
    """The coverage composition over a rows store (the
    registry's SurfaceRows): one entry per instance,
    its elements in its type's population order, the
    routes element carrying each route form's own
    (standing, ground) pair."""
    types = {t["id"]: t for t in rows.type_rows()}
    out = []
    for row in rows.all():
        kind = types.get(row.get("type_id") or 0)
        routes = _split(kind["route_forms"]) if kind else []
        population = _split(kind["setup_population"]) if kind else []
        observed = rows.count_observations(row["key"])
        addressed, acked = rows.count_deliveries(row["key"])
        route_reads = {}
        for form in routes:
            if form in ("events", "observations"):
                route_reads[form] = (observed > 0,
                                     f"{observed} observation row(s) under"
                                     " the instance's source keys")
            elif form == "deliveries-read":
                route_reads[form] = (addressed > 0,
                                     f"{addressed} deliver(ies) addressed"
                                     " to the instance")
            elif form == "deliveries-ack":
                route_reads[form] = (acked > 0,
                                     f"{acked} of them standing"
                                     " delivered (the ack's mark)")
            else:
                route_reads[form] = (None,
                                     "no layer record of this route stands"
                                     " — its standing is not derivable yet")
        elements = []
        for element in population:
            if element == "credential":
                elements.append((element, bool(row["enrolled"]),
                                 "the row's enrolment" if row["enrolled"]
                                 else "no enrolment stands on the row"))
            elif element == "routes":
                elements.append((element, route_reads))
            elif element == "bundle":
                elements.append((element, bool(row["uptake_bundle_at"]),
                                 "stated by the surface's uptake"
                                 if row["uptake_bundle_at"] else
                                 "not stated — the surface's uptake states it"))
            elif element == "cadence":
                elements.append((element, bool(row["uptake_cadence"]),
                                 f"stated: {row['uptake_cadence']}"
                                 if row["uptake_cadence"] else
                                 "not stated — the surface's uptake states it"))
        out.append({"key": row["key"], "type": row.get("type") or "",
                    "display_name": row.get("display_name") or "",
                    "desk": row["desk"], "elements": elements})
    return out
