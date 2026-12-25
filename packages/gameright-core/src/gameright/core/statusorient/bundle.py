from __future__ import annotations
import json
from datetime import datetime, timezone
from pathlib import Path
from ..found import FILE_CAP_BYTES, _root, _subset_scan_problem, parse_routes
from ..rulings import ruling_line, rulings_section
from ..statuspacket import _iso, load_config, resolve_watch
from .prove import RULESET_REL, _landing_lines, _landing_section, _prove_section
from .changelog import _changelog_lines, _changelog_section, _rulings_lines


def build_bundle(
    root: Path,
    config_arg: str = "",
    requester: str = "default",
    moment: datetime | None = None,
    paths: tuple[str, ...] = (),
    surfaces: tuple[str, ...] = (),
) -> dict:
    """The orientation bundle for one tree, derived fresh
    from its declared sources. Each section stands on its
    own: read, undeclared (a named absence), or unreadable
    (its problems named). The bundle's own state is
    ``served`` when at least one section read and none is
    unreadable, ``defective`` when a declared source
    could not be read, and ``empty`` when the tree
    declares none of the orientation sources at all."""
    moment = moment or datetime.now(timezone.utc)
    changelog = _changelog_section(root)
    landing = _landing_section(root, config_arg, requester)
    prove = _prove_section(root)
    rulings = rulings_section(
        root, paths, surfaces, today=moment.date().isoformat()
    )
    prove_facts = (
        prove["state"] == "read"
        or prove["baselines"]["file_cap"]["state"] == "read"
        or prove["baselines"]["docs_size"]["state"] == "read"
        or "cases" in prove
    )
    any_read = (
        changelog["state"] == "read"
        or landing["state"] == "read"
        or prove_facts
        or rulings["state"] == "read"
    )
    any_unreadable = "unreadable" in (
        changelog["state"],
        landing["state"],
        prove["state"],
        rulings["state"],
    )
    if any_unreadable:
        state = "defective"
    elif not any_read:
        state = "empty"
    else:
        state = "served"
    return {
        "tree": str(root),
        "at": _iso(moment),
        "state": state,
        "changelog": changelog,
        "landing": landing,
        "prove": prove,
        "rulings": rulings,
    }


def _prove_lines(section: dict) -> list[str]:
    if section["state"] == "unreadable":
        lines = ["prove: a declared prove source could not be read:"]
        lines.extend(f"- {p}" for p in section["problems"])
        return lines
    lines: list[str] = []
    if section["state"] == "read":
        ruleset = section["ruleset"]
        lines.append(
            f"prove: the tree's ruleset stands at "
            f"{ruleset['source']} — {ruleset['count']} check(s) "
            "declared:"
        )
        for check in ruleset["checks"]:
            state = "enabled" if check["enabled"] else "DISABLED"
            classes = (
                f" (failures carry: {', '.join(check['classes'])})"
                if check["classes"]
                else ""
            )
            lines.append(f"- {check['name']}: {state}{classes}")
        docs_size = ruleset["docs_size"]
        if docs_size:
            parts = []
            if "limit" in docs_size:
                parts.append(f"limit {docs_size['limit']} bytes")
            for tier, limit in docs_size.get("tiers", {}).items():
                parts.append(f"tier {tier} {limit}")
            lines.append(f"  docs-size: {'; '.join(parts)}")
    else:
        lines.append(
            f"prove: no ruleset stands at {RULESET_REL} — the "
            "built-in default ruleset in gameright-prove "
            "stands; the bundle names its home rather than "
            "copying an enumeration that could drift from it."
        )
    baselines = section["baselines"]
    file_cap = baselines["file_cap"]
    if file_cap["state"] == "read":
        lines.append(
            f"  file-cap: cap {file_cap['cap_bytes']} bytes, "
            f"{file_cap['banked']} banked entries "
            f"({file_cap['source']})"
        )
    docs = baselines["docs_size"]
    if docs["state"] == "read":
        lines.append(
            f"  docs-size: {docs['banked']} banked entries "
            f"({docs['source']})"
        )
    if "cases" in section:
        lines.append(
            f"  prove cases: {section['cases']['count']} "
            f"declared ({section['cases']['source']})"
        )
    return lines


def bundle_lines(bundle: dict) -> list[str]:
    lines = [
        f"orientation bundle for {bundle['tree']} "
        f"(derived at {bundle['at']})"
    ]
    lines.extend(_changelog_lines(bundle["changelog"]))
    lines.extend(_landing_lines(bundle["landing"]))
    lines.extend(_prove_lines(bundle["prove"]))
    lines.extend(_rulings_lines(bundle["rulings"]))
    lines.append(
        "provenance: every fact above was derived fresh at "
        "this run from the tree's declared sources, named "
        "beside each fact; the bundle is served, not "
        "stored — it is written nowhere."
    )
    return lines


def orient(ctx) -> tuple[str, dict]:
    """Handler for ``gameright status orient``."""
    args = ctx.args
    root = _root(ctx)
    bundle = build_bundle(
        root,
        config_arg=str(getattr(args, "config", "") or ""),
        requester=str(getattr(args, "requester", "") or "default"),
        paths=tuple(getattr(args, "path", None) or ()),
        surfaces=tuple(getattr(args, "surface", None) or ()),
    )
    changelog = bundle["changelog"]
    landing = bundle["landing"]
    prove = bundle["prove"]
    rulings = bundle["rulings"]
    fields = {
        "state": bundle["state"],
        "version": changelog.get("current", ""),
        "mode": changelog.get("mode", ""),
        "pending": changelog.get("pending_count", 0),
        "derived": changelog.get("derived") or "",
        "landing_checks": landing.get("count", 0),
        "prove_checks": (
            prove["ruleset"]["count"] if prove["state"] == "read" else 0
        ),
        "rulings": (
            len(rulings["governing"])
            if rulings["state"] == "read"
            else 0
        ),
        "rulings_due": (
            len(rulings["review_due"])
            if rulings["state"] == "read"
            else 0
        ),
    }
    if bundle["state"] == "defective":
        fields["error"] = "declared-source-unreadable"
    if getattr(args, "json", False):
        ctx.out.extend(
            json.dumps(bundle, indent=2).splitlines()
        )
        if bundle["state"] == "empty":
            fields["error"] = "no-orientation-sources"
    elif bundle["state"] == "empty":
        ctx.out.extend(
            [
                "orientation refused — this tree declares "
                "none of the orientation sources: no "
                "CHANGELOG.md or changelog/, no landing "
                f"declaration, no prove records under "
                "design/, and no rulings record at "
                "design/rulings.jsonl. The bundle serves "
                "no verdict over an empty universe; there "
                "is nothing here to orient by."
            ]
        )
        return "FAIL", {**fields, "error": "no-orientation-sources"}
    else:
        ctx.out.extend(bundle_lines(bundle))
    status = "PASS" if bundle["state"] == "served" else "FAIL"
    if bundle["state"] == "defective":
        fields["error"] = "declared-source-unreadable"
    return status, fields
