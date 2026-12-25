from __future__ import annotations
from datetime import datetime, timezone
from pathlib import Path
from .. import statuspacket
from ..found import Found, _clip, _root
from ..statuspacket import _iso
from ..statusreport import _resolve
from .patterns import DECISIONS_REL, MEMORY_NAME, REGISTRY_REL
from .surface import _check_surface
from .records import _layout


PROVENANCE = (
    "the ruling records read from {surfaces} at {at}, "
    "and every cited source read from its own file in "
    "the same run — the records are verified against "
    "their sources, never edited"
)


def compute_section(
    surfaces: list[dict], moment: datetime
) -> dict:
    """The check's section over its surfaces. Its
    state is ``unverified`` when any surface could
    not be read, ``defective`` when any candidate
    stands, and ``sound`` otherwise."""
    candidates = sum(len(s["candidates"]) for s in surfaces)
    if any(s["state"] == "unverified" for s in surfaces):
        state = "unverified"
    elif candidates:
        state = "defective"
    else:
        state = "sound"
    return {
        "state": state,
        "surfaces": surfaces,
        "counts": {
            "surfaces": len(surfaces),
            "records": sum(s["records"] for s in surfaces),
            "verified": sum(s["verified"] for s in surfaces),
            "candidates": candidates,
            "declared": sum(len(s["declared"]) for s in surfaces),
        },
        "provenance": PROVENANCE.format(
            surfaces=", ".join(s["path"] for s in surfaces),
            at=_iso(moment),
        ),
    }


def _candidate_line(surface: dict, candidate: dict) -> str:
    head = (
        f"Scripture check: {Path(surface['path']).name} — "
        f"{candidate['record']}: "
    )
    quote = _clip(_layout(candidate["quote"]), 120)
    if candidate["kind"] == "gloss-only":
        return head + candidate["detail"] + "."
    if candidate["kind"] == "unresolved-source":
        return head + candidate["detail"] + f' — "{quote}"'
    if candidate["kind"] == "not-found":
        where = candidate["detail"] or (
            "the quoted span does not stand in the source "
            "it cites"
        )
        return (
            head
            + f"{where} ({candidate['source']}) — a "
            f'candidate misquote or wrong citation: "{quote}"'
        )
    extra = _clip(_layout(candidate["extra"]), 160)
    if candidate["detail"] == "after":
        return (
            head
            + "the quoted span stands in its source as "
            "only part of the source's sentence — a "
            "candidate truncation; the source "
            f'continues: "{extra}"'
        )
    if candidate["detail"] == "before":
        return (
            head
            + "the quoted span stands in its source as "
            "only part of the source's sentence — a "
            "candidate truncation; the source's "
            f'sentence opens earlier: "{extra}"'
        )
    return (
        head
        + "the quoted span stands in its source as "
        "only part of the source's sentence — a "
        f'candidate truncation; the source carries: "{extra}"'
    )


def section_lines(section: dict) -> list[str]:
    """The verdict in plain words: every candidate
    named with its record, its class and its
    evidence; every declared record named as
    declared; and the boundary stated — the
    candidates are verbatim-fidelity candidates for
    judgement, and the check claims nothing about
    load-bearing words or fused rulings."""
    lines: list[str] = []
    for surface in section["surfaces"]:
        name = Path(surface["path"]).name
        if surface["state"] == "unverified":
            lines.append(
                f"Scripture check: the surface at "
                f"{surface['path']} could not be read "
                f"({surface['problem']}), so its records "
                "are unverified — no verdict should stand "
                "on a surface this run did not read."
            )
            continue
        lines.append(
            f"Scripture check: {name} — "
            f"{surface['records']} ruling record(s), "
            f"{surface['verified']} quoted span(s) "
            "verified against their cited sources, "
            f"{len(surface['candidates'])} candidate(s), "
            f"{len(surface['declared'])} declared "
            "gloss-only."
        )
        for candidate in surface["candidates"]:
            lines.append(_candidate_line(surface, candidate))
        for declared_name in surface["declared"]:
            lines.append(
                f"Scripture check: {name} — "
                f"{declared_name}: declared gloss-only "
                "on its face — named, not a candidate."
            )
    counts = section["counts"]
    if section["state"] == "sound":
        lines.append(
            "Scripture check: every cited quoted span "
            "on the surfaces above stands verbatim in "
            "the source it cites, and every ruling "
            "record carries one or declares itself "
            "gloss-only on its face."
        )
    elif section["state"] == "defective":
        lines.append(
            f"Scripture check: {counts['candidates']} "
            "verbatim-fidelity candidate(s) stand "
            "above. They are candidates for judgement, "
            "not verdicts: whether a gloss's word is "
            "load-bearing, and whether two rulings "
            "were fused into one record, stay agentic "
            "judgements this check does not make."
        )
    return lines


def run_scripture_check(
    surface_paths: list[Path],
    source_roots: list[Path] | None = None,
    *,
    now: datetime | None = None,
) -> tuple[Found, dict]:
    """(Found, section) for one check over the named
    surfaces. A surface that is not a file, or cannot
    be read as UTF-8 text, leaves the run
    ``unverified`` with the problem named — never an
    empty pass. Nothing is written; the run fails on
    any state but sound."""
    moment = now if now is not None else datetime.now(timezone.utc)
    roots = list(source_roots or [])
    cache: dict[str, str | None] = {}
    surfaces = [
        _check_surface(path, roots, cache)
        for path in surface_paths
    ]
    section = compute_section(surfaces, moment)
    counts = section["counts"]
    lines = [
        f"scripture check over {counts['surfaces']} "
        f"surface(s) ({counts['records']} ruling "
        f"record(s), {counts['verified']} span(s) "
        f"verified, {counts['candidates']} candidate(s), "
        f"{counts['declared']} declared gloss-only)",
    ]
    lines.extend(section_lines(section))
    lines.append(f"provenance: {section['provenance']}.")
    status = "PASS" if section["state"] == "sound" else "FAIL"
    fields = {
        "state": section["state"],
        "surfaces": counts["surfaces"],
        "records": counts["records"],
        "verified": counts["verified"],
        "candidates": counts["candidates"],
        "declared": counts["declared"],
    }
    return Found(lines=lines, status=status, fields=fields), section


def _refusal(ctx, lines: list[str], error: str) -> tuple[str, dict]:
    ctx.out.extend(lines)
    return "FAIL", {"error": error}


def scripture_check(ctx) -> tuple[str, dict]:
    """Handler for ``gameright status scripture-check``."""
    args = ctx.args
    named = [
        str(s) for s in (getattr(args, "surface", None) or [])
    ]
    roots = [
        Path(s).expanduser()
        for s in (getattr(args, "sources", None) or [])
    ]
    if named:
        found, _section = run_scripture_check(
            [Path(s).expanduser() for s in named], roots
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
    watch = statuspacket.resolve_watch(
        config, requester, None, "", ""
    )
    paths = [
        _resolve(root, watch.gates or REGISTRY_REL),
        _resolve(root, watch.decisions or DECISIONS_REL),
        Path.home() / MEMORY_NAME,
    ]
    found, _section = run_scripture_check(paths, roots)
    ctx.out.extend(found.lines)
    return found.status, dict(found.fields)
