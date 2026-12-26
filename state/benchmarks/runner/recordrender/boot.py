from __future__ import annotations
from recordvalidate import (
    ARM_OF_TIER,
    ARMS,
    BOOT_ARMS,
    MIN_RUNS_FOR_HEADLINE,
    PROMPTS,
    PROMPT_LABELS,
    TIERS,
)
from .phrases import arm_godots, arm_mechanisms, godot_phrase, instrument_groups, instrument_phrase, mechanism_phrase
from .figures import fmt, group_by_version, historical_line, run_stats


def render_boot_subject(subject: str, rows: list[dict]) -> list[str]:
    """Render a boot-context battery subject: per-run numbers first
    (a battery's n is small and every run is evidence), medians
    beside them, and the direction stated plainly either way."""
    lines = [f"## {subject}", ""]
    runs = [r for r in rows
            if r["kind"] == "run" and r["subject"] == subject]
    if not runs:
        lines += ["No runs yet.", ""]
        return lines
    lines += [
        "Boot-context battery: five fixed orientation questions, "
        "scored against a fixed key; a run succeeds only at 5/5. "
        "Per-run numbers are the record — medians are headline "
        f"figures only at {MIN_RUNS_FOR_HEADLINE}+ runs per arm.",
        "",
        "| Arm | Run | Agent | Input tokens | Output tokens | "
        "Total tokens | Succeeded |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for arm in BOOT_ARMS:
        for r in sorted((r for r in runs if r["arm"] == arm),
                        key=lambda r: r["run"]):
            marker = (" †" if r.get("env_mcp") == "unavailable"
                      else "")
            lines.append(
                f"| {arm}{marker} | {r['run']} | "
                f"{r['agent_id'][:8]} | {fmt(r['input_tokens'])} | "
                f"{fmt(r['output_tokens'])} | {fmt(r['total_tokens'])} "
                f"| {'yes' if r['success'] else 'no'} |")
    lines.append("")
    # Boot medians follow the same per-version rule as every other
    # median in the summary: the table (and the direction verdict
    # below) is the newest version measured for each arm; older
    # versions render as their own historical lines. The per-run
    # table above is the record and stays ungrouped.
    arm_versions = {}
    arm_groups = {}
    stats = {}
    arm_parts = {}
    arm_instrument = {}
    for arm in BOOT_ARMS:
        arm_runs = [r for r in runs if r["arm"] == arm]
        arm_groups[arm] = group_by_version(arm_runs)
        arm_versions[arm] = list(arm_groups[arm])
        headline = (arm_groups[arm][arm_versions[arm][0]]
                    if arm_versions[arm] else [])
        parts = instrument_groups(headline)
        arm_parts[arm] = parts
        if len(parts) <= 1:
            stats[arm] = run_stats(headline)
            arm_instrument[arm] = parts[0][0] if parts else ""
        else:
            stats[arm] = None
            arm_instrument[arm] = ""
    lines += [
        "| Arm | Runs | Succeeded | Median total (successful) | "
        "Median input | Median output |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for arm in BOOT_ARMS:
        if stats[arm] is None:
            rendered = [
                (f"{arm} [{name or 'unrecorded'}]", run_stats(group))
                for name, group in arm_parts[arm]
            ]
        else:
            rendered = [(arm, stats[arm])]
        for label, s in rendered:
            lines.append(
                f"| {label} | {s['n']} | {s['ok']} | {fmt(s['median'])} | "
                f"{fmt(s['median_input'])} | {fmt(s['median_output'])} |")
    lines.append("")
    historical = [(arm, version) for arm in BOOT_ARMS
                  for version in arm_versions[arm][1:]]
    if historical:
        current = ", ".join(
            f"{arm}: GameRight {arm_versions[arm][0]}"
            for arm in BOOT_ARMS if len(arm_versions[arm]) > 1)
        lines += [
            "Boot medians are grouped per GameRight version — the "
            f"table above is the newest version per arm ({current}, "
            "current). Older versions (historical record):",
            "",
        ]
        for arm, version in historical:
            group = arm_groups[arm][version]
            parts = instrument_groups(group) or [("", group)]
            show = len(parts) > 1 or bool(parts[0][0])
            for name, part in parts:
                # The boot historical line has never carried the †
                # marker (the per-run table above does). Keep that.
                lines.append(historical_line(
                    version, arm, "", run_stats(part), name, show))
        lines.append("")
    counts = []
    for arm in BOOT_ARMS:
        if stats[arm] is None:
            counts.append(min(len(group) for _, group in arm_parts[arm]))
        else:
            counts.append(stats[arm]["n"])
    if min(counts) < MIN_RUNS_FOR_HEADLINE:
        lines += [
            f"_Preliminary: fewer than {MIN_RUNS_FOR_HEADLINE} runs "
            "in some arm — medians are not headline numbers yet._",
            "",
        ]
    if stats["without"] is None or stats["with-boot"] is None:
        lines += [
            "Direction: token instruments are not pooled, so no "
            "single median difference is stated.",
            "",
        ]
    else:
        without = stats["without"]["median"]
        with_boot = stats["with-boot"]["median"]
        if without is not None and with_boot is not None:
            diff = with_boot - without
            if diff < 0:
                verdict = (f"the with-boot median is {fmt(-diff)} tokens "
                           "LOWER than without on this battery")
            elif diff > 0:
                verdict = (f"the with-boot median is {fmt(diff)} tokens "
                           "HIGHER than without on this battery — the "
                           "harness boot cost more here, as recorded")
            else:
                verdict = "the two medians are equal on this battery"
            pairs = [(arm, arm_instrument[arm])
                     for arm in BOOT_ARMS if arm_versions[arm]]
            phrase = instrument_phrase(pairs)
            lines += [
                f"Direction (medians, successful runs): {verdict}.{phrase}",
                "",
            ]
    mech_pairs = []
    for arm in BOOT_ARMS:
        if not arm_versions[arm]:
            continue
        names = arm_mechanisms(arm_groups[arm][arm_versions[arm][0]])
        if names:
            mech_pairs.append((arm, "/".join(names)))
    mphrase = mechanism_phrase(mech_pairs)
    if mphrase:
        lines += [mphrase.strip(), ""]
    godot_pairs = []
    for arm in BOOT_ARMS:
        if not arm_versions[arm]:
            continue
        names = arm_godots(arm_groups[arm][arm_versions[arm][0]])
        if names:
            godot_pairs.append((arm, "/".join(names)))
    gphrase = godot_phrase(godot_pairs)
    if gphrase:
        lines += [gphrase.strip(), ""]
    drifted = [r for r in runs
               if r.get("drift") and r["drift"] != "none"]
    if drifted:
        lines.append("Drift observed (an observation, not a score):")
        lines.append("")
        for r in drifted:
            lines.append(
                f"- {r['arm']} run {r['run']} "
                f"(GameRight {r.get('gameright_version', '')}): "
                f"{r['drift']}")
        lines.append("")
    return lines
