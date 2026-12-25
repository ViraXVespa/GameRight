from __future__ import annotations
from datetime import datetime, timezone
from pathlib import Path
from .. import statusdispatch, statuspacket
from ..found import Found, _clip, _root
from ..statusreport import _resolve
from .check import compute_section, section_lines
from .judge import judge_claim
from .parse import parse_claims


def run_verify_check(
    source_paths: list[Path],
    root: Path,
    *,
    now: datetime | None = None,
) -> tuple[Found, dict]:
    """(Found, section) for one check over the named
    claims sources. Nothing is written; the run
    passes on sound and weakened, and fails on any
    other state."""
    moment = now if now is not None else datetime.now(timezone.utc)
    sources = [str(path) for path in source_paths]
    claims: list[dict] = []
    problems: list[str] = []
    for path in source_paths:
        if not path.is_file():
            problems.append(
                f"the claims source {path} is not a file, "
                "so its claims stand unread"
            )
            continue
        try:
            text = path.read_text(encoding="utf-8-sig")
        except (OSError, UnicodeDecodeError):
            problems.append(
                f"the claims source {path} cannot be read "
                "as UTF-8 text, so its claims stand unread"
            )
            continue
        for claim in parse_claims(str(path), text):
            judge_claim(claim, root)
            claims.append(claim)
    section = compute_section(claims, sources, problems, moment)
    return _check_found(section), section


def _check_found(section: dict) -> Found:
    counts = section["counts"]
    lines = [
        f"verify check over {len(section['sources'])} "
        f"claims source(s) ({counts['claims']} map-moving "
        f"claim(s): {counts['strong']} on rendered "
        f"evidence, {counts['weak']} weak (flag reads), "
        f"{counts['defects']} defective, "
        f"{counts['unresolved']} unresolved, "
        f"{counts['unreached']} unreached)",
    ]
    lines.extend(section_lines(section))
    lines.append(f"provenance: {section['provenance']}.")
    status = (
        "PASS"
        if section["state"] in ("sound", "weakened")
        else "FAIL"
    )
    fields = {
        "state": section["state"],
        "claims": counts["claims"],
        "strong": counts["strong"],
        "weak": counts["weak"],
        "defects": counts["defects"],
        "unresolved": counts["unresolved"],
        "unreached": counts["unreached"],
        "sources": len(section["sources"]),
    }
    return Found(lines=lines, status=status, fields=fields)


def _refusal(ctx, lines: list[str], error: str) -> tuple[str, dict]:
    ctx.out.extend(lines)
    return "FAIL", {"error": error}


def verify_check(ctx) -> tuple[str, dict]:
    """Handler for ``gameright status verify-check``.

    With ``--claims`` named directly, those files are
    the run's only subjects and the config is not
    loaded at all — an unrelated config problem must
    not block the read, the gates-check rule. Without
    it, the sources resolve through the config: the
    ``claims:`` path list (layered top-level /
    profile like ``gates:``), or the configured
    checkpoint when no list stands."""
    args = ctx.args
    claims_arg = [
        str(value)
        for value in (getattr(args, "claims", None) or [])
        if str(value).strip()
    ]
    root = _root(ctx)
    if claims_arg:
        source_paths = [
            Path(value).expanduser() for value in claims_arg
        ]
        found, _section = run_verify_check(source_paths, root)
        ctx.out.extend(found.lines)
        return found.status, dict(found.fields)
    config, problems = statuspacket.load_config(root)
    if problems:
        return _refusal(
            ctx, problems + ["The check did not run."], "bad-config"
        )
    requester = str(
        getattr(args, "requester", "")
        or statuspacket.DEFAULT_REQUESTER
    )
    watch = statuspacket.resolve_watch(config, requester, None, "", "")
    declared = list(watch.claims)
    if not declared and watch.checkpoint:
        declared = [watch.checkpoint]
    if not declared:
        return _refusal(
            ctx,
            [
                "Verify check refused: no claims source is "
                "named — pass --claims PATH (repeatable), "
                "declare claims: in design/status.yaml, or "
                "configure a checkpoint for the check to "
                "read. The check does not run over sources "
                "it was never pointed at."
            ],
            "no-claims-source",
        )
    source_paths = [_resolve(root, raw) for raw in declared]
    found, _section = run_verify_check(source_paths, root)
    ctx.out.extend(found.lines)
    return found.status, dict(found.fields)
