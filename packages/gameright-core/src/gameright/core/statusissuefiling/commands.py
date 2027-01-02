from __future__ import annotations
import os
from pathlib import Path
from ..found import GhLedgerError, github_stand_down, read_only_stand_down
from .client import FilingClient
from .forms import FILING_UNITS, KINDS, UNIT_NAMES, fields_for


def _prepare(ctx, what: str, disables: str):
    """The handlers' shared ground: (refusal, repo,
    gh) — exactly one of the pair stands. The tree's
    posture gates first, in the issue sort's form:
    under a non-GitHub posture the surface stands
    down by name, and under the read-only posture an
    acting run stands down by name."""
    root_raw = str(getattr(ctx.args, "root", "") or "")
    root = Path(root_raw).expanduser() if root_raw else Path.cwd()
    for gate in (
        github_stand_down(root, what, disables),
        read_only_stand_down(root, what, "its acts on the board"),
    ):
        if gate is not None:
            for line in gate.lines:
                ctx.out.line(line)
            state = (
                "refused" if gate.fields.get("posture_problem")
                else "stood-down"
            )
            return (
                (gate.status, {"state": state, **gate.fields}),
                None, None,
            )
    repo = str(getattr(ctx.args, "repo", "") or "").strip() \
        or os.environ.get("GITHUB_REPOSITORY", "")
    if not repo or "/" not in repo:
        ctx.out.line(
            "Issue file refused: no repo is named — pass --repo "
            "OWNER/REPO or run where GITHUB_REPOSITORY names it. "
            "Nothing was filed."
        )
        return (("FAIL", {"state": "refused", "error": "no-repo"}),
                None, None)
    try:
        gh = FilingClient(repo)
    except GhLedgerError:
        ctx.out.line(
            "Issue file refused: no GitHub token stands in the "
            "environment (GITHUB_TOKEN, else GH_TOKEN) — the form "
            "reads and acts through the GitHub API. Nothing was filed."
        )
        return (("FAIL", {"state": "refused", "error": "no-token"}),
                None, None)
    return (None, repo, gh)


def _refuse(ctx, message: str, error: str):
    ctx.out.line(f"Issue file refused: {message} Nothing was filed.")
    return "FAIL", {"state": "refused", "error": error}


def _acceptance_first_line(body: str) -> str | None:
    lines = body.splitlines()
    for i, line in enumerate(lines):
        if line.strip() == "## Acceptance":
            for rest in lines[i + 1:]:
                if rest.strip():
                    return rest.strip()
            return None
    return None


def issue_file(ctx) -> tuple[str, dict]:
    """Handler for ``gameright status issue-file``:
    file one issue through the filing unit's form
    (GR #3059). Every refusal stands before any
    write: the form validates the kind's fields,
    the unit's additions, the body's Acceptance
    head, and the board's standing labels and
    milestones, then performs the acts in their
    standing order — create, the milestone's PATCH,
    the sub-issue attach, the blocked-by links, the
    field acts (the Priority field set in the filing
    act; the Severity field where the filing carries
    a severity — GR #3188; the priority:/severity:
    label families retired at GR #3189, the field
    the one record) — and reads the filing back."""
    refusal, repo, gh = _prepare(
        ctx, "The issue filing", "the filing of an issue")
    if refusal is not None:
        return refusal
    args = ctx.args
    unit = str(getattr(args, "unit", "") or "").strip()
    if unit == "T":
        return _refuse(
            ctx,
            "Triage files nothing — its tooling is the board's "
            "reorganization flow (status issue-sort, issue-route, "
            "and their kin), a separate flow by the design's own "
            "statement. File through Census, Audit, or Report.",
            "triage-files-nothing")
    if unit not in FILING_UNITS:
        return _refuse(
            ctx,
            f"unit {unit!r} carries no filing form here — the "
            f"filing units are "
            f"{', '.join(f'{u} ({UNIT_NAMES[u]})' for u in FILING_UNITS)}.",
            "unknown-unit")
    kind = str(getattr(args, "kind", "") or "").strip()
    if kind not in KINDS:
        return _refuse(
            ctx,
            f"kind {kind!r} is not one of the eight "
            f"({', '.join(KINDS)}).",
            "unknown-kind")
    title = str(getattr(args, "title", "") or "").strip()
    if not title:
        return _refuse(ctx, "the filing names no title (--title).",
                       "no-title")
    owner = str(getattr(args, "owner", "") or "").strip()
    if not owner:
        return _refuse(
            ctx, "the filing names no owner (--owner, the desk "
            "charged).", "no-owner")
    fields: dict[str, str] = {}
    for entry in getattr(args, "field", None) or []:
        key, sep, value = str(entry).partition("=")
        if not sep or not key.strip():
            return _refuse(
                ctx, f"--field {entry!r} is not key=value.",
                "bad-field")
        fields[key.strip()] = value.strip()
    required, allowed = fields_for(unit, kind)
    undeclared = sorted(set(fields) - allowed)
    if undeclared:
        return _refuse(
            ctx,
            f"the {kind} form in {UNIT_NAMES[unit]}'s hand "
            f"carries no field(s) {', '.join(undeclared)} — its "
            f"fields are {', '.join(sorted(allowed))}.",
            "undeclared-field")
    missing = sorted(required - set(fields))
    if missing:
        return _refuse(
            ctx,
            f"the {kind} form in {UNIT_NAMES[unit]}'s hand "
            f"requires field(s) {', '.join(missing)}.",
            "missing-field")
    if unit == "R":
        summary = fields.get("summary", "")
        if summary == title or len(summary.split()) < 8:
            return _refuse(
                ctx,
                "Report's summary must actually contain a readable "
                "summary: at least eight words, standing apart "
                "from the title, not a restatement of it.",
                "thin-summary")
    body_rel = str(getattr(args, "body_file", "") or "").strip()
    if not body_rel:
        return _refuse(
            ctx, "the filing names no body file (--body-file, the "
            "filing's sections under the header the form composes).",
            "no-body")
    try:
        body_text = Path(body_rel).expanduser().read_text(
            encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        return _refuse(
            ctx, f"the body file cannot be read ({exc}).",
            "bad-body")
    first = next(
        (ln for ln in body_text.splitlines() if ln.strip()), "")
    if first.startswith("kind:"):
        return _refuse(
            ctx, "the body file opens with a header — the form "
            "composes the header; the file carries the sections "
            "under it.", "body-carries-header")
    done_when = _acceptance_first_line(body_text)
    if done_when is None:
        return _refuse(
            ctx, "the body carries no ## Acceptance head with a "
            "first line under it — every filing stands its "
            "acceptance on its face.", "no-acceptance")
    priority = str(getattr(args, "priority", "") or "").strip()
    if not priority:
        return _refuse(
            ctx, "the filing names no priority (--priority).",
            "no-priority")
    row = str(getattr(args, "row", "") or "").strip()
    if not row:
        return _refuse(
            ctx, "the filing names no Row line (--row, the "
            "derivation record's text).", "no-row")
    try:
        board = gh.board_labels()
        milestones = gh.milestones()
    except RuntimeError as exc:
        ctx.out.line(f"Issue file failed: {exc}")
        return "FAIL", {"state": "failed", "error": "api-error"}
    labels: list[str] = []
    task = str(getattr(args, "task", "") or "").strip()
    if task:
        labels.append(f"task:{task}")
    severity = str(getattr(args, "severity", "") or "").strip()
    absent = [lbl for lbl in labels if lbl not in board]
    if absent:
        return _refuse(
            ctx,
            f"label(s) {', '.join(absent)} do not stand on "
            f"{repo}'s board — a filing carries only standing "
            f"labels.", "unknown-label")
    kind_label = f"kind:{kind}"
    kind_label_stands = kind_label in board
    if kind_label_stands:
        labels.append(kind_label)
    milestone_no = None
    milestone_name = str(
        getattr(args, "milestone", "") or "").strip()
    if milestone_name:
        match = [
            m for m in milestones
            if m["title"] == milestone_name
        ]
        if not match:
            return _refuse(
                ctx,
                f"milestone {milestone_name!r} does not stand "
                f"among {repo}'s milestones "
                f"({', '.join(m['title'] for m in milestones)}).",
                "unknown-milestone")
        milestone_no = int(match[0]["number"])
    parent_no = getattr(args, "parent", None)
    parent_rec = None
    blocked_recs: list[tuple[int, dict]] = []
    try:
        if parent_no:
            parent_rec = gh.issue(int(parent_no))
        for n in getattr(args, "blocked_by", None) or []:
            blocked_recs.append((int(n), gh.issue(int(n))))
    except RuntimeError as exc:
        ctx.out.line(f"Issue file failed: {exc}")
        return "FAIL", {"state": "failed", "error": "api-error"}
    header = [f"kind: {kind}", f"owner: {owner}"]
    base = KINDS[kind]
    ordered = [
        f for f in (*base["required"], *base["optional"])
        if f in fields
    ]
    ordered += sorted(set(fields) - set(ordered))
    header += [f"{f}: {fields[f]}" for f in ordered]
    if kind == "work-order":
        header.append(f"done-when: {done_when}")
    header.append(f"Row: {row}")
    composed = "\n".join(header) + "\n\n" + body_text.strip() + "\n"
    try:
        created = gh.file(title, composed, labels)
        number = int(created["number"])
        if milestone_no is not None:
            gh.set_milestone(number, milestone_no)
        if parent_rec is not None:
            gh.attach(int(parent_no), created)
        for n, rec in blocked_recs:
            gh.block(number, rec)
        back = gh.issue(number)
    except RuntimeError as exc:
        ctx.out.line(f"Issue file failed: {exc}")
        return "FAIL", {"state": "failed", "error": "api-error"}
    # The field acts (GR #3188): the filing states its
    # priority once, and the form sets the field in the
    # one act — the Priority field, and the Severity
    # field where the filing carries a severity. (The
    # priority:/severity: labels the form also set in
    # the crossing window retired at GR #3189; the
    # field is the one record.) The create stands by
    # now, so a refused field act does not unfile the
    # card: it fails the filing's form with the card
    # named and its field standing empty on its face —
    # named, never dressed as set.
    priority_standing = None
    severity_standing = None
    failed_field = ""
    try:
        priority_standing = gh.set_field(number, "Priority", priority)
        if severity:
            failed_field = "Severity"
            severity_standing = gh.set_field(
                number, "Severity", severity)
    except RuntimeError as exc:
        failed_field = failed_field or "Priority"
        ctx.out.line(
            f"Issue file stands incomplete: #{number} stands "
            f"filed, but its {failed_field} field could not be "
            f"set: {exc}. The card's field stands empty on its "
            "face; set it by hand through the fields' route, "
            "or file the correction as its own act.")
        return "FAIL", {
            "state": "field-failed", "repo": repo,
            "issue": number, "unit": unit, "kind": kind,
            "labels": labels, "milestone": milestone_no,
            "priority_field": priority_standing,
            "severity_field": severity_standing,
            "field_failed": failed_field,
        }
    ctx.out.line(f"Filed #{number}: {title}")
    ctx.out.line(
        f"  unit {unit} ({UNIT_NAMES[unit]}), kind {kind}; "
        f"labels: {', '.join(labels)}")
    if not kind_label_stands:
        ctx.out.line(
            f"  the board carries no {kind_label} label yet — the "
            f"kind stands in the header alone, as every standing "
            f"filing carries it (the kind labels' stand-up is "
            f"GR #2769's open build).")
    if milestone_no is not None:
        ctx.out.line(
            f"  milestone: {milestone_name} (set by its own PATCH "
            f"after the create)")
    if parent_rec is not None:
        ctx.out.line(f"  sub-issue of #{int(parent_no)}")
    for n, _rec in blocked_recs:
        ctx.out.line(f"  blocked-by #{n}")
    door = str(getattr(args, "door", "") or "").strip()
    job = str(getattr(args, "job", "") or "").strip()
    if door or job:
        ctx.out.line(
            f"  door/job: {door}/{job} — recorded on the filing; "
            f"the door/job labels do not stand on this board yet "
            f"(GR #2745's open build), so the pair rides this "
            f"record and the Row line.")
    ctx.out.line(
        f"  Priority field: stands at {priority_standing} "
        "(set in the filing act).")
    if severity:
        ctx.out.line(
            f"  Severity field: stands at {severity_standing} "
            "(set in the filing act).")
    ctx.out.line(
        f"  read back: #{back['number']} stands "
        f"{back['state']} with {len(back['labels'])} label(s).")
    return "PASS", {
        "state": "filed", "repo": repo, "issue": number,
        "unit": unit, "kind": kind, "labels": labels,
        "milestone": milestone_no, "parent": parent_no,
        "blocked_by": [n for n, _ in blocked_recs],
        "door": door, "job": job,
        "priority_field": priority_standing,
        "severity_field": severity_standing,
    }


def issue_close(ctx) -> tuple[str, dict]:
    """Handler for ``gameright status issue-close``:
    the one-argument close (GR #3059) — exactly one
    issue, closed with its reason in the API's own
    form, and read back."""
    refusal, repo, gh = _prepare(
        ctx, "The issue close", "the closing of an issue")
    if refusal is not None:
        return refusal
    number = getattr(ctx.args, "issue", None)
    if number is None:
        ctx.out.line(
            "Issue close refused: the close names its one issue. "
            "Nothing was closed.")
        return "FAIL", {"state": "refused", "error": "no-issue"}
    reason = str(
        getattr(ctx.args, "reason", "") or "completed").strip()
    if reason not in ("completed", "not_planned", "duplicate"):
        ctx.out.line(
            f"Issue close refused: reason {reason!r} is not one "
            f"of completed, not_planned, duplicate. Nothing was "
            f"closed.")
        return "FAIL", {"state": "refused",
                        "error": "unknown-reason"}
    try:
        closed = gh.close(int(number), reason)
        back = gh.issue(int(number))
    except RuntimeError as exc:
        ctx.out.line(f"Issue close failed: {exc}")
        return "FAIL", {"state": "failed", "error": "api-error"}
    ctx.out.line(
        f"Closed #{int(number)} ({reason}); read back: "
        f"#{back['number']} stands {back['state']}.")
    return "PASS", {
        "state": "closed", "repo": repo,
        "issue": int(number), "reason": reason,
        "closed_state": closed["state"],
    }
