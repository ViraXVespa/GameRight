from __future__ import annotations

from datetime import date

from .roadmap import roadmap_summary

def _summary_or_problem(
    repo: str,
    text: str,
    today: date,
    issue_states: dict[int, str] | None = None,
    stamp: dict | None = None,
    head: dict | None = None,
) -> tuple[dict | None, str]:
    """(section, note): roadmap_summary with the refusal wording
    both transports share — a source outside the summary subset
    comes back as a note naming why, in the same words whichever
    read produced the text. The run stamp and the source's head
    identity thread through to the summary (issue #875)."""
    section, problem = roadmap_summary(
        text, today, issue_states, stamp=stamp, head=head
    )
    if problem:
        return None, (
            f"roadmap not summarised for {repo}: design/roadmap.yaml "
            f"is outside the summary reader's subset ({problem})"
        )
    return section, ""
