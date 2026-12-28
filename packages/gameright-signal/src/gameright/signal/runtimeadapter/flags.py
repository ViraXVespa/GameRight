from __future__ import annotations
from ..envelope import FLAG_CLEARANCES, FLAG_SPECIES, OWNER_WORD_GIVEN, make_event
from ..sources import WorkerRecord


class EmissionRefused(ValueError):
    """An emission record the intake cannot derive, refused in
    plain words (#1577). The refusal is a visible state, not a
    silence: the deriver raises it with the reason, and the
    door carrying the record announces it where the record
    died — the carrying poller's log and its refused firing —
    before its cursor passes the line."""


def _derive_flag(adapter: "RuntimeAdapter", worker: WorkerRecord,
                 act: str, flag, at, now: float):
    """One flag record through the reported seam (#1693) — the
    conversion both emission shapes derive through: the stop's
    species, act and tree, or the clearance's form, validated
    here in the envelope's own grammar. A record missing its
    moment or its form's fields is refused in plain words
    (:class:`EmissionRefused`): a flag act never derives
    half-formed, and never skips silently."""
    if not isinstance(flag, dict):
        raise EmissionRefused(
            "a flag emission carries no flag record — the stop's "
            "species, act and tree, or the clearance's form, ride "
            "it, and a flag act without them states nothing")
    try:
        stamp = float(at)
    except (TypeError, ValueError):
        raise EmissionRefused(
            "a flag emission carries no moment — a flag act's "
            "identity is its moment, and no stamp is invented "
            "for it") from None
    if act == "flag-stopped":
        species = str(flag.get("species") or "")
        if species not in FLAG_SPECIES:
            raise EmissionRefused(
                "a flag-stopped emission states the flag's "
                "species — one of "
                + ", ".join(FLAG_SPECIES)
                + f"; this one states {species!r}")
        act_blocked = str(flag.get("act_blocked") or "")
        if not act_blocked.strip():
            raise EmissionRefused(
                "a flag-stopped emission names the act the flag "
                "blocked; this one names none")
        tree = str(flag.get("tree") or "")
        if not tree.strip():
            raise EmissionRefused(
                "a flag-stopped emission names the tree the seat "
                "stood in; this one names none")
        return adapter.report_flag_stopped(
            worker, now, species=species, act_blocked=act_blocked,
            tree=tree, at=stamp)
    clearance = str(flag.get("clearance") or "")
    if clearance not in FLAG_CLEARANCES:
        raise EmissionRefused(
            "a flag-cleared emission states the clearance's "
            "form — one of " + ", ".join(FLAG_CLEARANCES)
            + f"; this one states {clearance!r}")
    owner_word = str(flag.get("owner_word") or "")
    if owner_word and owner_word != OWNER_WORD_GIVEN:
        raise EmissionRefused(
            "a flag-cleared emission records the owner's "
            "word only as given — that her word was given, "
            "the authority the clearance answers to; this "
            f"one states {owner_word!r}")
    return adapter.report_flag_cleared(
        worker, now, clearance=clearance,
        owner_word=owner_word, at=stamp)
