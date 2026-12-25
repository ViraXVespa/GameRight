from __future__ import annotations
from datetime import datetime, timezone
from pathlib import Path
from ..found import Found
from .claims import _read_source, parse_claims
from .section import compute_section, section_lines


def run_figures_check(
    source_paths: list[Path],
    claims_path: Path | None = None,
    *,
    now: datetime | None = None,
) -> tuple[Found, dict]:
    """(Found, section) for one check over the named
    source records and, when given, one claims file.
    Every file is re-read on the run; nothing is
    written. The run passes when the state is ``agree``
    or ``extracted`` and fails on any disagreement or
    on a record it could not read."""
    moment = now if now is not None else datetime.now(timezone.utc)
    sources = [_read_source(path) for path in source_paths]
    claims: list[dict] = []
    malformed: list[dict] = []
    claims_problem = ""
    if claims_path is not None:
        if not claims_path.is_file():
            claims_problem = (
                f"the claims path {claims_path} is not a file"
            )
        else:
            try:
                claims_text = claims_path.read_text(
                    encoding="utf-8-sig"
                )
            except (OSError, UnicodeDecodeError):
                claims_problem = (
                    f"the claims file {claims_path} cannot be "
                    "read as UTF-8 text"
                )
            else:
                claims, malformed = parse_claims(claims_text)
    section = compute_section(
        sources, claims, malformed, claims_problem, moment
    )
    counts = section["counts"]
    lines = [
        f"figures check over {counts['sources']} source "
        f"record(s) ({counts['figures']} figure(s) "
        f"extracted, {counts['claims']} claim(s) supplied, "
        f"{counts['disagreements']} disagreement(s))",
    ]
    lines.extend(section_lines(section))
    lines.append(f"provenance: {section['provenance']}.")
    status = (
        "PASS"
        if section["state"] in ("agree", "extracted")
        else "FAIL"
    )
    fields = {
        "state": section["state"],
        "sources": counts["sources"],
        "figures": counts["figures"],
        "claims": counts["claims"],
        "disagreements": counts["disagreements"],
    }
    return Found(lines=lines, status=status, fields=fields), section


def _refusal(ctx, lines: list[str], error: str) -> tuple[str, dict]:
    ctx.out.extend(lines)
    return "FAIL", {"error": error}


def figures_check(ctx) -> tuple[str, dict]:
    """Handler for ``gameright status figures-check``."""
    args = ctx.args
    sources = [
        str(source) for source in (getattr(args, "source", None) or [])
    ]
    if not sources:
        return _refusal(
            ctx,
            [
                "name the records: --source PATH, a source "
                "record file whose figures the run extracts "
                "(repeatable). A check over no sources would "
                "say nothing, so the check did not run."
            ],
            "no-sources",
        )
    claims_arg = str(getattr(args, "claims", "") or "")
    found, _section = run_figures_check(
        [Path(source).expanduser() for source in sources],
        Path(claims_arg).expanduser() if claims_arg else None,
    )
    ctx.out.extend(found.lines)
    return found.status, dict(found.fields)
