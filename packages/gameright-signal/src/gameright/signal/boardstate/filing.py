from __future__ import annotations
import hashlib
import re
from .vocabulary import BoardIssue, BoardPlan, FLAG_FILING_NO_ACCEPTANCE, Flag, _age_words


#: The Acceptance head's own line: a level-2 heading naming
#: it, in the filing form's stated shape (protocol/filing.md).
_ACCEPTANCE_HEAD_RE = re.compile(r"(?i)^\s{0,3}##\s+Acceptance\s*#*\s*$")


#: A heading of the same or a higher level ends the head's
#: section.
_SECTION_END_RE = re.compile(r"^#{1,2}\s")


def acceptance_head(body: str) -> str | None:
    """The filing's Acceptance head as read in its body
    (issue #1413): None when no `## Acceptance` head stands,
    otherwise the head's section — the lines after the head
    up to the next heading of the same or a higher level —
    joined and stripped, which is empty when the head stands
    empty. The body alone is read: the filing act is the
    body's act."""
    lines = body.splitlines()
    for idx, line in enumerate(lines):
        if _ACCEPTANCE_HEAD_RE.match(line):
            section: list[str] = []
            for following in lines[idx + 1:]:
                if _SECTION_END_RE.match(following):
                    break
                section.append(following)
            return "\n".join(section).strip()
    return None


def _filing_fingerprint(issue: BoardIssue, form: str, head_state: str) -> str:
    """A filing flag's fingerprint: the judged state — the
    form and which way the head fails (absent, or standing
    empty). The head standing clears the flag outright, so
    no third state stands."""
    basis = "|".join([form, f"acceptance:{head_state}"])
    return hashlib.sha1(basis.encode("utf-8")).hexdigest()[:12]


def _filing_pass(issues: list[BoardIssue], plan: BoardPlan, now: float,
                 grace_seconds: float) -> None:
    """The filing axis — the Acceptance birth check (issue
    #1413; this module's docstring states the form whole).
    Judges every open issue the reconcile set does not act
    on this run, on the one fact its body carries; a flagged
    issue leaves the standing set, and a filing flag may
    stand beside the other axes' flags on the same issue."""
    acted = {id(act.issue) for act in plan.reconcile}
    for issue in issues:
        if issue.state != "open":
            continue
        if id(issue) in acted:
            continue
        if now - issue.created_at <= grace_seconds:
            continue  # an in-flight filing, not an unfinished one
        head = acceptance_head(issue.body)
        if head is None:
            state, detail = "absent", (
                f"filed {_age_words(now - issue.created_at)} ago carrying no "
                "`## Acceptance` head in its body — the filing's done-when "
                "stands nowhere on its face, and the filing stands unfinished "
                "until the head stands")
        elif not head:
            state, detail = "empty", (
                "its `## Acceptance` head stands in its body but carries no "
                "statement — a head that states nothing checks nothing, and "
                "the filing stands unfinished until the head states its "
                "done-when")
        else:
            continue
        plan.flags.append(Flag(
            issue=issue, form=FLAG_FILING_NO_ACCEPTANCE, detail=detail,
            fingerprint=_filing_fingerprint(issue, FLAG_FILING_NO_ACCEPTANCE,
                                            state)))
        if issue in plan.standing:
            plan.standing.remove(issue)
