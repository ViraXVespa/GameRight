from __future__ import annotations
from ..agentroutes import AXIS_NAMES, RouteError, classify, vector_text
from ..flowrun import (
    _RUN_ID_RE,
    _attempt_of,
    _diff_change_set,
    _record_path,
    _standing_entry,
    _write_record,
    read_record,
    run_dir,
)
from ..routedecl import Profile, declared_routes


VERDICT_NAME = "review.md"


DISPOSITION_ROUTE = "opposite-route"


DISPOSITION_ENGINE = "opposite-engine"


DISPOSITION_SAME = "same-engine"


def route_distance(
    one: dict[str, str], two: dict[str, str]
) -> tuple[str, ...]:
    """The axes two capability vectors differ on, in model
    order — the route distance between two seats, axis by
    axis (agentroutes.classify's difference, between any
    two vectors)."""
    return tuple(axis for axis in AXIS_NAMES if one[axis] != two[axis])


def _route_word(profile: Profile) -> str:
    """A profile's route in plain words: the named route it
    rides, else the preset its own vector is exactly, else
    its own vector unnamed."""
    if profile.route:
        return f"the {profile.route} route"
    exact, _near = classify(profile.vector)
    if exact:
        return f"the {exact} route, by its own declaration"
    return "its own declared route"


def _seat_record(profile: Profile) -> dict:
    """A seat's stated form for the record: the
    profile, the route it rides (None when the profile
    declares its own vector), and the vector itself."""
    return {
        "profile": profile.name,
        "route": profile.route,
        "vector": dict(profile.vector),
    }


def pick_seat(builder: Profile, roster: list[Profile]) -> dict:
    """The review seat for a builder, chosen from the
    declared roster by route distance.

    Returns the seat as the record carries it: the reviewer
    (a Profile), the disposition, the distance (the axes the
    reviewer's vector differs from the builder's on), and
    the reason in plain words. Every profile but the builder
    qualifies — it differs in engine by standing at all —
    and the farthest route wins; a roster naming no profile
    but the builder seats the builder itself under the
    same-engine disposition."""
    others = [p for p in roster if p.name != builder.name]
    if not others:
        return {
            "reviewer": builder,
            "disposition": DISPOSITION_SAME,
            "distance": (),
            "reason": (
                "the declared roster names no profile but the "
                "builder, so no opposite seat stands: the "
                "builder reviews its own work — the same-engine "
                "disposition, named here rather than fallen "
                "back to silently"
            ),
        }
    ranked = sorted(
        range(len(others)),
        key=lambda i: (
            -len(route_distance(builder.vector, others[i].vector)),
            i,
        ),
    )
    best = others[ranked[0]]
    distance = route_distance(builder.vector, best.vector)
    tied = [
        others[i]
        for i in ranked[1:]
        if len(route_distance(builder.vector, others[i].vector))
        == len(distance)
    ]
    if distance:
        reason = (
            f"{best.name} rides {_route_word(best)}, which "
            f"differs from the builder's route on "
            f"{', '.join(distance)} — the greatest route "
            f"distance standing among the {len(others)} other "
            "declared profile(s), so the seat differs from "
            "the builder in route and in engine"
        )
        disposition = DISPOSITION_ROUTE
    else:
        reason = (
            f"no declared profile rides a route differing "
            f"from the builder's; {best.name} rides the same "
            f"route ({_route_word(best)}) and differs in "
            "engine alone — the rule seats a reviewer that "
            "differs in engine or route, and this seat "
            "differs in engine"
        )
        disposition = DISPOSITION_ENGINE
    if tied:
        reason += (
            "; it stood tied at that distance with "
            + ", ".join(p.name for p in tied)
            + ", and declaration order breaks the tie"
        )
    return {
        "reviewer": best,
        "disposition": disposition,
        "distance": distance,
        "reason": reason,
    }


def read_verdict(text: str) -> tuple[str, list[str], str]:
    """(form, paths, problem) for a deposited review.

    ``approved`` when the first standing line's first word
    is APPROVE; ``patch`` when the deposit is a unified
    diff — its paths read out by the change-set reader;
    otherwise no form, and the problem names the grammar
    the deposit was owed."""
    first = next(
        (line.strip() for line in text.splitlines() if line.strip()),
        "",
    )
    if first and first.split(None, 1)[0] == "APPROVE":
        return "approved", [], ""
    paths, _statuses = _diff_change_set(text)
    has_header = any(
        line.startswith("diff --git ") for line in text.splitlines()
    )
    if paths or has_header:
        return "patch", paths, ""
    return "", [], (
        "the deposited review speaks neither verdict form: "
        "its first line does not open with APPROVE, and it "
        "is not a unified diff — the review's grammar is "
        "APPROVE on the first line, or a patch"
    )


def _refusal(lines: list[str], fields: dict) -> tuple[str, list[str], dict, None]:
    return "FAIL", lines, fields, None


def _review_of(record: dict) -> dict | None:
    """The run's review act, if one stands: the record's
    reviews list holds at most one — a run gets one review,
    as it gets one corrective edit."""
    reviews = record.get("reviews") or []
    return reviews[0] if reviews else None


def _seat_lines(record: dict, entry: dict) -> list[str]:
    """The seat rendered: builder and reviewer beside their
    routes, the disposition and its reason — the same
    stated form the record carries, in words."""
    builder = entry["builder"]
    seat = entry["seat"]
    lines = [
        f"  builder: {builder['profile']} — "
        f"{vector_text(builder['vector'])}",
        f"  seat: {seat['reviewer']} — "
        f"{vector_text(seat['vector'])}",
    ]
    if seat["disposition"] == DISPOSITION_ROUTE:
        lines.append(
            "  disposition: opposite-route — the seat "
            "differs from the builder on "
            + ", ".join(seat["distance"])
            + f" (route distance {len(seat['distance'])} "
            "of 4)"
        )
    elif seat["disposition"] == DISPOSITION_ENGINE:
        lines.append(
            "  disposition: opposite-engine — the seat "
            "rides the builder's route and differs in "
            "engine alone"
        )
    else:
        lines.append(
            "  disposition: same-engine — the builder "
            "reviews its own work; the disposition is named, "
            "not a silent fallback"
        )
    lines.append(f"  reason: {seat['reason']}")
    return lines
