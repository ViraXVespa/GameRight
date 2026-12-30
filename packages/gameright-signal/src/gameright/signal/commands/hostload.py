from __future__ import annotations
from gameright.core.found import Found
from .common import _emit, _layer_connect


#: The host-load read (GR #2788): the standing
#: series' face — per working day, the fifteen-
#: minute load's median and p90, the shares of the
#: day over the saturation line (1.5, this VM's
#: shared CPUs) and inside the crisis band (9.0,
#: where every crisis spot read stood), and the
#: standing workers the same rows carry, so a
#: day's load is priced against its own traffic.
#: The default serve is the summary under the
#: output principle: the latest day's figures as
#: the headline and the last seven days' lines;
#: --all carries every day the series holds.


def _day_line(read: dict) -> str:
    line = (
        f"{read['day']}: {read['samples']} samples,"
        f" load15 median {read['load15_median']:.2f},"
        f" p90 {read['load15_p90']:.2f},"
        f" over-saturation {read['over_saturation']:.0%},"
        f" over-crisis {read['over_crisis']:.0%},"
        f" workers standing median"
        f" {read['workers_median']:g}"
        f" (max {read['workers_max']})")
    if read["boots"] > 1:
        line += (
            f"; {read['boots']} boot stamps stand in"
            " the day — a replacement fell inside it")
    return line


def host_load_cmd(ctx) -> tuple[str, dict]:
    from .. import hostsamples

    db, refusal = _layer_connect(ctx)
    if refusal is not None:
        return _emit(ctx, refusal)
    try:
        rows = hostsamples.read_series(
            db, getattr(ctx.args, "host", None))
    finally:
        db.close()
    if not rows:
        return _emit(ctx, Found(
            lines=["no host-load samples stand in the"
                   " layer yet — the sampler's rows land"
                   " on its sixty-second cadence once"
                   " the deployment stands it"],
            status="PASS",
            fields={"ok": True, "samples": 0, "days": 0}))
    reads = hostsamples.day_reads(rows)
    latest = reads[-1]
    headline = (
        f"host-load: {len(rows)} samples over"
        f" {len(reads)} days; latest {latest['day']}:"
        f" load15 median {latest['load15_median']:.2f},"
        f" p90 {latest['load15_p90']:.2f},"
        f" over-saturation {latest['over_saturation']:.0%},"
        f" over-crisis {latest['over_crisis']:.0%},"
        f" workers standing median"
        f" {latest['workers_median']:g}")
    shown = reads if getattr(ctx.args, "all", False) \
        else reads[-7:]
    lines = [headline] + [_day_line(read) for read in shown]
    if len(shown) < len(reads):
        lines.append(
            f"… {len(reads) - len(shown)} earlier days"
            " stand in the series; --all carries them")
    return _emit(ctx, Found(
        lines=lines, status="PASS",
        fields={
            "ok": True, "samples": len(rows),
            "days": len(reads),
            "latest_day": str(latest["day"]),
            "load15_median": latest["load15_median"],
            "load15_p90": latest["load15_p90"],
            "over_saturation": latest["over_saturation"],
            "over_crisis": latest["over_crisis"],
            "workers_median": latest["workers_median"],
        }))
