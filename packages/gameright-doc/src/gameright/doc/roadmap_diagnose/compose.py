from __future__ import annotations
from .judgement import BOARD, _FRESHNESS_PHRASES, _pending, _summary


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
    derived: list,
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
    only the stored statuses lag on. A stated state
    (#757) is not a verdict input either: it stands in its
    own section below, named distinctly from the divergence
    — the divergence is a lag with a remedy, the stated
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
            problems, divergence, derived, blind_pending,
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
    if derived:
        lines.append(
            f"stated divergence — {len(derived)} "
            "item(s) stand ahead of the board on their "
            "stated evidence (standing, named, not a defect):"
        )
        lines += [
            f"- item {iid}: stored '{old}' stands ahead of "
            f"the board's derived '{new}' on its "
            f"stated evidence: {text}"
            for iid, old, new, text in derived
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
        "derived": len(derived),
        "regen": len(blind_pending),
    }
    return lines, status, fields
