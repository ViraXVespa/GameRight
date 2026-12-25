from __future__ import annotations
import json
from datetime import datetime, timezone
from pathlib import Path
from .. import statusmechanism, statuspacket, statusreport
from ..found import Found, _root
from .paths import FLOW_VERSION, STAGING_KIND, _display, _refusal, report_path, staging_path


def _parse_notables(
    text: str, known: set[str]
) -> tuple[dict[str, list[str]], str]:
    """(bullets by display name, problem) for the caller's
    notables file: JSON, ``{"repos": {"owner/name":
    [bullet, ...]}}``. A repo the staging does not carry, a
    section that is not a list, or a bullet that is not a
    non-empty string is a problem in plain words — the file
    is the report's one hand-written input, so a typo in it
    is named, never silently dropped."""
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        return {}, f"the notables file is not JSON ({exc})"
    if not isinstance(data, dict) or not isinstance(data.get("repos"), dict):
        return {}, (
            'the notables file is not the stated shape '
            '({"repos": {"owner/name": ["<bullet>", ...]}})'
        )
    bullets: dict[str, list[str]] = {}
    for repo, items in data["repos"].items():
        if repo not in known:
            return {}, (
                f"the notables file names {repo!r}, which is "
                f"not one of the staging file's repos "
                f"({', '.join(sorted(known))})"
            )
        if not isinstance(items, list) or any(
            not isinstance(item, str) or not item.strip() for item in items
        ):
            return {}, (
                f"the notables file's {repo} section is not "
                "a list of non-empty bullet strings"
            )
        bullets[_display(repo)] = [item.strip() for item in items]
    return bullets, ""


def build_generate(
    root: Path,
    *,
    requester: str = statuspacket.DEFAULT_REQUESTER,
    notables: str = "",
    out: str = "",
    now: datetime | None = None,
) -> tuple[Found, str | None]:
    """(Found, report text) for one generate request — the
    text is None when the request refused. Generate reads
    the staging file populate fixed and the caller's
    notables file, composes by the composition rule, and
    writes the report file. It never opens the watermark
    state: regenerating a report consumes nothing."""
    stage_file = staging_path(root, requester)
    if not stage_file.is_file():
        return _refusal(
            requester, "no-staging",
            f"no staging file stands at {stage_file}: "
            "generate composes from the window a populate "
            "request fixed. Run `gameright status populate` "
            "first. Nothing was written.",
        )
    try:
        staging = json.loads(stage_file.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return _refusal(
            requester, "bad-staging",
            f"the staging file {stage_file} cannot be read "
            "as the staging JSON. Run populate again to fix "
            "a fresh window. Nothing was written.",
        )
    if (
        not isinstance(staging, dict)
        or staging.get("kind") != STAGING_KIND
        or staging.get("version") != FLOW_VERSION
        or not isinstance(staging.get("packet"), dict)
    ):
        return _refusal(
            requester, "bad-staging",
            f"the staging file {stage_file} is not a "
            f"{STAGING_KIND} (version {FLOW_VERSION}) "
            "record. Run populate again to fix a fresh "
            "window. Nothing was written.",
        )
    if staging.get("requester") != requester:
        return _refusal(
            requester, "bad-staging",
            f"the staging file {stage_file} was populated "
            f"for requester {staging.get('requester')!r}, "
            f"not {requester!r}. Run populate for this "
            "requester. Nothing was written.",
        )
    packet = staging["packet"]
    known = {section["repo"] for section in packet["repos"]}
    bullets: dict[str, list[str]] = {}
    if notables:
        notables_path = statusreport._resolve(root, notables)
        if not notables_path.is_file():
            return _refusal(
                requester, "notables-missing",
                f"the notables file {notables_path} is not "
                "a file. Nothing was written.",
            )
        try:
            notables_text = notables_path.read_text(encoding="utf-8-sig")
        except (OSError, UnicodeDecodeError):
            return _refusal(
                requester, "bad-notables",
                f"the notables file {notables_path} cannot "
                "be read as UTF-8 text. Nothing was written.",
            )
        bullets, problem = _parse_notables(notables_text, known)
        if problem:
            return _refusal(
                requester, "bad-notables",
                problem.rstrip(".") + ". Nothing was written.",
            )
    entries = [
        (str(name), str(work))
        for name, work in staging.get("active_work") or []
    ]
    prior = staging.get("prior_roadmaps") or {}
    lines, problem = statusreport._render(
        packet, entries, bullets, prior, compose=True
    )
    if problem:
        return _refusal(requester, "unsourced-field", problem)
    text = "\n".join(lines) + "\n"
    out_path = (
        statusreport._resolve(root, out) if out else report_path(root, requester)
    )
    try:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(text, encoding="utf-8")
    except OSError as exc:
        return _refusal(
            requester, "write-failed",
            f"the report could not be written to {out_path} "
            f"({exc.strerror or exc}).",
        )
    notable_count = sum(len(items) for items in bullets.values())
    found = Found(
        lines=[
            f"status report for requester {requester!r} "
            f"composed from {stage_file} (window fixed at "
            f"populate, read finished "
            f"{staging.get('read_finished_at', '')}) and "
            f"written to {out_path}; {notable_count} notable "
            "bullet(s) carried. Edit the file and return "
            "its contents verbatim; no watermark moved."
        ],
        status="PASS",
        fields={
            "requester": requester,
            "repos": len(packet["repos"]),
            "notables": notable_count,
            "staging": str(stage_file),
            "report": str(out_path),
        },
    )
    return found, text


def generate(ctx) -> tuple[str, dict]:
    """Handler for ``gameright status generate``."""
    found, _text = build_generate(
        _root(ctx),
        requester=str(
            getattr(ctx.args, "requester", "")
            or statuspacket.DEFAULT_REQUESTER
        ),
        notables=str(getattr(ctx.args, "notables", "") or ""),
        out=str(getattr(ctx.args, "out", "") or ""),
    )
    ctx.out.extend(found.lines)
    return found.status, dict(found.fields)
