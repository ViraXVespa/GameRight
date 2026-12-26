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
from .figures import NOT_POOLED, _tier_segments, fmt, group_by_version, median_duration, median_input, median_output, median_total
from .phrases import arm_godots, godot_phrase, instrument_groups


def _render_setups(setups: list[dict], lines: list[str]) -> dict:
    """The setup-cost section of a subject: per-version setup
    medians, session counts, wall-clock and Godot versions.
    Appends to `lines` and returns the headline setup cost per
    tier, which the break-even table reads."""
    # Setup medians follow the same per-version grouping as the job
    # and boot medians (group_by_version above): the newest version's
    # medians are the headline and feed break-even; older versions
    # render as their own labelled historical lines.
    setup_groups = group_by_version(setups)
    setup_versions = list(setup_groups)
    # Headline (break-even) figures: per tier, the median over that
    # tier's sessions at the newest version that measured the tier.
    setup_cost, setup_input, setup_output = {}, {}, {}
    for tier in TIERS:
        setup_cost[tier] = setup_input[tier] = setup_output[tier] = None
        for version in setup_versions:
            tier_rows = [r for r in setup_groups[version]
                         if r.get("tier") == tier]
            if tier_rows:
                if len(instrument_groups(tier_rows)) > 1:
                    setup_cost[tier] = NOT_POOLED
                    setup_input[tier] = NOT_POOLED
                    setup_output[tier] = NOT_POOLED
                else:
                    setup_cost[tier] = median_total(tier_rows)
                    setup_input[tier] = median_input(tier_rows)
                    setup_output[tier] = median_output(tier_rows)
                break
    if setups:
        for idx, version in enumerate(setup_versions):
            group = setup_groups[version]
            tag = "current" if idx == 0 else "historical record"
            segments = []
            for tier in TIERS:
                tier_rows = [r for r in group if r.get("tier") == tier]
                if tier_rows:
                    segments.extend(_tier_segments(tier_rows))
            lines += [
                f"Setup cost (one-time per project, median tokens) — "
                f"GameRight {version} ({tag}): "
                + " · ".join(segments),
                "",
            ]
        lines += [
            "Setup sessions per tier: "
            + " · ".join(
                f"{tier} — " + ", ".join(
                    f"{len([r for r in setup_groups[v] if r.get('tier') == tier])} "
                    f"at GameRight {v}"
                    for v in setup_versions
                    if any(r.get("tier") == tier for r in setup_groups[v]))
                for tier in TIERS
                if any(r.get("tier") == tier for r in setups)),
            "",
        ]
        for idx, version in enumerate(setup_versions):
            group = setup_groups[version]
            durations = {
                tier: median_duration([r for r in group
                                       if r.get("tier") == tier])
                for tier in TIERS
            }
            if any(v is not None for v in durations.values()):
                tag = "current" if idx == 0 else "historical record"
                lines += [
                    f"Setup wall-clock (median seconds) — "
                    f"GameRight {version} ({tag}): "
                    + " · ".join(f"{tier}: {fmt(durations[tier])}"
                                 for tier in TIERS
                                 if durations[tier] is not None),
                    "",
                ]

        godot_pairs = []
        for tier in TIERS:
            for version in setup_versions:
                tier_rows = [r for r in setup_groups[version]
                             if r.get("tier") == tier]
                if tier_rows:
                    names = arm_godots(tier_rows)
                    if names:
                        godot_pairs.append((tier, "/".join(names)))
                    break
        gphrase = godot_phrase(godot_pairs)
        if gphrase:
            lines += [gphrase.strip(), ""]
    return setup_cost
