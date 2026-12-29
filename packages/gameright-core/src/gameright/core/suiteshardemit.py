"""suiteshardemit — re-earn a suite's shard-weights table.

Split out of ``suiteshard`` at the file cap: a timing discovery
run over the suite, each module's share of the whole scaled to
the suite's declared suite_seconds (its standing measure), the
table written in the form :func:`suiteshard.load_weights` reads,
provenance stated in the file. Modules the timing run never
reached (a file whose cases live in a sibling's classes) take
the median share, as the partition's own default would give
them. Local absolute times are the measuring machine's; the
shares are the datum the partition deals by, and the table is
re-earned from the board's per-shard lines when they stand.

The board form (``--emit-weights-from-board``, issue #2130)
is that re-earn: a local timing run's shares rank files as the
measuring machine runs them, and the ranking does not transfer
to the board — dealt loads of 162.5/159.8/159.8/159.7 read on
the board as shard totals whose ratios to the deal swung from
0.22× to 2.51×, stably misranked (one shard at 1.6–1.7× its
neighbour in every run). The board form corrects the table
from the board's own record: it reproduces the deal from the
committed table, reads each fed log's per-shard lines for the
suite, and rescales each shard's files by the geometric mean
of (actual ÷ dealt) over the fed runs — the prior table's
shares kept within a shard, the balance between shards set by
the board. A log whose shard lines do not number the deal's
shards did not run this table's deal and is refused, and fed
logs that disagree on the deal's per-shard test counts did
not all run the same deal and are refused together.

The membership form (issue #2520) is that re-earn with the
record the position form always lacked. The position form
prices the reproduced deal's piles by a fed log's per-shard
totals, but a fed log's shards are the piles its own job's
re-earn dealt, and the two memberships barely agree —
measured on the consecutive deals of two landed runs, one
suite's shard held none of the same modules across the two
deals — so the factor earned by one pile was spent on
another, and the correction could not converge. Since
#2520 each shard's text in the board log is headed by a
membership line naming the modules it ran; when the fed
logs carry those lines, the emit prices per module: a
shard's ratio is its actual seconds over the dealt sum of
the modules that sat in it, and each module is rescaled by
the geometric mean of the ratios of the shards it sat in.
Prices follow modules, not shard positions. A log whose
membership does not partition the suite's standing modules
ran another corpus and stands aside for this form; when no
fed log carries membership, the position form prices the
set whole, exactly as before — the older record stays
usable, and the transition is one run deep.

The seconds form (issue #2539) is that re-earn with the
record the membership form always lacked. A pile's ratio
prices its members uniformly, so a heavy module priced
light inside a pile whose total its price already matched
was a fixed point: the godot pair's deals, balanced to
the unit in priced terms, ran at ratios of 0.13x to 1.77x
against their prices, run after run, and no correction
the pile form can make moves a price it cannot see. Since
#2539 each shard's child is the timing form
(``suiteshardchild``), and its text carries one seconds
line per module the run attributed time to; when the fed
logs carry those lines, the emit prices per module from
the module's own seconds, each log's seconds normalized
to the prior table's dealt total so the table's scale is
the board's standing mass, not one run's. A line naming
a module outside the shard's membership — a module whose
cases live in a sibling's classes, attributed to the
sibling as the timing form attributes — stands in the
record unpriced, and the module it fed keeps the price
its own shards earn. A log without the lines stands
aside for this form, exactly as a log without membership
lines stands aside for the membership form; the
precedence is seconds, membership, position, and each
transition is one run deep.
"""
from __future__ import annotations

import json
import math
import re
import statistics
import time
import unittest
from pathlib import Path

from .suiteshard import (
    deal,
    declared_seconds,
    declared_shards,
    load_weights,
    suite_label,
    suite_modules,
)

_ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")
_RAN_RE = re.compile(r"Ran (\d+) tests? in (\d+(?:\.\d+)?)s")
_MEMBERSHIP_RE = re.compile(r"Shard modules (\d+)/(\d+): (.+)$")
_SECONDS_RE = re.compile(r"Shard module seconds: (\S+) (\d+(?:\.\d+)?)$")


def emit_weights(suite_dir: str, out_path: Path) -> dict[str, float]:
    """Time the suite per module and write its weights table
    to ``out_path``; returns the weights written."""
    suite = unittest.TestLoader().discover(
        suite_dir, top_level_dir=suite_dir)
    durations: dict[str, float] = {}

    class Timing(unittest.TestResult):
        def __init__(self) -> None:
            super().__init__()
            self.mark = 0.0

        def startTest(self, test) -> None:  # noqa: N802
            super().startTest(test)
            self.mark = time.perf_counter()

        def stopTest(self, test) -> None:  # noqa: N802
            super().stopTest(test)
            module = test.__class__.__module__
            durations[module] = durations.get(module, 0.0) + (
                time.perf_counter() - self.mark)

    suite.run(Timing())
    total = sum(durations.values())
    declared = declared_seconds(suite_dir) or total
    weights: dict[str, float] = {}
    if total > 0:
        median_share = statistics.median(
            v / total for v in durations.values())
        for name in suite_modules(suite_dir):
            share = durations.get(name, 0.0) / total or median_share
            weights[name] = max(0.1, round(share * declared, 1))
    table = {
        "suite": suite_label(suite_dir),
        "source": "Per-file shares of a full-suite timing run "
                  "(gameright.core.suiteshard --emit-weights), "
                  "scaled to the suite's declared suite_seconds.",
        "board_suite_seconds": declared,
        "weights": weights,
    }
    out_path.write_text(json.dumps(table, indent=1) + "\n",
                        encoding="utf-8")
    return weights


def board_shard_lines(log_text: str,
                      suite: str) -> list[tuple[int, float]]:
    """(tests, seconds) per shard from a board log's sharded
    group for ``suite``, in shard order. The aggregated step
    collects a sharded suite's outputs under one group header
    and replays the shards in deal order, so the group's
    ``Ran N tests in Ts`` lines are the shards' own records;
    lines outside the group (the serial suites, other suites'
    groups) are not the suite's shards and are not read."""
    found: list[tuple[int, float]] = []
    in_group = False
    for raw in log_text.splitlines():
        line = _ANSI_RE.sub("", raw)
        if ("##[group]Suite:" in line
                and f"Suite: {suite} (" in line
                and "sharded (ran concurrently)" in line):
            in_group = True
            continue
        if in_group:
            if "##[endgroup]" in line:
                break
            match = _RAN_RE.search(line)
            if match:
                found.append(
                    (int(match.group(1)), float(match.group(2))))
    return found


def board_shard_membership(log_text: str,
                           suite: str) -> list[list[str]]:
    """Per-shard module lists from a board log's sharded
    group for ``suite``, in shard order — the membership
    lines ``suiteshard.run_shards`` heads each shard's text
    with (issue #2520), read from the same group
    :func:`board_shard_lines` reads the totals from. A group
    printed before the lines stood yields []; a group whose
    lines do not number themselves in order yields [] too
    — a malformed record is read as no record, and the
    caller prices from the totals, as before."""
    found: list[tuple[int, int, list[str]]] = []
    in_group = False
    for raw in log_text.splitlines():
        line = _ANSI_RE.sub("", raw)
        if ("##[group]Suite:" in line
                and f"Suite: {suite} (" in line
                and "sharded (ran concurrently)" in line):
            in_group = True
            continue
        if in_group:
            if "##[endgroup]" in line:
                break
            match = _MEMBERSHIP_RE.search(line)
            if match:
                found.append(
                    (int(match.group(1)), int(match.group(2)),
                     match.group(3).split()))
    if any(idx != pos + 1 or total != len(found)
           for pos, (idx, total, _) in enumerate(found)):
        return []
    return [members for _, _, members in found]


def board_shard_module_seconds(log_text: str,
                               suite: str) -> list[dict[str, float]]:
    """Per-shard {module: seconds} from a board log's
    sharded group for ``suite`` — the seconds lines
    ``suiteshardchild`` prints (issue #2539), segmented by
    the group's membership lines: the lines after
    membership line i and before line i+1 are shard i's.
    Returns [] when the group carries no membership lines
    in order (the validity :func:`board_shard_membership`
    judges), when the segments do not number the shards,
    or when any shard's segment carries no seconds line
    at all — a partial record is read as no record for
    this form, and the caller prices from membership,
    as before."""
    membership = board_shard_membership(log_text, suite)
    if not membership:
        return []
    segments: list[dict[str, float]] = []
    current: dict[str, float] | None = None
    in_group = False
    for raw in log_text.splitlines():
        line = _ANSI_RE.sub("", raw)
        if ("##[group]Suite:" in line
                and f"Suite: {suite} (" in line
                and "sharded (ran concurrently)" in line):
            in_group = True
            continue
        if in_group:
            if "##[endgroup]" in line:
                break
            if _MEMBERSHIP_RE.search(line):
                current = {}
                segments.append(current)
                continue
            match = _SECONDS_RE.search(line)
            if match and current is not None:
                current[match.group(1)] = float(match.group(2))
    if len(segments) != len(membership):
        return []
    if any(not segment for segment in segments):
        return []
    return segments


def _membership_logs(
    logs: list[tuple[str, str]],
    suite: str,
    modules: list[str],
) -> list[tuple[str, list[list[str]], list[tuple[int, float]]]]:
    """(name, membership, shard lines) for each fed log the
    membership form can price from: its group carries
    membership lines, one per shard line, partitioning the
    suite's standing modules exactly. A log without the
    lines predates them; a log whose membership names a
    module the suite no longer stands, or omits one it
    does, ran another corpus — both stand aside for
    this form."""
    found = []
    for name, text in logs:
        membership = board_shard_membership(text, suite)
        if not membership:
            continue
        lines = board_shard_lines(text, suite)
        if len(lines) != len(membership):
            continue
        dealt = [m for shard in membership for m in shard]
        if sorted(dealt) != modules:
            continue
        found.append((name, membership, lines))
    return found


def _prices_from_membership(
    prior: dict[str, float],
    modules: list[str],
    median: float,
    member_logs: list,
) -> dict[str, float]:
    """Per-module prices from membership-carrying logs
    (issue #2520): a shard's ratio is its actual seconds
    over the dealt sum of the modules that sat in it, and
    each module takes the geometric mean of the ratios of
    the shards it sat in, over the fed logs."""
    ratios: dict[str, list[float]] = {m: [] for m in modules}
    for _, membership, lines in member_logs:
        for idx, members in enumerate(membership):
            dealt_sum = sum(
                prior.get(m, median) for m in members)
            if dealt_sum > 0:
                ratio = lines[idx][1] / dealt_sum
                for module in members:
                    ratios[module].append(ratio)
    weights: dict[str, float] = {}
    for module in modules:
        seen = ratios[module]
        factor = (
            math.exp(sum(math.log(r) for r in seen) / len(seen))
            if seen else 1.0)
        weights[module] = max(
            0.1, round(prior.get(module, median) * factor, 1))
    return weights


def _seconds_logs(
    logs: list[tuple[str, str]],
    suite: str,
    modules: list[str],
) -> list[tuple[str, list[list[str]], list[dict[str, float]]]]:
    """(name, membership, per-shard seconds) for each fed
    log the seconds form can price from (issue #2539): its
    group carries membership lines partitioning the
    suite's standing modules exactly (the membership
    form's own test) and a seconds segment for every
    shard. A log without the lines predates them; a log
    whose membership names another corpus ran another
    deal — both stand aside for this form."""
    found = []
    for name, text in logs:
        membership = board_shard_membership(text, suite)
        if not membership:
            continue
        dealt = [m for shard in membership for m in shard]
        if sorted(dealt) != modules:
            continue
        segments = board_shard_module_seconds(text, suite)
        if len(segments) != len(membership):
            continue
        found.append((name, membership, segments))
    return found


def _prices_from_module_seconds(
    prior: dict[str, float],
    modules: list[str],
    median: float,
    second_logs: list,
) -> dict[str, float] | None:
    """Per-module prices from seconds-carrying logs
    (issue #2539): each log's per-module seconds are
    normalized to the prior table's dealt total — the
    table's scale is the board's standing mass, not one
    run's — and a module's new price is the geometric
    mean of its normalized seconds over the logs that
    name it in a shard whose membership names it. A
    seconds line naming a module outside the shard's
    membership stands in the record unpriced. A module
    no fed log names keeps its prior price; a module
    read at the lines' own resolution floor takes the
    standing 0.1 floor. Returns None when no fed log
    priced any module, so the caller falls to the
    membership form."""
    dealt_total = sum(prior.get(m, median) for m in modules)
    seen: dict[str, list[float]] = {m: [] for m in modules}
    priced = False
    for _, membership, segments in second_logs:
        member_seconds: dict[str, float] = {}
        for members, segment in zip(membership, segments):
            for module in members:
                if module in segment:
                    member_seconds[module] = segment[module]
        log_total = sum(member_seconds.values())
        if log_total <= 0 or dealt_total <= 0:
            continue
        scale = dealt_total / log_total
        for module, seconds in member_seconds.items():
            seen[module].append(max(seconds * scale, 0.1))
            priced = True
    if not priced:
        return None
    weights: dict[str, float] = {}
    for module in modules:
        values = seen[module]
        if values:
            weights[module] = max(
                0.1, round(math.exp(
                    sum(math.log(v) for v in values)
                    / len(values)), 1))
        else:
            weights[module] = max(
                0.1, round(prior.get(module, median), 1))
    return weights


def emit_weights_from_board(
    suite_dir: str,
    out_path: Path,
    logs: list[tuple[str, str]],
) -> dict[str, float]:
    """Re-earn the weights table from board logs and write it
    to ``out_path``; returns the weights written. ``logs`` are
    (name, log text) pairs — the name stands in the table's
    provenance. When the fed logs carry per-shard module
    seconds (issue #2539), the seconds form prices the
    table: per module, from its own seconds, over the logs
    that carry the lines. When they carry shard membership
    (issue #2520), the membership form prices it instead:
    per module, from the shards it sat in, over the logs
    that carry the lines — a log without them stands
    aside for that form. When none do, the deal is
    reproduced from the committed table, so every fed log
    must carry that deal's per-shard lines; one that does
    not is refused, not averaged in."""
    declared = declared_shards(suite_dir)
    if declared is None:
        raise ValueError(
            f"{suite_dir} declares no suite_shards; "
            "there is no deal to re-earn against")
    count, weights_path = declared
    prior = load_weights(weights_path)
    modules = suite_modules(suite_dir)
    median = statistics.median(prior.values()) if prior else 1.0
    second_logs = _seconds_logs(
        logs, suite_label(suite_dir), modules)
    if second_logs:
        weights = _prices_from_module_seconds(
            prior, modules, median, second_logs)
        if weights is not None:
            names = ", ".join(
                name for name, _, _ in second_logs)
            table = {
                "suite": suite_label(suite_dir),
                "source": "Re-earned from the board's "
                          "per-shard module seconds "
                          "(gameright.core.suiteshard "
                          "--emit-weights-from-board): each "
                          "module priced by the geometric "
                          "mean, over the fed board logs — "
                          f"{names} — of its own seconds in "
                          "the shards whose membership names "
                          "it, each log's seconds normalized "
                          "to the prior table's dealt total "
                          "— prices follow modules' own "
                          "times, not their piles' totals. "
                          "Board totals swing run to run; "
                          "the ratios are the datum.",
                "board_suite_seconds": round(
                    sum(weights.values()), 1),
                "weights": weights,
            }
            out_path.write_text(
                json.dumps(table, indent=1) + "\n",
                encoding="utf-8")
            return weights
    member_logs = _membership_logs(
        logs, suite_label(suite_dir), modules)
    if member_logs:
        weights = _prices_from_membership(
            prior, modules, median, member_logs)
        names = ", ".join(name for name, _, _ in member_logs)
        table = {
            "suite": suite_label(suite_dir),
            "source": "Re-earned from the board's per-shard "
                      "lines and shard membership "
                      "(gameright.core.suiteshard "
                      "--emit-weights-from-board): each "
                      "module rescaled by the geometric mean, "
                      "over the fed board logs — "
                      f"{names} — of (actual / dealt) for "
                      "the shards it sat in, the dealt sum "
                      "taken over the modules that sat in the "
                      "shard — prices follow modules, not "
                      "shard positions. Board totals swing "
                      "run to run; the ratios are the datum.",
            "board_suite_seconds": round(
                sum(weights.values()), 1),
            "weights": weights,
        }
        out_path.write_text(
            json.dumps(table, indent=1) + "\n",
            encoding="utf-8")
        return weights
    parts = deal(modules, prior, count)
    dealt = [sum(prior.get(m, median) for m in part)
             for part in parts]
    ratios: list[list[float]] = [[] for _ in parts]
    counts: list[int] | None = None
    for name, text in logs:
        lines = board_shard_lines(text, suite_label(suite_dir))
        if len(lines) != len(parts):
            raise ValueError(
                f"{name} carries {len(lines)} shard lines for "
                f"the suite; the deal from the committed table "
                f"has {len(parts)} shards — the log did not run "
                "this table's deal")
        log_counts = [tests for tests, _ in lines]
        if counts is None:
            counts = log_counts
        elif log_counts != counts:
            raise ValueError(
                f"{name} carries per-shard test counts "
                f"{log_counts}; the fed logs before it read "
                f"{counts} — the logs did not all run the same "
                "deal, so their ratios do not price one table")
        for idx, (_, seconds) in enumerate(lines):
            if dealt[idx] > 0:
                ratios[idx].append(seconds / dealt[idx])
    if not logs or any(not shard_ratios for shard_ratios in ratios):
        raise ValueError(
            "no fed log prices every shard; nothing to re-earn "
            "the table from")
    factors = [
        math.exp(sum(math.log(r) for r in shard_ratios)
                 / len(shard_ratios))
        for shard_ratios in ratios
    ]
    weights: dict[str, float] = {}
    for idx, part in enumerate(parts):
        for module in part:
            weights[module] = max(
                0.1, round(prior.get(module, median)
                           * factors[idx], 1))
    names = ", ".join(name for name, _ in logs)
    table = {
        "suite": suite_label(suite_dir),
        "source": "Re-earned from the board's per-shard lines "
                  "(gameright.core.suiteshard "
                  "--emit-weights-from-board): each shard's "
                  "files rescaled by the geometric mean of "
                  "(actual / dealt) over the fed board logs — "
                  f"{names} — the prior table's shares kept "
                  "within each shard, the balance between "
                  "shards set by the board. Board totals swing "
                  "run to run; the ratios are the datum.",
        "board_suite_seconds": round(sum(weights.values()), 1),
        "weights": weights,
    }
    out_path.write_text(json.dumps(table, indent=1) + "\n",
                        encoding="utf-8")
    return weights
