from __future__ import annotations
import statistics
from .phrases import instrument_groups


class _NotPooled:
    """A headline figure whose rows name more than one token counter.

    Those rows are not one median (#188 ruling: counters are not
    silently pooled). Identity-compared; never a token count.
    """


NOT_POOLED = _NotPooled()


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


def historical_line(version: str, arm: str, marker: str, stats: dict,
                    instrument: str, show_instrument: bool) -> str:
    """One older-version median line. The instrument clause is
    omitted when the group is a single unrecorded counter, so a
    Muse-only summary keeps the line it had before the field existed."""
    line = (
        f"- GameRight {version} — {arm}{marker}: "
        f"{stats['n']} runs, {stats['ok']} succeeded; "
        f"median total {fmt(stats['median'])} "
        f"(input {fmt(stats['median_input'])} · "
        f"output {fmt(stats['median_output'])})")
    if show_instrument:
        line += f", instrument {instrument or 'unrecorded'}"
    if stats["median_duration"] is not None:
        line += f"; median duration {fmt(stats['median_duration'])} s"
    return line


def _tier_segments(tier_rows: list[dict]) -> list[str]:
    """Setup-cost fragments for one tier at one version. One counter
    keeps the unlabelled fragment; two counters are listed apart and
    are not averaged."""
    parts = instrument_groups(tier_rows)
    if len(parts) <= 1:
        return [
            f"{tier_rows[0].get('tier')}: {fmt(median_total(tier_rows))} "
            f"(input {fmt(median_input(tier_rows))} · "
            f"output {fmt(median_output(tier_rows))})"
        ]
    segments = []
    for name, part in parts:
        label = name or "unrecorded"
        tier = part[0].get("tier")
        segments.append(
            f"{tier} [{label}]: {fmt(median_total(part))} "
            f"(input {fmt(median_input(part))} · "
            f"output {fmt(median_output(part))})")
    return segments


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
