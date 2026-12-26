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
from .figures import NOT_POOLED, fmt, group_by_version, historical_line, run_stats
from .phrases import arm_godots, arm_mechanisms, godot_phrase, instrument_groups, instrument_phrase, mechanism_phrase


def _render_prompt_matrix(runs: list[dict], setup_cost: dict,
                          lines: list[str]) -> None:
    """The per-prompt matrix of a subject: job medians, drift,
    the preliminary note, savings and break-even, and the
    instrument, mechanism and Godot phrases. Appends to `lines`."""
    # The matrix: every prompt is reported separately, never blended —
    # whether the harness advantage holds under loose prompting, and
    # whether drift differs by arm, is the comparison of interest.
    for prompt in PROMPTS:
        prompt_runs = [r for r in runs if r.get("prompt") == prompt]
        lines += [f"### {PROMPT_LABELS[prompt]}", ""]
        if not prompt_runs:
            lines += ["No runs yet for this prompt.", ""]
            continue

        # Job medians follow the same per-version rule as the setup
        # medians: the table is the newest version measured for each
        # arm (its counts feed the preliminary note, its medians feed
        # savings/break-even), and older versions render below the
        # table as their own historical lines — never blended in.
        arm_versions = {}
        arm_groups = {}
        arm_stats = {}
        arm_parts = {}
        arm_instrument = {}
        for arm in ARMS:
            arm_runs = [r for r in prompt_runs if r["arm"] == arm]
            arm_groups[arm] = group_by_version(arm_runs)
            arm_versions[arm] = list(arm_groups[arm])
            headline = (arm_groups[arm][arm_versions[arm][0]]
                        if arm_versions[arm] else [])
            parts = instrument_groups(headline)
            arm_parts[arm] = parts
            # One counter, named or unrecorded, is one median. Two
            # counters in the same version are not averaged.
            if len(parts) <= 1:
                arm_stats[arm] = run_stats(headline)
                arm_instrument[arm] = parts[0][0] if parts else ""
            else:
                arm_stats[arm] = None
                arm_instrument[arm] = ""

        lines += [
            "| Arm | Runs | Succeeded | Median total tokens (successful runs) "
            "| Median input tokens (successful runs) "
            "| Median output tokens (successful runs) "
            "| Median duration, s (successful runs) |",
            "| --- | --- | --- | --- | --- | --- | --- |",
        ]
        for arm in ARMS:
            if arm_stats[arm] is None:
                rendered = [
                    (f"{arm} [{name or 'unrecorded'}]", run_stats(group),
                     group)
                    for name, group in arm_parts[arm]
                ]
            else:
                headline = (arm_groups[arm][arm_versions[arm][0]]
                            if arm_versions[arm] else [])
                rendered = [(arm, arm_stats[arm], headline)]
            for label, s, group in rendered:
                marker = (" †" if any(r.get("env_mcp") == "unavailable"
                                       for r in group) else "")
                lines.append(
                    f"| {label}{marker} | {s['n']} | {s['ok']} | "
                    f"{fmt(s['median'])} | {fmt(s['median_input'])} | "
                    f"{fmt(s['median_output'])} | "
                    f"{fmt(s['median_duration'])} |"
                )
        lines.append("")

        historical = [(arm, version) for arm in ARMS
                      for version in arm_versions[arm][1:]]
        if historical:
            current = ", ".join(
                f"{arm}: GameRight {arm_versions[arm][0]}"
                for arm in ARMS if len(arm_versions[arm]) > 1)
            lines += [
                "Job medians are grouped per GameRight version — the "
                f"table above is the newest version per arm ({current}, "
                "current). Older versions (historical record):",
                "",
            ]
            for arm, version in historical:
                group = arm_groups[arm][version]
                parts = instrument_groups(group) or [("", group)]
                show = len(parts) > 1 or bool(parts[0][0])
                for name, part in parts:
                    marker = (" †" if any(
                        r.get("env_mcp") == "unavailable" for r in part)
                        else "")
                    lines.append(historical_line(
                        version, arm, marker, run_stats(part), name, show))
            lines.append("")

        drifted = [r for r in prompt_runs
                   if r.get("drift") and r["drift"] != "none"]
        if drifted:
            lines.append("Drift observed (an observation, not a score — "
                         "drifted runs that pass still pass):")
            lines.append("")
            for r in drifted:
                lines.append(
                    f"- {r['arm']} run {r['run']} "
                    f"(GameRight {r.get('gameright_version', '')}): "
                    f"{r['drift']}")
            lines.append("")

        mcp_flagged = [r for r in prompt_runs
                       if r.get("env_mcp") == "unavailable"]
        if mcp_flagged:
            lines.append("MCP-unavailable runs († — recorded with "
                         "env_mcp: unavailable, so these with-arm runs "
                         "measure the CLI surface only):")
            lines.append("")
            for r in mcp_flagged:
                lines.append(
                    f"- † {r['arm']} run {r['run']} "
                    f"(GameRight {r.get('gameright_version', '')})")
            lines.append("")

        counts = []
        for arm in ARMS:
            if arm_stats[arm] is None:
                counts.append(min(len(group)
                                   for _, group in arm_parts[arm]))
            else:
                counts.append(arm_stats[arm]["n"])
        if min(counts) < MIN_RUNS_FOR_HEADLINE:
            lines += [
                f"_Preliminary: fewer than {MIN_RUNS_FOR_HEADLINE} runs in "
                "some arm — medians are not headline numbers yet._",
                "",
            ]

        lines += [
            "| Tier | Savings per job vs WITHOUT (this prompt) "
            "| Break-even repetitions |",
            "| --- | --- | --- |",
        ]
        for tier in TIERS:
            tier_arm = ARM_OF_TIER[tier]
            without_stats = arm_stats["without"]
            tier_stats = arm_stats[tier_arm]
            split = (without_stats is None or tier_stats is None
                     or setup_cost[tier] is NOT_POOLED)
            savings = None
            if not split:
                without = without_stats["median"]
                tier_median = tier_stats["median"]
                if without is not None and tier_median is not None:
                    savings = without - tier_median
            if split:
                payback = "— (token instruments are not pooled)"
            elif setup_cost[tier] is None:
                payback = "— (no setup measured)"
            elif savings is None:
                payback = "— (no job medians yet)"
            elif savings <= 0:
                payback = "no payback at current savings"
            else:
                payback = f"{setup_cost[tier] / savings:.1f}"
            lines.append(f"| {tier} | {fmt(savings)} | {payback} |")
        lines.append("")
        pairs = []
        for arm in ARMS:
            if not arm_versions[arm]:
                continue
            if arm_stats[arm] is None:
                for name, _group in arm_parts[arm]:
                    pairs.append((f"{arm} [{name or 'unrecorded'}]", name))
            else:
                pairs.append((arm, arm_instrument[arm]))
        phrase = instrument_phrase(pairs)
        if phrase:
            lines += [phrase.strip(), ""]
        mech_pairs = []
        for arm in ARMS:
            if not arm_versions[arm]:
                continue
            names = arm_mechanisms(arm_groups[arm][arm_versions[arm][0]])
            if names:
                mech_pairs.append((arm, "/".join(names)))
        mphrase = mechanism_phrase(mech_pairs)
        if mphrase:
            lines += [mphrase.strip(), ""]
        godot_pairs = []
        for arm in ARMS:
            if not arm_versions[arm]:
                continue
            names = arm_godots(arm_groups[arm][arm_versions[arm][0]])
            if names:
                godot_pairs.append((arm, "/".join(names)))
        gphrase = godot_phrase(godot_pairs)
        if gphrase:
            lines += [gphrase.strip(), ""]
