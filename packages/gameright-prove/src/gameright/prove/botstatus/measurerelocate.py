from __future__ import annotations
import json
from ..prove import DOCS_SIZE_BYTES, docs_size, file_cap, prove_ruleset
from gameright.core.doclayout import tree_path
from .read import JobMeasure, WARN_BASELINE_REL
from .line import _Tree, _cap_items, _optional_builder
from .measure import _measure_extract, _measure_size_sweep


def _measure_relocate(tree: _Tree) -> JobMeasure:
    items: list[str] = []
    script_cap = tree.script_cap()
    if script_cap is not None and not script_cap.fields.get("error"):
        _o, _d, strays, _b = _cap_items(script_cap)
        items += [f"STRAY {rel} (outside the code roots)" for rel in strays]
    build_check = _optional_builder("gameright.doc.codemap", "build_check")
    if build_check is None:
        if items:
            return JobMeasure(
                "items",
                f"{len(items)} stray script(s) outside the code roots — "
                "and the code-map half is not measured: the doc "
                "toolset (gameright-doc) is not installed for this Python",
                items=items,
                counts={"strays": len(items)},
            )
        return JobMeasure(
            "unmeasured",
            "the code-map check lives in the doc toolset "
            "(gameright-doc), which is not installed for this "
            "Python — install it to measure this job",
        )
    found = build_check(tree.root)
    error = found.fields.get("error")
    if error == "missing-code-map":
        if items:
            return JobMeasure(
                "items",
                f"{len(items)} stray script(s) outside the code roots — "
                "and no code map at design/code-map.md to judge the "
                "rest against",
                items=items,
                counts={"strays": len(items)},
            )
        return JobMeasure(
            "unmeasured",
            "no code map at design/code-map.md — relocate judges "
            "every file against the map's rows, and this tree "
            "carries none, so there is nothing to judge against",
        )
    if error:
        problem = found.lines[2] if len(found.lines) > 2 else (
            found.lines[0] if found.lines else error
        )
        return JobMeasure(
            "error", f"the code-map check could not run: {problem}",
            counts={"error": error},
        )
    if not found.fields.get("scripts") and found.status == "INFO":
        return JobMeasure(
            "unmeasured",
            "the code-map check examined no live code here: "
            + " ".join(found.lines[4:]),
        )
    map_items = [
        line for line in found.lines
        if line.startswith(("UNMAPPED ", "MISSING ", "DUPLICATE "))
    ]
    items += map_items
    unmapped = int(found.fields.get("unmapped", 0))
    missing = int(found.fields.get("missing", 0))
    duplicate = int(found.fields.get("duplicate", 0))
    strays = len(items) - len(map_items)
    parts: list[str] = []
    if unmapped:
        parts.append(f"{unmapped} unmapped")
    if missing:
        parts.append(f"{missing} missing")
    if duplicate:
        parts.append(f"{duplicate} in two rows")
    if strays:
        parts.append(f"{strays} stray(s) outside the code roots")
    return JobMeasure(
        "items" if items else "quiet",
        ", ".join(parts) if parts else "every file where its system claims",
        items=items,
        counts={"unmapped": unmapped, "missing": missing,
                "duplicate": duplicate, "strays": strays},
    )


def _measure_docs_sweep(tree: _Tree) -> JobMeasure:
    rules, problem = prove_ruleset(tree.root)
    limit = DOCS_SIZE_BYTES
    tiers: tuple = ()
    components: tuple = ()
    note = ""
    if problem:
        note = (
            f" — design/prove_rules.yaml could not be read ({problem}); "
            f"the default limit {DOCS_SIZE_BYTES} was used"
        )
    elif rules is not None:
        declared = rules.get("docs-size", {}).get("limit")
        if declared is not None:
            limit = int(declared)
        tiers = tuple(rules.get("docs-size", {}).get("tiers") or ())
        components = tuple(rules.get("docs-size", {}).get("components") or ())
    found = docs_size(tree.root, limit=limit, tiers=tiers, components=components)
    if not found.fields.get("files"):
        return JobMeasure(
            "unmeasured",
            "docs-size found no Markdown docs under this tree "
            "(root, design/, docs/, .grok/skills/)" + note,
        )
    over = int(found.fields.get("over", 0))
    files = int(found.fields.get("files", 0))
    items = [
        line[len("OVER "):] for line in found.lines[1:]
        if line.startswith("OVER ")
    ]
    if tiers:
        headline = f"{over} of {files} docs over their tier budgets"
        counts = {"over": over, "files": files, "limit": limit,
                  "tiers": len(tiers)}
    else:
        headline = f"{over} of {files} docs over the {limit}-byte budget"
        counts = {"over": over, "files": files, "limit": limit}
    return JobMeasure(
        "items" if items else "quiet",
        headline + note,
        items=items,
        counts=counts,
    )


def _measure_warnscan(tree: _Tree) -> JobMeasure:
    root = tree.root
    if not (root / "project.godot").is_file():
        return JobMeasure(
            "unmeasured",
            "no project.godot under this tree: warnscan parses a "
            "Godot project's run output, and this tree has no "
            "Godot run to scan",
        )
    baseline = tree_path(root, WARN_BASELINE_REL)
    if not baseline.is_file():
        return JobMeasure(
            "items",
            "no warnscan baseline saved",
            items=[
                f"no baseline at {WARN_BASELINE_REL} — the job's "
                f"first work is `gameright prove warnscan "
                f"--save-baseline {WARN_BASELINE_REL}`"
            ],
            counts={"baseline": 0},
        )
    try:
        data = json.loads(baseline.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        return JobMeasure(
            "error",
            f"the warnscan baseline at {WARN_BASELINE_REL} is not "
            f"readable JSON: {exc}",
            counts={"error": "baseline-unreadable"},
        )
    if not isinstance(data, list):
        return JobMeasure(
            "error",
            f"the warnscan baseline at {WARN_BASELINE_REL} is not "
            "a list of findings, so no count stands on it",
            counts={"error": "baseline-not-a-list"},
        )
    return JobMeasure(
        "quiet",
        f"baseline saved at {WARN_BASELINE_REL} ({len(data)} "
        "findings); new warnings beyond it are the job's own run "
        f"to measure (`gameright prove warnscan --baseline "
        f"{WARN_BASELINE_REL}`) — a status read does not launch "
        "the engine",
        counts={"baseline": len(data)},
    )


_MEASURERS = {
    "size-sweep": _measure_size_sweep,
    "extract": _measure_extract,
    "relocate": _measure_relocate,
    "docs-sweep": _measure_docs_sweep,
    "warnscan": _measure_warnscan,
}
