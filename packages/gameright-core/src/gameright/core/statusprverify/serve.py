from __future__ import annotations
import json
import urllib.error
import urllib.parse
import urllib.request
from .. import surfacecredential
from ..watchverdict import GREEN_CONCLUSIONS
from .reasons import _cap_reason, _reason_line


def _table_failing(table) -> list[tuple[str, str]]:
    """(name, conclusion) for each failing row of the
    judged table. The header and every non-failing
    row are not checks."""
    rows = []
    for line in table or []:
        parts = str(line).split("\t")
        if len(parts) != 3:
            continue
        name, status, conclusion = parts
        if status == "completed" and conclusion not in GREEN_CONCLUSIONS:
            rows.append((name, conclusion))
    return rows


def _carried_reason(reasons, name: str, conclusion: str) -> str | None:
    """The reason the serve answer states for one
    failing check, or None where it states none for
    that check. A missing list and a list that omits
    the check are the same fact."""
    if not isinstance(reasons, list):
        return None
    for item in reasons:
        if not isinstance(item, dict):
            continue
        if str(item.get("name") or "") != name:
            continue
        item_conclusion = item.get("conclusion")
        if item_conclusion is None:
            item_conclusion = "none"
        if str(item_conclusion) != conclusion:
            continue
        reason = item.get("reason")
        if isinstance(reason, str) and reason.strip():
            return _cap_reason(reason)
        return None
    return None


def _serve_reason_lines(answer: dict) -> list[str]:
    """Reason lines for a red serve answer. The
    failing checks are the table's. A reason the
    answer carries for that check is printed as the
    answer states it; every other failing check is
    named reason-unavailable. Any verdict that is
    not red prints nothing — the serve form does
    not go looking."""
    fields = answer.get("fields")
    if not isinstance(fields, dict):
        fields = {}
    state = fields.get("state") or answer.get("state")
    if state != "red":
        return []
    return [
        _reason_line(name, conclusion, _carried_reason(
            answer.get("reasons"), name, conclusion
        ))
        for name, conclusion in _table_failing(answer.get("table") or [])
    ]


def _serve_read(url: str) -> tuple[dict | None, str | None]:
    """(answer, problem) for one serve read: the
    pr-verdict route's JSON. An unreachable serve, an
    HTTP refusal, or an answer that is not the route's
    shape is a problem in plain words — the serve form
    derives no verdict over an answer it cannot parse,
    exactly as the file form derives none over a read
    it cannot parse."""
    try:
        with surfacecredential.opener_for(url)(url, timeout=30) as response:
            raw = response.read()
    except urllib.error.HTTPError as exc:
        try:
            detail = json.loads(exc.read() or b"{}").get("error", "")
        except (ValueError, AttributeError):
            detail = ""
        return None, f"the serve refused the read (HTTP {exc.code})" + (
            f": {detail}" if detail else ""
        )
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        return None, f"the serve at {url} cannot be reached ({exc})"
    try:
        answer = json.loads(raw)
    except (ValueError, UnicodeDecodeError) as exc:
        return None, f"the serve's answer is not JSON ({exc})"
    if not isinstance(answer, dict) or not isinstance(answer.get("lines"), list):
        return None, "the serve's answer is not the pr-verdict route's shape"
    return answer, None


def _serve_verdict(ctx, serve: str) -> tuple[str, dict]:
    """The serve form of the verdict (issue #1698):
    ask the signal serve, print its composition in the
    standing output form, and return its standing. The
    asking spends no GitHub API — the serve composes
    from the layer's record, through the one judge."""
    repo = str(getattr(ctx.args, "repo", "") or "").strip()
    pr_raw = str(getattr(ctx.args, "pr", "") or "").strip()
    issue_raw = str(getattr(ctx.args, "issue", "") or "").strip()
    parts = repo.split("/")
    if len(parts) != 2 or not all(parts) or not pr_raw.isdigit():
        ctx.out.line(
            "PR verify refused: the serve form names its PR — pass "
            "--repo OWNER/REPO and --pr N beside --serve URL. No "
            "verdict was derived."
        )
        return "FAIL", {"state": "refused", "error": "no-serve-target"}
    query = {"repo": repo, "pr": pr_raw}
    if issue_raw:
        if not issue_raw.isdigit():
            ctx.out.line(
                "PR verify refused: --issue names an issue number. "
                "No verdict was derived."
            )
            return "FAIL", {"state": "refused", "error": "bad-issue"}
        query["issue"] = issue_raw
    url = f"{serve.rstrip('/')}/pr-verdict?{urllib.parse.urlencode(query)}"
    answer, problem = _serve_read(url)
    if problem is not None:
        ctx.out.line(f"PR verify refused: {problem}. No verdict was derived.")
        return "FAIL", {"state": "refused", "error": "serve-read"}
    for line in answer.get("table") or []:
        ctx.out.line(str(line))
    for line in _serve_reason_lines(answer):
        ctx.out.line(line)
    for line in answer["lines"]:
        ctx.out.line(str(line))
    fields = dict(answer.get("fields") or {})
    fields.setdefault("state", answer.get("state"))
    return str(answer.get("status") or "FAIL"), fields
