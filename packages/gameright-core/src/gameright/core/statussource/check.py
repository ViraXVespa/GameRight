from __future__ import annotations
from datetime import datetime, timezone
from pathlib import Path
from ..found import Found
from ..statuspacket import _iso
from .claims import PROVENANCE, fetch, parse_claims
from .registries import _CHECKERS
from .local import _check_quote, _count_under_method


def _describe(claim: dict) -> str:
    fields = claim["fields"]
    if claim["cls"] == "pypi":
        text = f"pypi package {fields.get('package', '?')}"
        if fields.get("version"):
            text += f" at version {fields['version']}"
        return text
    if claim["cls"] == "pypi-family":
        return f"pypi family under {fields.get('stem', '?')}: {fields.get('members', '')}"
    if claim["cls"] == "domain":
        return f"domain {fields.get('name', '?')} {fields.get('state', '?')}"
    if claim["cls"] == "github-handle":
        text = f"github handle {fields.get('handle', '?')}"
        if fields.get("kind"):
            text += f" ({fields['kind']})"
        return text
    if claim["cls"] == "count":
        return f"count {fields.get('value', '?')} over {' '.join(fields.get('roots', '').split()) or '?'}"
    return f"quote from {fields.get('source', '?')}"


def compute_section(
    claims, malformed, claims_problem, base, fetch, moment, claims_label
):
    outcomes = []
    for claim in claims:
        if claim["cls"] == "count":
            result = _count_under_method(claim["fields"], base)
        elif claim["cls"] == "quote":
            result = _check_quote(claim["fields"], base)
        else:
            result = _CHECKERS[claim["cls"]](claim["fields"], fetch)
        outcomes.append({**claim, **result})
    counts = {
        "claims": len(outcomes),
        "verified": sum(1 for item in outcomes if item["state"] == "verified"),
        "refuted": sum(1 for item in outcomes if item["state"] == "refuted"),
        "unverifiable": sum(
            1 for item in outcomes if item["state"] == "unverifiable"
        ),
        "malformed": len(malformed),
    }
    if claims_problem or not outcomes:
        state = "unverifiable"
    elif counts["refuted"] or counts["malformed"]:
        state = "refuted"
    elif counts["unverifiable"]:
        state = "unverifiable"
    else:
        state = "verified"
    return {
        "state": state,
        "counts": counts,
        "outcomes": outcomes,
        "malformed": malformed,
        "claims_problem": claims_problem,
        "provenance": PROVENANCE.format(at=_iso(moment), claims=claims_label),
    }


def section_lines(section: dict) -> list[str]:
    lines = []
    if section["claims_problem"]:
        lines.append(f"unverifiable: {section['claims_problem']}")
    for item in section["outcomes"]:
        lines.append(
            f"claim {item['line']} [{item['cls']}] "
            f"{_describe(item)} — {item['state']}: {item['read']}"
        )
    for item in section["malformed"]:
        lines.append(
            f"malformed claim (line {item['line']}): {item['text']} — "
            "a line in no stated form is named, never guessed into a claim"
        )
    return lines


def run_source_check(
    claims_path: Path,
    document_path: Path | None = None,
    *,
    fetch=fetch,
    now: datetime | None = None,
) -> tuple[Found, dict]:
    """(Found, section) for one check over the named
    claims file. Every live source is re-read on the
    run; nothing is written. The run passes only
    when every claim stands verified."""
    moment = now if now is not None else datetime.now(timezone.utc)
    claims: list[dict] = []
    malformed: list[dict] = []
    claims_problem = ""
    if not claims_path.is_file():
        claims_problem = f"the claims path {claims_path} is not a file"
    else:
        try:
            claims_text = claims_path.read_text(encoding="utf-8-sig")
        except (OSError, UnicodeDecodeError):
            claims_problem = (
                f"the claims file {claims_path} cannot be read as UTF-8 text"
            )
        else:
            claims, malformed = parse_claims(claims_text)
    if document_path is not None and not document_path.is_file():
        claims_problem = (
            f"the document path {document_path} is not a file; "
            "no claim is verified against an unread document"
        )
        claims, malformed = [], []
    section = compute_section(
        claims,
        malformed,
        claims_problem,
        claims_path.parent,
        fetch,
        moment,
        str(claims_path),
    )
    if document_path is not None:
        section["provenance"] += (
            f"; the claims drawn from the document {document_path}"
        )
    counts = section["counts"]
    lines = [
        f"source check over {counts['claims']} claim(s) "
        f"({counts['verified']} verified, {counts['refuted']} "
        f"refuted, {counts['unverifiable']} unverifiable, "
        f"{counts['malformed']} malformed)"
    ]
    lines.extend(section_lines(section))
    lines.append(f"provenance: {section['provenance']}.")
    status = "PASS" if section["state"] == "verified" else "FAIL"
    fields = {"state": section["state"], **counts}
    return Found(lines=lines, status=status, fields=fields), section


def _refusal(ctx, lines: list[str], error: str) -> tuple[str, dict]:
    ctx.out.extend(lines)
    return "FAIL", {"error": error}


def source_check(ctx) -> tuple[str, dict]:
    """Handler for ``gameright status source-check``."""
    args = ctx.args
    claims_arg = str(getattr(args, "claims", "") or "")
    if not claims_arg:
        return _refusal(
            ctx,
            [
                "name the claims: --claims PATH, the "
                "document's checkable claims in their "
                "stated forms, one per line. A check "
                "over no claims would say nothing, so "
                "the check did not run."
            ],
            "no-claims",
        )
    document_arg = str(getattr(args, "document", "") or "")
    found, _section = run_source_check(
        Path(claims_arg).expanduser(),
        Path(document_arg).expanduser() if document_arg else None,
    )
    ctx.out.extend(found.lines)
    return found.status, dict(found.fields)
