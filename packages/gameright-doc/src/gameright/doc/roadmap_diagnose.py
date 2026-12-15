"""The roadmap regeneration diagnosis, composed (issue #726,
re-grounded by #733).

`gameright doc roadmap diagnose` performs the reading the
retired read-roadmap-staleness skill carried as prose: the
check under both judges (the board-reading one and the
board-blind one, CI's), each rendered surface's freshness
named on its judge's own basis with the cause that separates
the two reads, the stored-vs-derived divergence with its
sync remedy, and the landing regeneration named as the
freshness remedy no change owes. The shape audit denominated
the skill mechanical, so the reading stands here as
machinery. This module composes the report from the check's
own outputs — its problem lines, lifted verbatim, and the
freshness reads `_freshness` computed under each judge; a
cause is never invented here — it arrives with the freshness
read, keyed to the comparisons the check itself made.

Since #757 the report carries a second disagreement class
beside the divergence: the denominated states — items whose
stored status stands ahead of the board's derivation on
their `ahead:` denomination. They are composed as their own
section, named distinctly from the board-moved divergence,
and they are never a verdict input: a denominated state is
standing by design, and no remedy in this report moves it.
"""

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
    denominated: list,
    blind_pending: list,
    derived_only: list,
    live: bool,
) -> str:
    if (
        not problems and not divergence and not denominated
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
    if denominated:
        parts.append(
            f"denominated divergence — "
            f"{len(denominated)} item(s) stand ahead of the "
            "board on their denomination (standing, named, "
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


def compose(
    *,
    live: bool,
    note: str,
    cited: bool,
    derived_status: str,
    derived_problems: list[str],
    blind_status: str,
    blind_problem_count: int,
    divergence: list,
    denominated: list,
    derived_freshness: list,
    blind_freshness: list,
) -> tuple[list[str], str, dict]:
    """The diagnosis: (lines, status, fields).

    The verdict: FAIL when either judge reports a problem in
    the authored source, or a stored-vs-derived divergence
    stands (authored source data the board has moved past —
    its remedy is the sync bridge, and the diagnosis names
    it); INFO when the board could not be read and nothing
    stands against the tree (never a silent PASS over unread
    reality); PASS otherwise. A surface behind or missing is
    NOT a verdict input (#733): its freshness is the landing
    regeneration's office — the diagnosis reports it per
    judge, on each judge's own basis, so the pair of reads
    shows exactly what the landing will refresh and what
    only the stored statuses lag on. A denominated state
    (#757) is not a verdict input either: it stands in its
    own section below, named distinctly from the divergence
    — the divergence is a lag with a remedy, the denominated
    state is a standing lead resting on named evidence."""
    problems = derived_problems
    blind_pending = _pending(blind_freshness)
    # A surface behind on the stored basis is listed once,
    # on the landing basis; a surface behind only on the
    # derived basis is the divergence's face, listed apart.
    listed_on_stored = {
        subject for subject, _state, _cause in blind_pending
    }
    derived_only = [
        entry for entry in _pending(derived_freshness)
        if entry[0] not in listed_on_stored
    ]
    if problems or divergence:
        status = "FAIL"
    elif not live and cited:
        status = "INFO"
    else:
        status = "PASS"
    lines = [
        "diagnosis: " + _summary(
            problems, divergence, denominated, blind_pending,
            derived_only, live,
        )
    ]
    if live:
        lines.append("board: read live from GitHub issues")
    else:
        lines.append(
            f"board: NOT read — {note}; every verdict below is "
            "source-state, UNMEASURED against the board"
        )
    if divergence:
        lines.append(
            f"stored-vs-derived divergence — {len(divergence)} "
            "item(s) store a status the board has moved past:"
        )
        lines += [
            f"- item {iid}: stored '{old}' -> derived '{new}'"
            for iid, old, new in divergence
        ]
    if denominated:
        lines.append(
            f"denominated divergence — {len(denominated)} "
            "item(s) stand ahead of the board on their "
            "denomination (standing, named, not a defect):"
        )
        lines += [
            f"- item {iid}: stored '{old}' stands ahead of "
            f"the board's derived '{new}' on its "
            f"denomination: {text}"
            for iid, old, new, text in denominated
        ]
    # The cause a behind surface carries is the derived
    # judge's read of it (the blind read separates no causes);
    # a surface listed on the stored basis still names the
    # cause the board-reading judge found for it.
    cause_by_subject = {
        subject: cause
        for subject, state, cause in derived_freshness
        if state == "behind"
    }
    for subject, state, _cause in blind_pending:
        if state == "missing":
            lines.append(
                f"- {subject}: not rendered — the landing "
                "regeneration writes it"
            )
        else:
            cause = cause_by_subject.get(subject) if live else None
            lines.append(
                f"- {subject}: "
                + _FRESHNESS_PHRASES[(cause, "behind")]
            )
    for subject, _state, _cause in derived_only:
        lines.append(
            f"- {subject}: "
            + _FRESHNESS_PHRASES[(BOARD, "behind")]
        )
    for line in problems:
        lines.append(f"- source problem: {line}")
    if divergence:
        lines.append(
            "remedy (divergence): run `gameright doc roadmap "
            "render --sync-stored` to bring the stored statuses "
            "along with the render"
        )
    if blind_pending:
        lines.append(
            "remedy (regeneration): none owed in this change — "
            "the auto-render regenerates the surfaces at "
            "landing, verified idempotent on the landed tree; "
            "run `gameright doc roadmap render` here only to "
            "refresh them inside this change"
        )
    if problems:
        lines.append(
            "the source problem(s) stand as the check states "
            "them; diagnose names no remedy for them"
        )
    derived_pending = _pending(derived_freshness)
    if live:
        lines.append(
            f"judges: the board-reading judge stands "
            f"{derived_status} ({len(problems)} problem(s), "
            f"{len(derived_pending)} surface(s) awaiting "
            f"regeneration); the board-blind judge stands "
            f"{blind_status} ({blind_problem_count} problem(s), "
            f"{len(blind_pending)} surface(s) awaiting "
            "regeneration) — the pair a fix must satisfy together"
        )
    else:
        lines.append(
            f"judges: only the board-blind judge could sit; it "
            f"stands {derived_status} "
            f"({len(problems)} problem(s), "
            f"{len(blind_pending)} surface(s) awaiting "
            "regeneration)"
        )
    fields = {
        "problems": len(problems),
        "divergence": len(divergence),
        "denominated": len(denominated),
        "regen": len(blind_pending),
    }
    return lines, status, fields
