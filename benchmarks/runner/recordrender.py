#!/usr/bin/env python3
"""Render the benchmark summary from the record.

Every figure in results/SUMMARY.md is computed here: the medians
(over successful runs only, grouped per GameRight version — never
blended across versions), the per-subject sections for job-matrix
subjects and boot-context battery subjects, and the summary text
itself. record.py's render command writes the text this module
builds; nothing here touches the filesystem.
"""

from __future__ import annotations

import statistics

from recordvalidate import (
    ARM_OF_TIER,
    ARMS,
    BOOT_ARMS,
    MIN_RUNS_FOR_HEADLINE,
    PROMPTS,
    PROMPT_LABELS,
    TIERS,
)

def _median_field(rows: list[dict], field: str) -> float | None:
    if not rows:
        return None
    return statistics.median(r[field] for r in rows)


def median_total(rows: list[dict]) -> float | None:
    return _median_field(rows, "total_tokens")


def median_input(rows: list[dict]) -> float | None:
    return _median_field(rows, "input_tokens")


def median_output(rows: list[dict]) -> float | None:
    return _median_field(rows, "output_tokens")


def median_duration(rows: list[dict]) -> float | None:
    values = [r["duration_seconds"] for r in rows
              if r.get("duration_seconds") is not None]
    if not values:
        return None
    return statistics.median(values)


def fmt(value) -> str:
    if value is None:
        return "—"
    if isinstance(value, float) and value == int(value):
        value = int(value)
    return f"{value:,}" if isinstance(value, int) else f"{value:,.1f}"


def _version_key(version: str):
    """Sort key for GameRight versions: dotted-numeric versions order
    by their numeric parts; anything else orders below them by its
    text. One rule for every per-version grouping in the summary."""
    parts = str(version).split(".")
    if all(p.isdigit() for p in parts):
        return (1, tuple(int(p) for p in parts), "")
    return (0, (), str(version))


def versions_newest_first(rows: list[dict]) -> list[str]:
    """The distinct GameRight versions in rows, newest first."""
    return sorted({r.get("gameright_version", "") for r in rows},
                  key=_version_key, reverse=True)


def group_by_version(rows: list[dict]) -> dict:
    """Split rows into {version: [rows]} — medians are computed per
    version, never blended across versions: a figure that silently
    mixes an old version's runs into the current number quotes a
    superseded configuration as current (suite README: Publication
    rule — Currency)."""
    return {version: [r for r in rows
                      if r.get("gameright_version", "") == version]
            for version in versions_newest_first(rows)}


def run_stats(runs: list[dict]) -> dict:
    """Run counts and medians over one homogeneous group of runs
    (the successful-run population carries every median)."""
    ok = [r for r in runs if r["success"]]
    return {
        "n": len(runs),
        "ok": len(ok),
        "median": median_total(ok),
        "median_input": median_input(ok),
        "median_output": median_output(ok),
        "median_duration": median_duration(ok),
    }


def render_subject(subject: str, rows: list[dict]) -> list[str]:
    lines = [f"## {subject}", ""]
    setups = [r for r in rows if r["kind"] == "setup" and r["subject"] == subject]
    runs = [r for r in rows if r["kind"] == "run" and r["subject"] == subject]
    if not setups and not runs:
        lines += ["No runs yet.", ""]
        return lines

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
                    segments.append(
                        f"{tier}: {fmt(median_total(tier_rows))} "
                        f"(input {fmt(median_input(tier_rows))} · "
                        f"output {fmt(median_output(tier_rows))})")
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
        for arm in ARMS:
            arm_runs = [r for r in prompt_runs if r["arm"] == arm]
            arm_groups[arm] = group_by_version(arm_runs)
            arm_versions[arm] = list(arm_groups[arm])
            headline = (arm_groups[arm][arm_versions[arm][0]]
                        if arm_versions[arm] else [])
            arm_stats[arm] = run_stats(headline)

        lines += [
            "| Arm | Runs | Succeeded | Median total tokens (successful runs) "
            "| Median input tokens (successful runs) "
            "| Median output tokens (successful runs) "
            "| Median duration, s (successful runs) |",
            "| --- | --- | --- | --- | --- | --- | --- |",
        ]
        for arm in ARMS:
            s = arm_stats[arm]
            headline = (arm_groups[arm][arm_versions[arm][0]]
                        if arm_versions[arm] else [])
            marker = (" †" if any(r.get("env_mcp") == "unavailable"
                                   for r in headline) else "")
            lines.append(
                f"| {arm}{marker} | {s['n']} | {s['ok']} | "
                f"{fmt(s['median'])} | {fmt(s['median_input'])} | "
                f"{fmt(s['median_output'])} | {fmt(s['median_duration'])} |"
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
                s = run_stats(group)
                marker = (" †" if any(r.get("env_mcp") == "unavailable"
                                       for r in group) else "")
                line = (
                    f"- GameRight {version} — {arm}{marker}: "
                    f"{s['n']} runs, {s['ok']} succeeded; "
                    f"median total {fmt(s['median'])} "
                    f"(input {fmt(s['median_input'])} · "
                    f"output {fmt(s['median_output'])})")
                if s["median_duration"] is not None:
                    line += (f"; median duration "
                             f"{fmt(s['median_duration'])} s")
                lines.append(line)
            lines.append("")

        drifted = [r for r in prompt_runs
                   if r.get("drift") and r["drift"] != "none"]
        if drifted:
            lines.append("Drift observed (an observation, not a score — "
                         "drifted runs that pass still pass):")
            lines.append("")
            for r in drifted:
                lines.append(f"- {r['arm']} run {r['run']}: {r['drift']}")
            lines.append("")

        mcp_flagged = [r for r in prompt_runs
                       if r.get("env_mcp") == "unavailable"]
        if mcp_flagged:
            lines.append("MCP-unavailable runs († — the runtime that ran "
                         "them cannot attach MCP servers to agent "
                         "sessions, so these with-arm runs measure the "
                         "CLI surface only):")
            lines.append("")
            for r in mcp_flagged:
                lines.append(f"- † {r['arm']} run {r['run']}")
            lines.append("")

        counts = [arm_stats[a]["n"] for a in ARMS]
        if min(counts) < MIN_RUNS_FOR_HEADLINE:
            lines += [
                f"_Preliminary: fewer than {MIN_RUNS_FOR_HEADLINE} runs in "
                "some arm — medians are not headline numbers yet._",
                "",
            ]

        without = arm_stats["without"]["median"]
        lines += [
            "| Tier | Savings per job vs WITHOUT (this prompt) "
            "| Break-even repetitions |",
            "| --- | --- | --- |",
        ]
        for tier in TIERS:
            tier_median = arm_stats[ARM_OF_TIER[tier]]["median"]
            savings = None
            if without is not None and tier_median is not None:
                savings = without - tier_median
            if setup_cost[tier] is None:
                payback = "— (no setup measured)"
            elif savings is None:
                payback = "— (no job medians yet)"
            elif savings <= 0:
                payback = "no payback at current savings"
            else:
                payback = f"{setup_cost[tier] / savings:.1f}"
            lines.append(f"| {tier} | {fmt(savings)} | {payback} |")
        lines.append("")

    lines += [
        "Break-even is an estimate, not a promise: setup cost ÷ savings per "
        "job, assuming savings stay roughly constant per similar job. See "
        "the suite README for the protocol and confounds.",
        "",
    ]
    return lines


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
    for arm in BOOT_ARMS:
        arm_runs = [r for r in runs if r["arm"] == arm]
        arm_groups[arm] = group_by_version(arm_runs)
        arm_versions[arm] = list(arm_groups[arm])
        headline = (arm_groups[arm][arm_versions[arm][0]]
                    if arm_versions[arm] else [])
        stats[arm] = run_stats(headline)
    lines += [
        "| Arm | Runs | Succeeded | Median total (successful) | "
        "Median input | Median output |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for arm in BOOT_ARMS:
        s = stats[arm]
        lines.append(
            f"| {arm} | {s['n']} | {s['ok']} | {fmt(s['median'])} | "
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
            s = run_stats(arm_groups[arm][version])
            lines.append(
                f"- GameRight {version} — {arm}: {s['n']} runs, "
                f"{s['ok']} succeeded; median total {fmt(s['median'])} "
                f"(input {fmt(s['median_input'])} · "
                f"output {fmt(s['median_output'])})")
        lines.append("")
    counts = [stats[a]["n"] for a in BOOT_ARMS]
    if min(counts) < MIN_RUNS_FOR_HEADLINE:
        lines += [
            f"_Preliminary: fewer than {MIN_RUNS_FOR_HEADLINE} runs "
            "in some arm — medians are not headline numbers yet._",
            "",
        ]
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
        lines += [f"Direction (medians, successful runs): {verdict}.",
                  ""]
    drifted = [r for r in runs
               if r.get("drift") and r["drift"] != "none"]
    if drifted:
        lines.append("Drift observed (an observation, not a score):")
        lines.append("")
        for r in drifted:
            lines.append(f"- {r['arm']} run {r['run']}: {r['drift']}")
        lines.append("")
    return lines

def render_summary(rows: list[dict]) -> str:
    """The summary's full text for a record: header, the
    MCP-unavailable standing note when such runs are present,
    the no-runs preamble when the record is empty, and one
    section per subject (boot-battery subjects render through
    render_boot_subject)."""
    subjects = sorted({r["subject"] for r in rows} | {"open-rpg-guard"})
    out = [
        "# Benchmark results",
        "",
        "Rendered by `runner/record.py render` from `results.jsonl`. "
        "Do not edit by hand — record rows and re-render.",
        "",
    ]
    mcp_unavailable = [r for r in rows if r.get("kind") == "run"
                       and r.get("env_mcp") == "unavailable"]
    if mcp_unavailable:
        out += [
            "**MCP-unavailable runs present (†).** Some with-arm runs "
            "below were recorded with `env_mcp: unavailable`: the "
            "runtime that ran them cannot attach MCP servers to agent "
            "sessions, so those runs measure the CLI surface only (the "
            "same generated registry the MCP surface serves). The "
            "MCP-enabled comparison for those cells is still owed.",
            "",
        ]
    if not rows:
        out += [
            "**No runs yet.** The suite is specified and its checks are "
            "calibrated; the first paired trials run after the GameRight "
            "release carrying the canonical adoption prompt (0.1.1) is "
            "published, since the measured setup is that published prompt.",
            "",
            "The hypothesis under test (not a conclusion): full adoption "
            "costs more up front than simple adoption and saves more per "
            "job. Each subject runs a two-prompt matrix (a direct prompt "
            "and a loose one, same job, same check); the tables report, "
            "per prompt and tier: setup cost, per-job cost, savings per "
            "job vs WITHOUT, break-even repetitions, and drift observed.",
            "",
        ]
    for subject in subjects:
        subject_runs = [r for r in rows if r["kind"] == "run"
                        and r["subject"] == subject]
        if subject_runs and all(r.get("battery") == "boot-context"
                                for r in subject_runs):
            out += render_boot_subject(subject, rows)
        else:
            out += render_subject(subject, rows)
    return "\n".join(out)
