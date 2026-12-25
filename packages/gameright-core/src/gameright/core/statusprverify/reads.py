from __future__ import annotations
import json
from pathlib import Path
from ..statusprjudge import check_facts, judge, pr_facts


def unwrap(payload: object) -> object:
    """One level of the connector's envelope: a
    mapping whose ``result`` carries ``content``
    entries holding the payload as JSON text unwraps
    to the payload itself; anything else stands as
    handed."""
    if not isinstance(payload, dict):
        return payload
    result = payload.get("result")
    if not isinstance(result, dict):
        return payload
    content = result.get("content")
    if not isinstance(content, list):
        return payload
    for entry in content:
        if isinstance(entry, dict) and isinstance(entry.get("text"), str):
            try:
                return json.loads(entry["text"])
            except json.JSONDecodeError:
                return payload
    return payload


def load_read(path: Path) -> tuple[object | None, str | None]:
    """(payload, problem) for one saved read: the
    file's JSON, envelope-unwrapped. A file that
    cannot be read or parsed is a problem, never an
    empty payload."""
    try:
        raw = path.read_text(encoding="utf-8")
    except OSError as exc:
        return None, f"the read at {path} cannot be read ({exc})"
    try:
        return unwrap(json.loads(raw)), None
    except json.JSONDecodeError as exc:
        return None, f"the read at {path} is not JSON ({exc})"


def _read_arg(ctx, name: str) -> tuple[object | None, str | None]:
    """(payload, problem) for one named read argument:
    an unnamed argument is no payload and no problem
    (the verdict names the unread half); a named file
    that cannot be read is a problem."""
    raw = str(getattr(ctx.args, name, "") or "")
    if not raw:
        return None, None
    return load_read(Path(raw).expanduser())


def _judged_table(checks_payload, pr_payload) -> list[str]:
    """Kept runs, one row each: name, status, conclusion (issue #1236)."""
    pr = None
    if pr_payload is not None:
        pr, problem = pr_facts(pr_payload)
        if problem is not None:
            return []
    head = pr["head_sha"] if pr else None
    kept, _contests, _losses, problem = check_facts(checks_payload, head)
    if problem or not kept:
        return []
    rows = ["PR verify: judged checks: name, status, conclusion"]
    for fact in kept:
        conclusion = fact["conclusion"]
        if conclusion is None:
            conclusion = "none"
        rows.append(f"{fact['name']}\t{fact['status']}\t{conclusion}")
    return rows
