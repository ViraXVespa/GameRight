from __future__ import annotations
from .derive import Derivation


def _derivation_line(d: Derivation, cited: int) -> str | None:
    """The provenance line a generation surface prints about the
    state it just rendered: that the board was read (and where
    it disagrees with the stored fallback), or that it could not
    be and the state shown is source-state, UNMEASURED. None
    when the roadmap cites nothing — there is nothing to derive
    and nothing to confess."""
    if not cited:
        return None
    if d.live:
        parts: list[str] = []
        if d.changed:
            parts.append(
                f"{len(d.changed)} item(s) differ from the source's "
                f"stored status ({', '.join(d.changed)})"
            )
        if d.derived:
            ids = ", ".join(iid for iid, _board in d.derived)
            parts.append(
                f"{len(d.derived)} item(s) stand ahead of the "
                f"board's derivation on their `ahead:` "
                f"stated evidence ({ids}) — their stored status is "
                "the state the surfaces carry"
            )
        if parts:
            line = (
                "state derived live from GitHub issues: "
                + "; ".join(parts)
            )
        else:
            line = (
                "state derived live from GitHub issues: every cited "
                "item's derived state agrees with the source"
            )
        if d.disputed:
            line += (
                f"; {len(d.disputed)} item(s) carry disputed label "
                f"families ({', '.join(d.disputed)}) — `issues` "
                "names the disagreements"
            )
        return line
    return (
        f"state NOT derived: {d.note}; the state shown is the "
        "source's stored status — source-state, UNMEASURED "
        "against the board"
    )


def _row_axis_line(d: Derivation, cited: int) -> str | None:
    """The row axis's own provenance line, printed beside the
    state derivation line: the axis names its degradation
    itself (no code-map, or measurement unread) rather than
    blanking silently. None when the axis ran whole, when
    nothing is cited, or when the board itself was not read —
    the state line already names that failure for every axis."""
    if not cited or not d.live or not d.row_note:
        return None
    return d.row_note


def _door_axis_line(d: Derivation, cited: int) -> str | None:
    """The door axis's own provenance line, printed beside
    the row axis's: the axis names its degradation itself
    (no routes file, an unreadable one, or measurement
    unread) rather than blanking silently. None under the
    same conditions as the row axis's line."""
    if not cited or not d.live or not d.door_note:
        return None
    return d.door_note
