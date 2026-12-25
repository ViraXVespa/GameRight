from __future__ import annotations
from dataclasses import dataclass, field
from pathlib import Path
from ..changelogpool import (
    BUMPS,
    ENTRY_RE,
    KINDS,
    Entry,
    EntryError,
    Version,
    apply_bump,
    declared_reset,
    declared_version,
    is_working_name,
    largest_bump,
    load_entries,
    next_version,
    parse_entry,
    parse_mode_declaration,
    parse_version,
    read_entries_toggle,
    read_mode,
)
from ..found import _git, _root, git_stand_down
from gameright.core import changelog as _changelog


# ---------------------------------------------------------------------------
# reserved versions (issue #1327): a version the releaser may not cut
# while its reservation stands. The declaration is data in the tree —
# which version, why, the board conditions that lift it, and the issue
# a lift by the Author's word stands on — beside ``changelog/mode``,
# so it travels with the scheme to every tree that carries one. The
# conditions' *state* is never read from the tree and never taken from
# the caller: at the cutting act the guard reads the board itself
# through the house's one gh seam, so the hand that cuts cannot edit
# the evidence in the same act.
# ---------------------------------------------------------------------------

RESERVATIONS_REL = "changelog/reservations"


@dataclass
class Reservation:
    """One reserved version: its reason, the board conditions that
    lift it (``(kind, issue number)`` pairs), and the issue a lift by
    the Author's word stands on (``None``: conditions are the only
    lift this reservation carries)."""

    version: Version
    reason: str
    conditions: list[tuple[str, int]]
    lift_issue: int | None


_RESERVATION_CONDITIONS = ("issue-closed", "board-clear-except")


def load_reservations(root: Path) -> tuple[list[Reservation], str | None]:
    """The tree's reserved versions, or a problem naming why the
    record cannot be read. No file: no reservations — the standing
    form for a tree that reserves nothing. A file that stands but
    cannot be parsed is a problem, never a silent empty set: a guard
    that cannot read its record cannot show any version unreserved.

    The grammar, one block per version::

        version: 0.4.0
        reason: <why the version stands reserved>
        condition: issue-closed 820
        condition: board-clear-except 820
        lift-issue: 1327

    A ``version:`` line opens a block; ``#`` lines and blank lines
    are ignored. Anything else refuses the whole record, by line.
    """
    path = root / RESERVATIONS_REL
    if not path.is_file():
        return [], None
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        return [], f"{RESERVATIONS_REL} is not readable: {exc}"
    reservations: list[Reservation] = []
    block: dict | None = None

    def flush() -> str | None:
        nonlocal block
        if block is None:
            return None
        if not block["conditions"] and block["lift_issue"] is None:
            return (
                f"{RESERVATIONS_REL}: the reservation of "
                f"{block['version']} names no conditions and no lift "
                f"issue — a reservation nothing can lift is a ban, "
                f"not a reservation"
            )
        reservations.append(
            Reservation(
                version=block["version"],
                reason=block["reason"],
                conditions=block["conditions"],
                lift_issue=block["lift_issue"],
            )
        )
        block = None
        return None

    for lineno, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        key, sep, value = line.partition(":")
        key, value = key.strip(), value.strip()
        if not sep or not value:
            return [], f"{RESERVATIONS_REL}:{lineno}: not a 'key: value' line: {raw!r}"
        if key == "version":
            problem = flush()
            if problem:
                return [], problem
            try:
                version = parse_version(value)
            except EntryError:
                return [], f"{RESERVATIONS_REL}:{lineno}: {value!r} is not a version (M.m.p)"
            if any(r.version == version for r in reservations):
                return [], f"{RESERVATIONS_REL}:{lineno}: {version} is reserved twice"
            block = {"version": version, "reason": "", "conditions": [], "lift_issue": None}
            continue
        if block is None:
            return [], f"{RESERVATIONS_REL}:{lineno}: '{key}:' stands before any 'version:' block"
        if key == "reason":
            block["reason"] = value
        elif key == "condition":
            parts = value.split()
            if len(parts) != 2 or parts[0] not in _RESERVATION_CONDITIONS:
                return [], (
                    f"{RESERVATIONS_REL}:{lineno}: a condition is "
                    f"'condition: <kind> <issue>' with kind one of "
                    f"{', '.join(_RESERVATION_CONDITIONS)}; read {value!r}"
                )
            try:
                number = int(parts[1])
            except ValueError:
                return [], f"{RESERVATIONS_REL}:{lineno}: {parts[1]!r} is not an issue number"
            block["conditions"].append((parts[0], number))
        elif key == "lift-issue":
            try:
                block["lift_issue"] = int(value)
            except ValueError:
                return [], f"{RESERVATIONS_REL}:{lineno}: {value!r} is not an issue number"
        else:
            return [], f"{RESERVATIONS_REL}:{lineno}: unknown key {key!r}"
    problem = flush()
    if problem:
        return [], problem
    return reservations, None


def _reservation_board(slug: str, reservation: Reservation) -> dict | None:
    """The board's evidence for one reservation, read in the act
    through the gh seam, or ``None`` when any part of it cannot be
    read — the caller refuses on ``None``, naming the unreadability,
    and never waves a reserved version through on a partial read."""
    states: dict[int, str] = {}
    for number in sorted({n for _kind, n in reservation.conditions}):
        data = _changelog._gh_json("issue", "view", str(number), "-R", slug, "--json", "state")
        if not isinstance(data, dict) or not isinstance(data.get("state"), str):
            return None
        states[number] = data["state"]
    open_numbers: list[int] | None = None
    if any(kind == "board-clear-except" for kind, _n in reservation.conditions):
        data = _changelog._gh_json(
            "issue", "list", "-R", slug, "--state", "open",
            "--limit", "1000", "--json", "number",
        )
        if not isinstance(data, list) or any(
            not isinstance(d, dict) or not isinstance(d.get("number"), int) for d in data
        ):
            return None
        open_numbers = [d["number"] for d in data]
    lift = False
    if reservation.lift_issue is not None:
        data = _changelog._gh_json(
            "issue", "view", str(reservation.lift_issue), "-R", slug,
            "--json", "comments",
        )
        if not isinstance(data, dict) or not isinstance(data.get("comments"), list):
            return None
        owner = slug.split("/", 1)[0]
        marker = f"Reservation-Lift: {reservation.version}"
        for comment in data["comments"]:
            if not isinstance(comment, dict):
                continue
            author = comment.get("author")
            if not isinstance(author, dict) or author.get("login") != owner:
                continue
            lines = [ln.strip() for ln in str(comment.get("body") or "").splitlines()]
            if marker in lines:
                lift = True
    return {"states": states, "open": open_numbers, "lift": lift}
