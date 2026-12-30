from __future__ import annotations
from gameright.core.found import Found
from ..domainactivity.read import ROUTES
from .common import _emit, _layer_connect, _stamp


def _span(last, now) -> str:
    """The standing silence between the last act and
    the read's moment, in plain units."""
    if last is None or now is None:
        return ""
    seconds = max(0, int((now - last).total_seconds()))
    if seconds < 60:
        return f"{seconds}s"
    if seconds < 3600:
        return f"{seconds // 60}m"
    if seconds < 172800:
        return f"{seconds // 3600}h {seconds % 3600 // 60}m"
    return f"{seconds // 86400}d {seconds % 86400 // 3600}h"


def _route_line(route: dict, now, indent: str = "") -> str:
    name = route["route"]
    if not route["recorded"]:
        return (f"{indent}{name}: unrecorded — the layer "
                f"keeps no record of this route")
    if not route["acts"]:
        return f"{indent}{name}: no acts stand"
    line = (f"{indent}{name}: {route['acts']} acts, last "
            f"{_stamp(route['last_act'])}, silent "
            f"{_span(route['last_act'], now)}")
    if name == "deliveries-ack" and route["pending"]:
        line += f"; {route['pending']} standing undelivered"
    return line


def _aggregate(rows: list[dict]) -> list[dict]:
    """One surface's route rows from its instance
    rows: acts and pending summed, the last act the
    latest — presentation of the view's rows, in the
    chain command's shaping species."""
    by_route: dict[str, dict] = {}
    for row in rows:
        standing = by_route.get(row["route"])
        if standing is None:
            by_route[row["route"]] = dict(row)
            continue
        standing["acts"] += row["acts"]
        standing["pending"] += row["pending"]
        if row["last_act"] and (
                standing["last_act"] is None
                or row["last_act"] > standing["last_act"]):
            standing["last_act"] = row["last_act"]
    return [by_route[name] for name in ROUTES if name in by_route]


def _enrolment_line(meta: dict, enrolment) -> str:
    """A surface's enrolment standing, as the
    derivation states it (GR #2851): the standing,
    the moment its primary record carries, and the
    source it derived from. A cloud surface's store
    leg stands unobserved — its tokens are minted
    per request and no store stands on a host the
    derivation reads — stated in GR #2753's form: a
    named silence, never a zero and never a guess."""
    if enrolment is not None:
        line = (f"  enrolment: {enrolment['standing']}, "
                f"at {_stamp(enrolment['at'])} "
                f"({enrolment['source']})")
        if meta["shape"] == "cloud" and enrolment["source"] != "surface-store":
            line += ("; the store leg stands unobserved"
                     " — no store stands on a host the"
                     " derivation reads")
        return line
    if meta["shape"] == "cloud":
        return ("  enrolment: unobserved — no store "
                "stands on a host the derivation reads, "
                "and no derived row stands")
    return "  enrolment: no derived row stands"


def _surface_block(meta: dict, rows: list[dict], now,
                   instances: bool, enrolment=None) -> list[str]:
    lines = [
        f"{meta['key']} — {meta['desk']}, {meta['shape']}, "
        f"enrolled {_stamp(meta['enrolled_at'])}",
        _enrolment_line(meta, enrolment),
    ]
    if not instances:
        lines.extend(
            _route_line(route, now)
            for route in _aggregate(rows))
        return lines
    by_instance: dict[str, list[dict]] = {}
    for row in rows:
        by_instance.setdefault(row["instance"], []).append(row)
    for instance in sorted(by_instance):
        lines.append(f"  instance {instance}:")
        lines.extend(
            _route_line(route, now, indent="    ")
            for route in _aggregate(by_instance[instance]))
    return lines


def _summary_line(meta: dict, rows: list[dict], now) -> str:
    routes = _aggregate(rows)
    recorded = [r for r in routes if r["recorded"]]
    unrecorded = len(routes) - len(recorded)
    acts = sum(r["acts"] for r in recorded)
    lasts = [r for r in recorded if r["last_act"] is not None]
    if not lasts:
        return (f"{meta['key']}: no acts stand on any "
                f"recorded route; {unrecorded} routes "
                f"unrecorded")
    latest = max(lasts, key=lambda r: r["last_act"])
    return (f"{meta['key']}: {acts} acts over "
            f"{len(recorded)} recorded routes, last "
            f"{_stamp(latest['last_act'])} "
            f"({latest['route']}), silent "
            f"{_span(latest['last_act'], now)}; "
            f"{unrecorded} routes unrecorded")


def activity_cmd(ctx) -> tuple[str, dict]:
    """The surface-activity read (issue #2753): what
    a surface has done in the layer, route by route
    — last act, count, and standing silence — from
    the read layer's derivation
    (``standing_surface_activity``), so a surface's
    footprint is one read's answer instead of a hand
    census over the layer's tables. With a surface
    named, its routes stand in a handful of lines;
    with none named, one summary line per surface;
    --all carries every surface's route block, and
    --instances the per-instance rows in place of
    the surface aggregate. Every route stands
    recorded: publish, deliveries read, claims read
    and the signed /state read read from the serve's
    access record (issue #2760; they stood
    unrecorded until it landed, stated as unrecorded
    and never as a zero — the form the read keeps
    for any route the view ever marks unrecorded).
    Each surface's block carries its enrolment
    standing beside the footprint (issue #2851):
    the derived standing, its moment and its source,
    from the enrolment record the derivation keeps —
    a cloud surface's store leg stated unobserved,
    in the same named-silence form.
    The DSN comes from --dsn, from a deployment that
    declares the domain layer, or from the DSN
    environment variable; it is never printed."""
    from .. import domainactivity

    db, refusal = _layer_connect(ctx)
    if refusal is not None:
        return _emit(ctx, refusal)
    assert db is not None
    try:
        activity = domainactivity.read_activity(db)
        now = activity["now"]
        enrolments = activity.get("enrolments", {})
        metas = {s["key"]: s for s in activity["surfaces"]}
        by_surface: dict[str, list[dict]] = {}
        for row in activity["rows"]:
            by_surface.setdefault(row["surface"], []).append(row)
        named = str(
            getattr(ctx.args, "surface", "") or "").strip()
        whole = bool(getattr(ctx.args, "all", False))
        instances = bool(getattr(ctx.args, "instances", False))
        if named:
            meta = metas.get(named)
            if meta is None:
                return _emit(ctx, Found(
                    lines=[f"no surface named {named!r} "
                           f"stands in the layer"],
                    status="FAIL", fields={"ok": False}))
            if meta["shape"] == "persona":
                host = metas[meta["host"]]
                rows = [r for r in by_surface.get(host["key"], [])
                        if r["instance"] == named]
                lines = _surface_block(
                    host, rows, now, True,
                    enrolments.get(named)
                    or enrolments.get(host["key"]))
                return _emit(ctx, Found(
                    lines=lines, status="PASS",
                    fields={"ok": True, "surface": host["key"],
                            "instance": named}))
            lines = _surface_block(
                meta, by_surface.get(named, []), now, instances,
                enrolments.get(named))
            return _emit(ctx, Found(
                lines=lines, status="PASS",
                fields={"ok": True, "surface": named}))
        standing = [s for s in activity["surfaces"]
                    if s["shape"] != "persona"]
        if whole or instances:
            lines: list[str] = []
            for meta in standing:
                lines.extend(_surface_block(
                    meta, by_surface.get(meta["key"], []),
                    now, instances,
                    enrolments.get(meta["key"])))
            return _emit(ctx, Found(
                lines=lines or ["no surface stands in the layer"],
                status="PASS",
                fields={"ok": True,
                        "surfaces": [s["key"] for s in standing]}))
        lines = [
            _summary_line(meta, by_surface.get(meta["key"], []), now)
            for meta in standing
        ]
        return _emit(ctx, Found(
            lines=lines or ["no surface stands in the layer"],
            status="PASS",
            fields={"ok": True,
                    "surfaces": [s["key"] for s in standing]}))
    finally:
        db.close()
