from __future__ import annotations
from .dispositions import DISPOSITIONS, PARK_KEYS, _ROUTE_KEYS


def _row(
    step_name: str,
    outcome: str,
    raw: object,
    by_name: dict[str, dict],
    positions: dict[str, int],
    problems: list[str],
) -> dict | None:
    """One row, validated, or None (problems named). A row
    is a bare disposition word (only a payload-free
    disposition can stand so) or a mapping naming its
    route and exactly its disposition's payload keys."""
    where = f"the stops row for {step_name}/{outcome}"
    if isinstance(raw, str):
        if not raw.strip():
            problems.append(
                f"{where} is empty — name its disposition "
                f"(one of: {', '.join(DISPOSITIONS)})"
            )
            return None
        spec: dict = {"route": raw.strip()}
    elif isinstance(raw, dict):
        spec = raw
    else:
        problems.append(
            f"{where} is {raw!r} — write the disposition as "
            "one word (retry) or as a mapping naming route: "
            "and the payload its disposition carries"
        )
        return None
    route = spec.get("route")
    if route is None:
        problems.append(
            f"{where} names no route — write route: "
            f"{' | '.join(DISPOSITIONS)} (retry runs the "
            "step once more, re-enter re-enters an earlier "
            "step, park puts the stop to a person)"
        )
        return None
    if not isinstance(route, str) or route.strip() not in DISPOSITIONS:
        problems.append(
            f"{where} sets route to {route!r}, which is not "
            f"a disposition (the dispositions are "
            f"{', '.join(DISPOSITIONS)})"
        )
        return None
    route = route.strip()
    extra = [str(key) for key in spec if key != "route" and key not in _ROUTE_KEYS[route]]
    if extra:
        problems.append(
            f"{where} routes to {route} but also sets "
            f"{', '.join(extra)} — a {route} row carries "
            + (
                "no payload: the disposition is the whole row"
                if route == "retry"
                else f"only {', '.join(_ROUTE_KEYS[route])} beside route:"
            )
        )
        return None
    if route == "retry":
        return {"route": "retry"}
    if route == "re-enter":
        target = spec.get("step")
        if target is None:
            problems.append(
                f"{where} routes to re-enter but names no "
                "step — write step: with the step the run "
                "re-enters (the corrective edit's row names "
                "implement)"
            )
            return None
        if not isinstance(target, str) or target.strip() not in by_name:
            problems.append(
                f"{where} re-enters step {target!r}, which "
                "the declaration does not declare — a "
                "re-entry enters one of the declared steps"
            )
            return None
        target = target.strip()
        if target == step_name:
            problems.append(
                f"{where} re-enters its own step — running "
                "the step again is retry's shape; route to "
                "retry, or name the earlier step the run "
                "re-enters"
            )
            return None
        if positions[target] >= positions[step_name]:
            problems.append(
                f"{where} re-enters step {target!r}, which "
                "the declaration names after "
                f"{step_name!r} — re-entry enters a step "
                "that has already run: name a step declared "
                "above this one"
            )
            return None
        return {"route": "re-enter", "step": target}
    row: dict = {"route": "park"}
    complete = True
    for key in PARK_KEYS:
        value = spec.get(key)
        if not isinstance(value, str) or not value.strip():
            problems.append(
                f"{where} routes to park but names no "
                f"{key} — a park carries all four parts: a "
                "question (what the person is asked), a "
                "recommendation (what the table advises), a "
                "default (what stands if no answer comes) "
                "and a deadline (when the answer is owed "
                "by); a park missing a part is a hang with "
                "better manners"
            )
            complete = False
        else:
            row[key] = value.strip()
    return row if complete else None
