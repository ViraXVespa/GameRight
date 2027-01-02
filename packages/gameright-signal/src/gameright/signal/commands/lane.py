from __future__ import annotations
from gameright.core.found import Found
from .activity import _span
from .common import _emit, _layer_connect, _stamp


def _parse_parent(ref: str):
    """One parent ref in the standing OWNER/REPO#N
    form, or None where the text does not stand in
    it."""
    repo, _, number = (ref or "").partition("#")
    owner, _, name = repo.partition("/")
    if not owner or not name or not number.isdigit():
        return None
    return owner, name, int(number)


def _pr_clause(card: dict) -> str:
    """The carrying PR's standing, in the verdict
    composition's own words: its row's state, and
    its checks as the composition judges them —
    green with the settled count, red naming the
    failing runs, unsettled naming the wait. Where
    no PR stands linked, the absence stands as
    itself, in the activity read's named form."""
    if card["pr_number"] is None:
        return "no carrying PR stands linked in the layer"
    ref = (f"{card['pr_repo_name']}#{card['pr_number']}")
    verdict = card["verdict"] or {}
    state = verdict.get("state", "unknown")
    if state == "green":
        checks = (f"checks green "
                  f"({verdict['fields']['checks']} runs settled)")
    elif state == "red":
        checks = (f"checks red — failing: "
                  f"{', '.join(verdict['failing'])}")
    elif state == "unsettled" and verdict.get("pending"):
        checks = (f"checks unsettled — waiting on "
                  f"{', '.join(verdict['pending'])}")
    elif state == "unsettled":
        checks = ("checks unsettled — no checks stand "
                  "on its row for its standing head")
    else:
        checks = "checks unknown — no verdict derived for it"
    return f"PR {ref} {card['pr_state']}, {checks}"


def _card_line(card: dict, now) -> str:
    """One lane card's line, mechanically: its
    standing, its worker and last movement (or the
    named absence), and its carrying PR's standing
    (or the named absence)."""
    ref = f"{card['repo_name']}#{card['number']}"
    if card["worker_name"] is None:
        worker = "no worker stands on its record"
    else:
        worker = f"worker {card['worker_name']}"
        if card["last_movement"] is not None:
            worker += (
                f", last movement "
                f"{_stamp(card['last_movement'])} "
                f"({_span(card['last_movement'], now)} ago)")
    return (f"{ref}: {card['state']} — {worker}; "
            f"{_pr_clause(card)}")


def lane_cmd(ctx) -> tuple[str, dict]:
    """The lane report (issue #2861): one parent
    card's emergency lane rendered from the read
    layer's derivation (``standing_lane_cards``)
    alone — per lane card, its standing, its
    worker's last movement, and the carrying PR's
    check standing from the layer's ingested
    GitHub record, composed by the layer's own
    verdict composition. The lines are the report:
    mechanical, deterministic, in seconds — the
    form that replaces an agent waking to curl the
    served state and compose prose. The parent
    stands as OWNER/REPO#N (default: the Monitor
    phase parent, ViraXVespa/GameRight#2709); the
    lane is the parent's children carrying the
    emergency mark — the Priority field standing at
    critical (GR #3187) — as the
    layer states both. A line the layer cannot
    state stands as its named absence on the
    card's own line — a worker or a carrying PR
    the record does not carry is stated as
    standing nowhere, never filled in.
    The DSN comes from --dsn, from a deployment
    that declares the domain layer, or from the
    DSN environment variable; it is never printed."""
    from ..domainread.lane import read_lane

    ref = str(getattr(ctx.args, "parent", "") or "").strip()
    if not ref:
        ref = "ViraXVespa/GameRight#2709"
    parsed = _parse_parent(ref)
    if parsed is None:
        return _emit(ctx, Found(
            lines=[f"the parent stands as OWNER/REPO#N; "
                   f"{ref!r} does not"],
            status="FAIL", fields={"ok": False}))
    owner, name, number = parsed
    db, refusal = _layer_connect(ctx)
    if refusal is not None:
        return _emit(ctx, refusal)
    assert db is not None
    try:
        lane = read_lane(db, owner, name, number)
        if lane["parent"] is None:
            return _emit(ctx, Found(
                lines=[f"no card {name}#{number} stands "
                       f"in the layer"],
                status="FAIL", fields={"ok": False}))
        cards = lane["cards"]
        lines = [
            f"{name}#{number}'s emergency lane — "
            f"{len(cards)} cards, read {_stamp(lane['now'])}"
        ]
        if not cards:
            lines.append(
                "no card stands in the lane as the "
                "layer states it")
        lines.extend(_card_line(card, lane["now"])
                     for card in cards)
        return _emit(ctx, Found(
            lines=lines, status="PASS",
            fields={"ok": True,
                    "parent": f"{name}#{number}",
                    "cards": [c["number"] for c in cards]}))
    finally:
        db.close()
