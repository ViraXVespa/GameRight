from __future__ import annotations
from .read import JobMeasure
from .line import _Tree, _cap_items, _optional_builder


def _measure_size_sweep(tree: _Tree) -> JobMeasure:
    found = tree.file_cap()
    if found.fields.get("error"):
        detail = found.lines[0] if found.lines else str(found.fields["error"])
        return JobMeasure(
            "error",
            f"file-cap could not measure: {detail}",
            counts={"error": found.fields["error"]},
        )
    if not found.fields.get("checked"):
        return JobMeasure(
            "unmeasured",
            "file-cap examined nothing here: " + " ".join(found.lines),
        )
    over, dupe, _stray, band = _cap_items(found)
    seen = {item.split(" bytes=")[0] for item in over}
    band_seen = seen | {item.split(" bytes=")[0] for item in band}
    notes: list[str] = []
    script_cap = tree.script_cap()
    if script_cap is not None and not script_cap.fields.get("error"):
        sc_over, sc_dupe, _sc_stray, sc_band = _cap_items(script_cap)
        for item in sc_over:
            if item.split(" bytes=")[0] not in seen:
                over.append(item)
                seen.add(item.split(" bytes=")[0])
                band_seen.add(item.split(" bytes=")[0])
        known_dupe = set(dupe)
        for item in sc_dupe:
            if item not in known_dupe:
                dupe.append(item)
        for item in sc_band:
            if item.split(" bytes=")[0] not in band_seen:
                band.append(item)
                band_seen.add(item.split(" bytes=")[0])
    elif script_cap is None and tree.has_gd_files():
        notes.append(
            "script-cap not measured: the Godot toolset "
            "(gameright-godot) is not installed for this Python"
        )
    # A file in file-cap's band but over script-cap's lower cap
    # (the two checks' limits can differ) is over, not pressure:
    # the merged over set wins the path.
    band = [item for item in band if item.split(" bytes=")[0] not in seen]
    parts: list[str] = []
    if over:
        parts.append(f"{len(over)} over the floor")
    if band:
        parts.append(f"{len(band)} in the sweep band")
    if dupe:
        parts.append(f"{len(dupe)} duplicate basenames")
    headline = ", ".join(parts) if parts else "nothing over the floor, band empty"
    if notes:
        headline += " — " + "; ".join(notes)
    items = over + dupe
    return JobMeasure(
        "items" if items else "quiet",
        headline,
        items=items,
        counts={"over": len(over), "band": len(band), "dupes": len(dupe)},
    )


def _measure_extract(tree: _Tree) -> JobMeasure:
    dupes_check = _optional_builder("gameright.godot.prove", "dupes_check")
    if dupes_check is None:
        return JobMeasure(
            "unmeasured",
            "the dupes sweep lives in the Godot toolset "
            "(gameright-godot), which is not installed for this "
            "Python — install it to measure this job",
        )
    found = dupes_check(tree.root, gate=True)
    if found.fields.get("godot_qa") == "missing":
        return JobMeasure(
            "unmeasured",
            "the dupes sweep's godot_qa kit is not importable for "
            "this Python: " + " ".join(found.lines),
        )
    if found.status == "FAIL" and "new" not in found.fields:
        problem = found.lines[-1] if found.lines else "the dupes gate could not run"
        return JobMeasure("error", f"the dupes gate could not run: {problem}")
    items: list[str] = []
    for line in found.lines:
        if line.startswith("NEW "):
            items.append(line[4:])
        elif line.startswith("STALE "):
            items.append(line)
    new = int(found.fields.get("new", 0))
    stale = int(found.fields.get("stale", 0))
    nowhy = int(found.fields.get("nowhy", 0))
    kept = int(found.fields.get("kept", 0))
    findings = int(found.fields.get("findings", 0))
    parts: list[str] = []
    if new:
        parts.append(f"{new} duplicate group(s) no allowlist entry confesses")
    if stale:
        parts.append(f"{stale} stale allowlist entr(ies)")
    if nowhy:
        parts.append(f"{nowhy} allowlist entr(ies) without a why")
    if not parts:
        parts.append(
            f"{findings} duplicate group(s) standing, every gated one "
            "confessed in the allowlist" if findings else "no duplicates standing"
        )
    return JobMeasure(
        "items" if items or nowhy else "quiet",
        ", ".join(parts),
        items=items,
        counts={"new": new, "stale": stale, "nowhy": nowhy, "kept": kept,
                "findings": findings},
    )
