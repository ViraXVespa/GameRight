from __future__ import annotations


# The cause vocabulary (#563), carried on the freshness
# reads `roadmap._freshness` computes: "board" when a surface
# still agrees with the source as stored and only board
# state has moved since the render; "source" when it
# disagrees with the source itself.
BOARD = "board"


SOURCE = "source"


_FRESHNESS_PHRASES = {
    (SOURCE, "behind"): (
        "behind the source as stored — this change's own "
        "source edits left it behind"
    ),
    (BOARD, "behind"): (
        "behind the board's derived state only — it agrees "
        "with the source as stored; the lag is the stored "
        "statuses'"
    ),
    (None, "behind"): "behind the source as stored",
}


def problems_of(found) -> list[str]:
    """The raw problem lines a check Found carries, lifted
    from its printed form (the `- ` bullets `_problems_found`
    writes); a degraded check's appended derivation note and
    its regeneration notes are not bullets and never lift."""
    if not found.fields.get("problems"):
        return []
    return [ln[2:] for ln in found.lines if ln.startswith("- ")]


def _pending(freshness: list) -> list:
    """The freshness entries awaiting regeneration: every
    surface not current."""
    return [entry for entry in freshness if entry[1] != "current"]


def fixable(
    divergence: list,
    derived_freshness: list,
    blind_freshness: list,
    problems: list[str],
) -> bool:
    """Whether `--fix` has a remedy it performs: a divergence
    (render --sync-stored) or a surface behind or missing on
    either judge's basis (the render). Authored-source
    problems alone are not fixable here: the render does not
    cure a format or citation defect, and the report names
    them as standing instead."""
    if problems:
        return False
    return bool(
        divergence
        or _pending(derived_freshness)
        or _pending(blind_freshness)
    )


def _summary(
    problems: list[str],
    divergence: list,
    derived: list,
    blind_pending: list,
    derived_only: list,
    live: bool,
) -> str:
    if (
        not problems and not divergence and not derived
        and not blind_pending and not derived_only
    ):
        if live:
            return (
                "no problems and no divergence — the surfaces "
                "stand current on both judges' bases"
            )
        return (
            "no problems and no divergence under the "
            "board-blind judge — the only judge that could "
            "sit; the board itself was not read, so the "
            "state is UNMEASURED against it"
        )
    parts: list[str] = []
    if problems:
        parts.append(
            f"the source carries {len(problems)} problem(s) "
            "in authored content — the check names them below"
        )
    if divergence:
        parts.append(
            f"stored-vs-derived divergence — "
            f"{len(divergence)} item(s) store a status the "
            "board has moved past"
        )
    if derived:
        parts.append(
            f"stated divergence — "
            f"{len(derived)} item(s) stand ahead of the "
            "board on their stated evidence (standing, named, "
            "not a defect)"
        )
    if blind_pending:
        parts.append(
            f"{len(blind_pending)} surface(s) await the "
            "landing regeneration on the stored basis"
        )
    if derived_only:
        parts.append(
            f"{len(derived_only)} surface(s) stand behind "
            "the board's derived state only — the stored "
            "statuses lag, not the surfaces"
        )
    return "; ".join(parts)
