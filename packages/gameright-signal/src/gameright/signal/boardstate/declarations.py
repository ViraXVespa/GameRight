from __future__ import annotations
import hashlib
import re
from ..conventions import WAIT_LABELS, parse_fields
from .vocabulary import BoardIssue, BoardPlan, FLAG_DEPENDENTS_UNWIRED, FLAG_FINDING_NO_DISPOSITION, Flag, _age_words


#: The references a dependents declaration names, in the
#: declaration's own order.
_DEPENDENT_REF_RE = re.compile(r"#(\d+)")


#: The disposition kinds (issue #1564): what a finding
#: became, in the record's first word.
DISPOSITION_KINDS = ("acted", "deferred", "dead")


def declared_dependents(issue: BoardIssue) -> tuple[int, ...] | None:
    """The dependents the filing's face declares (issue
    #1517): the numbers its `Dependents:` field names, in
    the field's order — None when no such field stands on
    the face, an empty tuple when the field stands and
    names none. The field is read on the face (body and
    comments), where the conventions' records live."""
    raw = parse_fields(issue.face_text()).get("dependents")
    if raw is None:
        return None
    numbers: list[int] = []
    for match in _DEPENDENT_REF_RE.finditer(raw):
        number = int(match.group(1))
        if number != issue.number and number not in numbers:
            numbers.append(number)
    return tuple(numbers)


def declared_disposition(issue: BoardIssue) -> str | None:
    """The disposition the finding's face declares (issue
    #1564): the kind its `Disposition:` field names —
    one of DISPOSITION_KINDS — or None when no such field
    stands on the face, or an empty string when the field
    stands and names none of the kinds (a record present
    but incomplete is a finding, in the conventions'
    terms)."""
    raw = parse_fields(issue.face_text()).get("disposition")
    if raw is None:
        return None
    match = re.match(r"[A-Za-z]+", raw.strip())
    kind = match.group(0).lower() if match else ""
    return kind if kind in DISPOSITION_KINDS else ""


def _declarations_fingerprint(issue: BoardIssue, form: str, basis: str) -> str:
    """A declarations flag's fingerprint: the judged state —
    the form and the failure's shape as the pass states it
    in its basis (the declared and unwired sets, or the way
    the disposition record fails). A changed state yields a
    new fingerprint and a new flag."""
    return hashlib.sha1("|".join([form, basis]).encode("utf-8")).hexdigest()[:12]


def _declarations_pass(issues: list[BoardIssue], plan: BoardPlan, now: float,
                       grace_seconds: float) -> None:
    """The declarations read — the filing axis's second
    judgment (issues #1517, #1564; this module's docstring
    states the forms whole). Judges every open issue the
    reconcile set does not act on this run, on the two
    declared records its face can carry; a flagged issue
    leaves the standing set, and a declarations flag may
    stand beside the other axes' flags on the same issue."""
    acted = {id(act.issue) for act in plan.reconcile}
    open_by_number: dict[tuple[str, int], BoardIssue] = {}
    for issue in issues:
        if issue.state == "open":
            open_by_number[(issue.repo, issue.number)] = issue
    for issue in issues:
        if issue.state != "open":
            continue
        if id(issue) in acted:
            continue
        if now - issue.created_at <= grace_seconds:
            continue  # an in-flight filing, not decay (the shared grace)
        flags: list[Flag] = []
        declared = declared_dependents(issue)
        if declared:
            unwired: list[int] = []
            for number in declared:
                dependent = open_by_number.get((issue.repo, number))
                if dependent is None:
                    continue  # not standing open in the read: not judged
                if dependent.blocked_by is None:
                    continue  # links unread: skipped, never judged
                if issue.number not in {b.number for b in dependent.blocked_by}:
                    unwired.append(number)
            if unwired:
                named = ", ".join(f"#{n}" for n in unwired)
                flags.append(Flag(
                    issue=issue, form=FLAG_DEPENDENTS_UNWIRED,
                    detail=(
                        f"the filing declares dependents ({named}) whose native "
                        "blocked-by links — read on this run — do not name this "
                        "issue: the block the filing act names stands nowhere as "
                        "data, and the dependents stand unwired until the links "
                        "stand or the declaration is cured"),
                    fingerprint=_declarations_fingerprint(
                        issue, FLAG_DEPENDENTS_UNWIRED,
                        "declared=" + ",".join(str(n) for n in declared)
                        + ";unwired=" + ",".join(str(n) for n in unwired))))
        if "audit" in issue.labels:
            disposition = declared_disposition(issue)
            if disposition is None:
                state, detail = "absent", (
                    f"an audit finding filed {_age_words(now - issue.created_at)} "
                    "ago carrying no disposition on its face — filed is not a "
                    "disposition: what the finding became (acted, with the act's "
                    "address; deferred, with its condition; dead, with the "
                    "reason) stands nowhere, and its lifecycle stands unrecorded "
                    "until one does")
            elif not disposition:
                state, detail = "unkinded", (
                    "its face carries a disposition field whose statement names "
                    "none of the disposition kinds — acted, deferred, or dead "
                    "stands nowhere in it, and the finding's lifecycle stands "
                    "unrecorded until the record names its kind")
            else:
                state, detail = "", ""
            if state:
                flags.append(Flag(
                    issue=issue, form=FLAG_FINDING_NO_DISPOSITION, detail=detail,
                    fingerprint=_declarations_fingerprint(
                        issue, FLAG_FINDING_NO_DISPOSITION,
                        f"disposition:{state}")))
        for flag in flags:
            plan.flags.append(flag)
        if flags and issue in plan.standing:
            plan.standing.remove(issue)
