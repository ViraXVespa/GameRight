from __future__ import annotations
from datetime import datetime, timezone
from pathlib import Path
from .. import statuspacket
from ..found import Found, _root
from ..statusreport import _resolve
from .registry import REGISTRY_REL, parse_registry
from .section import compute_section, section_lines, unverified_section


def run_gates_check(
    registry_path: Path,
    *,
    now: datetime | None = None,
) -> tuple[Found, dict]:
    """(Found, section) for one check over one registry
    file. A registry that is not a file, or cannot be
    read as UTF-8 text, is ``unverified`` with the
    problem named — never an empty pass. Nothing is
    written; the run fails on any state but sound."""
    moment = now if now is not None else datetime.now(timezone.utc)
    registry = str(registry_path)
    if not registry_path.is_file():
        section = unverified_section(
            registry, "the path is not a file", moment
        )
    else:
        try:
            text = registry_path.read_text(encoding="utf-8-sig")
        except (OSError, UnicodeDecodeError):
            section = unverified_section(
                registry, "the file cannot be read as UTF-8 text",
                moment,
            )
        else:
            section = compute_section(
                parse_registry(text), registry, moment
            )
    counts = section["counts"]
    lines = [
        f"gates check over {section['registry']} "
        f"({counts['gates']} gate(s): {counts['waiting']} "
        f"waiting, {counts['released']} released, "
        f"{counts['parked']} parked, "
        f"{counts['defects']} defect(s))",
    ]
    lines.extend(section_lines(section))
    lines.append(f"provenance: {section['provenance']}.")
    status = "PASS" if section["state"] == "sound" else "FAIL"
    fields = {
        "state": section["state"],
        "gates": counts["gates"],
        "waiting": counts["waiting"],
        "released": counts["released"],
        "parked": counts["parked"],
        "defects": counts["defects"],
        "registry": section["registry"],
    }
    return Found(lines=lines, status=status, fields=fields), section


def _refusal(ctx, lines: list[str], error: str) -> tuple[str, dict]:
    ctx.out.extend(lines)
    return "FAIL", {"error": error}


def gates_check(ctx) -> tuple[str, dict]:
    """Handler for ``gameright status gates-check``."""
    args = ctx.args
    registry_arg = str(getattr(args, "registry", "") or "")
    if registry_arg:
        found, _section = run_gates_check(
            Path(registry_arg).expanduser()
        )
        ctx.out.extend(found.lines)
        return found.status, dict(found.fields)
    root = _root(ctx)
    config, problems = statuspacket.load_config(root)
    if problems:
        return _refusal(
            ctx,
            problems + ["The check did not run."],
            "bad-config",
        )
    requester = str(
        getattr(args, "requester", "")
        or statuspacket.DEFAULT_REQUESTER
    )
    watch = statuspacket.resolve_watch(config, requester, None, "", "")
    declared = watch.gates or REGISTRY_REL
    found, _section = run_gates_check(_resolve(root, declared))
    ctx.out.extend(found.lines)
    return found.status, dict(found.fields)
