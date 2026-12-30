from __future__ import annotations
from datetime import datetime
from ..statusprjudge import check_facts, judge, pr_facts
from ..watchverdict import GREEN_CONCLUSIONS


# The fail-reason lines (issue #1842). Printed only
# when the verdict's state is red, one line per
# failing judged check, beside the per-check table.
# The reason is whatever the source read already
# states — never a second fetch.
_REASON_CAP = 400


_TEXT_TAIL_LINES = 8


def _one_line(text: str) -> str:
    """One console line: the source's words, with
    its own line breaks collapsed."""
    return " ".join(text.split())


def _cap_reason(text: str) -> str:
    """The reason, bounded so a log does not become
    the verdict. A short reason is unchanged."""
    text = _one_line(text)
    if len(text) <= _REASON_CAP:
        return text
    return text[: _REASON_CAP - 3].rstrip() + "..."


def _parse_started(value: object) -> datetime | None:
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        return datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except ValueError:
        return None


def _suite_id(run: dict):
    suite = run.get("check_suite")
    if isinstance(suite, dict):
        return suite.get("id")
    return None


def _shown_conclusion(conclusion: object) -> str:
    if conclusion is None:
        return "none"
    return str(conclusion)


def _reason_line(name: str, conclusion: object, reason: str | None) -> str:
    shown = _shown_conclusion(conclusion)
    if reason:
        return f"PR verify: fail reason: {name} ({shown}) — {reason}"
    return (
        f"PR verify: fail reason: {name} ({shown}) — "
        "reason unavailable; the source read carries none."
    )


def _match_run(fact: dict, runs: list) -> dict | None:
    """The raw check run the kept fact was projected
    from. A run id matches that run and no other.
    Without one, the name, status, conclusion, and
    suite match, and the cluster's own started_at
    wins where the payload carries it."""
    if fact.get("run_id") is not None:
        for run in runs:
            if isinstance(run, dict) and run.get("id") == fact["run_id"]:
                return run
        return None
    matched = []
    for run in runs:
        if not isinstance(run, dict):
            continue
        if str(run.get("name") or "") != fact["name"]:
            continue
        if str(run.get("status") or "") != str(fact.get("status") or ""):
            continue
        if run.get("conclusion") != fact.get("conclusion"):
            continue
        if fact.get("suite") is not None and _suite_id(run) != fact.get("suite"):
            continue
        matched.append(run)
    if not matched:
        return None
    started = fact.get("started")
    if started is not None:
        stamped = [
            run for run in matched
            if _parse_started(run.get("started_at")) == started
        ]
        if stamped:
            matched = stamped
    return matched[-1]


def _annotation_piece(ann: dict) -> str | None:
    """One annotation's words, or None for a notice
    and for an annotation that states nothing. A
    missing level is kept: the source stated the
    message, and only notice is set aside."""
    level = ann.get("annotation_level")
    if isinstance(level, str) and level.lower() not in ("failure", "warning"):
        return None
    bits = []
    title = ann.get("title")
    message = ann.get("message")
    if isinstance(title, str) and title.strip():
        bits.append(_one_line(title))
    if isinstance(message, str) and message.strip():
        piece = _one_line(message)
        if piece not in bits:
            bits.append(piece)
    if not bits:
        return None
    text = " — ".join(bits)
    path = ann.get("path")
    if isinstance(path, str) and path.strip():
        where = path.strip()
        line = ann.get("start_line")
        if isinstance(line, int) and not isinstance(line, bool):
            where = f"{where}:{line}"
        text = f"{where}: {text}"
    return text


def _reason_from_run(run: object) -> str | None:
    """The fail reason one check run states, or None
    where it states none. Title and summary first,
    then failure and warning annotations, then a
    short tail of the output text. The tail is the
    fallback, not a second copy of a reason the
    structured fields already state.

    The annotations a board payload carries mix the
    platform's own with the job's: a runner deprecation
    warning, the bare exit-code failure, standing
    beside the words a check stated under its own
    title (GR #2864's housed form). Where any
    annotation carries a title, the reason composes
    from the titled annotations alone — the statement
    a derivation made under its own name — and the
    untitled pieces contribute only where no titled
    piece stands, so a run that states its failure
    only in the platform's words still reads."""
    if not isinstance(run, dict):
        return None
    parts: list[str] = []
    output = run.get("output")
    if isinstance(output, dict):
        for key in ("title", "summary"):
            value = output.get(key)
            if isinstance(value, str) and value.strip():
                piece = _one_line(value)
                if piece not in parts:
                    parts.append(piece)
    annotations = run.get("annotations")
    if isinstance(annotations, list):
        titled: list[str] = []
        untitled: list[str] = []
        for ann in annotations:
            if isinstance(ann, dict):
                piece = _annotation_piece(ann)
                if piece and piece not in titled and piece not in untitled:
                    title = ann.get("title")
                    if isinstance(title, str) and title.strip():
                        titled.append(piece)
                    else:
                        untitled.append(piece)
        for piece in titled or untitled:
            if piece not in parts:
                parts.append(piece)
    if parts:
        return _cap_reason(" — ".join(parts))
    if isinstance(output, dict):
        body = output.get("text")
        if isinstance(body, str) and body.strip():
            tail = [line.strip() for line in body.splitlines() if line.strip()]
            if tail:
                return _cap_reason(" ".join(tail[-_TEXT_TAIL_LINES:]))
    return None


def _failing_kept(checks_payload, pr_payload) -> list[dict]:
    """The kept runs a red verdict failed on: settled,
    and a conclusion outside the green set. The same
    rule the verdict uses, over the same projection,
    so a superseded or set-aside run is not a line."""
    pr = None
    if pr_payload is not None:
        lifted, problem = pr_facts(pr_payload)
        if problem is not None:
            return []
        pr = lifted
    head = pr["head_sha"] if pr else None
    kept, _contests, _losses, problem = check_facts(checks_payload, head)
    if problem or not kept:
        return []
    failing = [
        fact for fact in kept
        if fact["status"] == "completed"
        and fact["conclusion"] not in GREEN_CONCLUSIONS
    ]
    failing.sort(
        key=lambda fact: (
            fact["name"],
            "" if fact.get("run_id") is None else str(fact["run_id"]),
        )
    )
    return failing


def _fail_reason_lines(checks_payload, pr_payload) -> list[str]:
    """One reason line per failing kept run, read from
    the handed check-runs payload."""
    runs: list = []
    if isinstance(checks_payload, dict):
        raw = checks_payload.get("check_runs")
        if isinstance(raw, list):
            runs = raw
    lines = []
    for fact in _failing_kept(checks_payload, pr_payload):
        run = _match_run(fact, runs)
        reason = _reason_from_run(run) if run is not None else None
        lines.append(_reason_line(fact["name"], fact["conclusion"], reason))
    return lines
