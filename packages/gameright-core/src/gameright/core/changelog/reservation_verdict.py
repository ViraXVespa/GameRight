from __future__ import annotations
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
from .reservations import Reservation, _reservation_board, load_reservations
from .links import _repo_slug


def _unmet_conditions(reservation: Reservation, board: dict) -> list[str]:
    """The reservation's conditions the board's evidence shows unmet,
    each in plain words."""
    unmet: list[str] = []
    for kind, number in reservation.conditions:
        if kind == "issue-closed":
            if board["states"].get(number) != "CLOSED":
                unmet.append(
                    f"issue #{number} stands open — the condition is "
                    f"that it stands closed"
                )
        elif kind == "board-clear-except":
            others = sorted(n for n in (board["open"] or []) if n != number)
            if others:
                named = ", ".join(f"#{n}" for n in others[:10])
                more = f" and {len(others) - 10} more" if len(others) > 10 else ""
                unmet.append(
                    f"the board carries open issues beyond #{number}: "
                    f"{named}{more} — the condition is that every "
                    f"other issue stands closed"
                )
    return unmet


def reservation_verdict(root: Path, version: Version) -> tuple[bool, list[str]]:
    """``(refused, lines)`` for naming ``version`` at assemble
    (issue #1327). A version the record does not name is not the
    guard's business: not refused, no lines, no board read. A
    reserved version is refused while its conditions stand unmet on
    the board, and refused — with the unreadability named — when the
    record or the board cannot be read at all; it proceeds only on
    evidence the act itself read: its conditions met on the board,
    or the Author's word standing on the record in the lift form.
    The two lifts are never confused: the line that lets a cut
    proceed names which form lifted it."""
    reservations, problem = load_reservations(root)
    if problem:
        return True, [
            f"assemble is refused: {problem} — no version can be "
            f"shown unreserved against a record the guard cannot "
            f"read, so nothing was assembled"
        ]
    match = next((r for r in reservations if r.version == version), None)
    if match is None:
        return False, []
    head = f"{version} stands reserved"
    if match.reason:
        head += f" — {match.reason}"
    slug = _repo_slug(root)
    if slug is None:
        return True, [
            f"assemble --version {version} is refused: {head}, and "
            f"the guard could not read its conditions: the tree's "
            f"origin is not a github.com remote whose board it can "
            f"read. Nothing was assembled"
        ]
    board = _reservation_board(slug, match)
    if board is None:
        return True, [
            f"assemble --version {version} is refused: {head}, and "
            f"the guard could not read its conditions from the "
            f"board ({slug}) in this act. Nothing was assembled"
        ]
    unmet = _unmet_conditions(match, board)
    if not unmet:
        return False, [
            f"reservation: {head} — its conditions read met on the "
            f"board ({slug}) in this act, and the reservation lifts "
            f"on that evidence"
        ]
    if board["lift"]:
        return False, [
            f"reservation: {head} — lifted by the Author's word on "
            f"the record: the line 'Reservation-Lift: {version}' "
            f"stands in a comment by the repo's owner on issue "
            f"#{match.lift_issue}"
        ]
    lines = [f"assemble --version {version} is refused: {head}"]
    lines.extend(f"unmet condition: {entry}" for entry in unmet)
    if match.lift_issue is not None:
        lines.append(
            f"the reservation lifts when its conditions read met "
            f"on the board ({slug}), or when the Author's word "
            f"lifts it on the record — the line 'Reservation-Lift: "
            f"{version}' in a comment by the repo's owner on issue "
            f"#{match.lift_issue}"
        )
    else:
        lines.append(
            f"the reservation lifts when its conditions read met "
            f"on the board ({slug})"
        )
    lines.append("nothing was assembled")
    return True, lines
