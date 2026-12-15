"""The roadmap staleness diagnosis, composed (issue #726).

`gameright doc roadmap diagnose` performs the protocol the
retired read-roadmap-staleness skill carried as prose: the
check under both judges (the board-reading one and the
board-blind one, CI's), each stale surface's cause named,
the remedy that cause prescribes, and both judges' verdicts
stated as the pair a fix must satisfy. The shape audit
denominated the skill mechanical — a cause→remedy table over
causes the check itself names — so the protocol stands here
as machinery. This module classifies the check's own problem
lines and composes the report; `roadmap.py` runs the checks
and applies the remedies. Nothing here reads a tree or a
board, and a cause is never invented — an unnamed cause is
reported indeterminate, in the check's own terms.
"""

from __future__ import annotations

# The cause vocabulary, keyed to the shapes `_stale_problem`
# in roadmap.py prints (#563): classification is a read of the
# check's own words, never a second derivation.
BOARD = "board"
SOURCE = "source"
INDETERMINATE = "indeterminate"
MISSING = "missing"
OTHER = "other"

_BOARD_SHAPE = " is stale — the board moved under your branch"
_SOURCE_SHAPE = " is stale — your change staled the render"
_PLAIN_SHAPE = " is stale: run `gameright doc roadmap render`"
_MISSING_SHAPE = " is missing: run `gameright doc roadmap render`"

_CAUSE_PHRASES = {
    BOARD: (
        "stale — the board moved under your branch: the surfaces "
        "agree with the source as stored, but board state has "
        "moved since the render"
    ),
    SOURCE: (
        "stale — your change staled the render: the surfaces "
        "disagree with the source itself"
    ),
    INDETERMINATE: (
        "stale — no cause can be named: the derivation did not "
        "run, so the board and source causes cannot be told apart"
    ),
    MISSING: "missing — no rendered surface stands",
}


def classify_problem(line: str) -> tuple[str, str | None]:
    """One check problem line → (cause, subject). Any other
    problem is OTHER with no subject — carried verbatim, with
    no remedy named for it."""
    if _BOARD_SHAPE in line:
        return BOARD, line.split(" is stale — ", 1)[0]
    if _SOURCE_SHAPE in line:
        return SOURCE, line.split(" is stale — ", 1)[0]
    if _PLAIN_SHAPE in line:
        return INDETERMINATE, line.split(" is stale:", 1)[0]
    if _MISSING_SHAPE in line:
        return MISSING, line.split(" is missing:", 1)[0]
    return OTHER, None


def problems_of(found) -> list[str]:
    """The raw problem lines a check Found carries, lifted
    from its printed form (the `- ` bullets `_problems_found`
    writes); a degraded check's appended derivation note is
    not a bullet and never lifts."""
    if not found.fields.get("problems"):
        return []
    return [ln[2:] for ln in found.lines if ln.startswith("- ")]


def classify(problems: list[str]) -> dict[str, list]:
    """The problems grouped by cause: surface subjects for
    the staleness causes, the verbatim lines for OTHER."""
    out: dict[str, list] = {
        BOARD: [], SOURCE: [], INDETERMINATE: [], MISSING: [],
        OTHER: [],
    }
    for line in problems:
        cause, subject = classify_problem(line)
        out[cause].append(subject if subject is not None else line)
    return out


def fixable(
    causes: dict[str, list],
    live: bool,
    divergence: list[tuple[str, str, str]],
) -> bool:
    """Whether `--fix` has a remedy it performs: a divergence
    (render --sync-stored), a staled or missing surface (the
    render), or — only offline, since a live plain line
    separates into the named causes — an indeterminate stale
    line (the render, the offline line's own remedy).
    Board-movement staleness is never fixable here: its
    remedy starts with a merge this command does not perform."""
    if causes[BOARD]:
        return False
    if divergence or causes[SOURCE] or causes[MISSING]:
        return True
    return bool(causes[INDETERMINATE]) and not live


def _summary(
    causes: dict[str, list],
    divergence: list[tuple[str, str, str]],
    derived_problems: list[str],
    blind_problem_count: int,
    live: bool,
) -> str:
    if not derived_problems and not blind_problem_count and not divergence:
        if live:
            return (
                "no staleness — the surfaces agree with the state "
                "each judge reads, and no stored status diverges"
            )
        return (
            "no staleness under the board-blind judge — the only "
            "judge that could sit; the board itself was not read, "
            "so the state is UNMEASURED against it"
        )
    parts: list[str] = []
    if divergence and not derived_problems:
        parts.append(
            "stored-vs-derived divergence — the board-reading "
            "judge passes this tree and the board-blind judge "
            "fails it: the CI shape on a locally green tree"
        )
    if causes[BOARD]:
        parts.append(
            f"the board moved under this branch — "
            f"{len(causes[BOARD])} surface(s) stale against board "
            f"state, and this change did not stale them"
        )
    if causes[SOURCE] or causes[MISSING]:
        n = len(causes[SOURCE]) + len(causes[MISSING])
        parts.append(
            f"this change staled the render — {n} surface(s) "
            f"disagree with the source itself or stand missing"
        )
    if causes[INDETERMINATE]:
        parts.append(
            f"{len(causes[INDETERMINATE])} surface(s) stale "
            f"against the stored state, cause unnamed — the "
            f"derivation did not run"
        )
    if divergence and derived_problems:
        parts.append(
            f"and {len(divergence)} stored status(es) diverge "
            f"from the board"
        )
    if causes[OTHER]:
        parts.append(
            f"the check also reports {len(causes[OTHER])} "
            f"problem(s) that are not staleness"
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
    divergence: list[tuple[str, str, str]],
) -> tuple[list[str], str, dict, dict[str, list]]:
    """The diagnosis: (lines, status, fields, causes).

    The verdict mirrors `check`'s discipline: PASS when both
    judges stand green and nothing diverges; INFO when the
    board could not be read and the one judge that sat found
    nothing (never a silent PASS over unread reality); FAIL
    otherwise. The board-blind judge stands green at PASS, or
    at INFO with zero problems — its degraded clean verdict."""
    causes = classify(derived_problems)
    green = (
        not derived_problems and not blind_problem_count
        and not divergence
    )
    if green:
        status = "PASS" if (live or not cited) else "INFO"
    else:
        status = "FAIL"
    lines = [
        "diagnosis: " + _summary(
            causes, divergence, derived_problems,
            blind_problem_count, live,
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
    for cause in (BOARD, SOURCE, MISSING, INDETERMINATE):
        for subject in causes[cause]:
            lines.append(f"- {subject}: {_CAUSE_PHRASES[cause]}")
    for line in causes[OTHER]:
        lines.append(f"- not staleness: {line}")
    if causes[BOARD]:
        lines.append(
            "remedy (board movement): merge the base branch in "
            "and run `gameright doc roadmap render` — the merge "
            "is a git act this command does not perform"
        )
    if causes[SOURCE] or causes[MISSING]:
        lines.append(
            "remedy (staled render): run `gameright doc roadmap "
            "render` and review the refreshed surfaces as part "
            "of this change"
        )
    if divergence:
        lines.append(
            "remedy (divergence): run `gameright doc roadmap "
            "render --sync-stored` to bring the stored statuses "
            "along with the render"
        )
    if causes[INDETERMINATE]:
        lines.append(
            "remedy: none can be named until the board can be "
            "read — re-run where `gh` can read the board, and "
            "the causes separate"
        )
    if causes[OTHER]:
        lines.append(
            "the non-staleness problem(s) stand as the check "
            "states them; diagnose names no remedy for them"
        )
    if live:
        lines.append(
            f"judges: the board-reading judge stands "
            f"{derived_status} ({len(derived_problems)} "
            f"problem(s)); the board-blind judge stands "
            f"{blind_status} ({blind_problem_count} problem(s)) "
            "— the pair a fix must satisfy together"
        )
    else:
        lines.append(
            f"judges: only the board-blind judge could sit; it "
            f"stands {derived_status} "
            f"({len(derived_problems)} problem(s))"
        )
    fields = {
        "problems": len(derived_problems),
        "divergence": len(divergence),
    }
    return lines, status, fields, causes
