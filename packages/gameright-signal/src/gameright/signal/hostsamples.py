"""The host-load series (GR #2788): the Resource
Monitor's sampling leg.

The CPU Audit (GR #2711) established that the layer
carried no record of this machine's load — no table,
no column, no row form held a load average for any
host — so whether the house's CI and Prove changes
improved this VM's CPU usage stood unanswerable in
either direction. This module is the priced smallest
form the Audit returned: one writer sampling the
host's three load averages and the standing workers
count into the sibling ``host_samples`` table every
sixty seconds, and the per-working-day read that
prices a day's load against the traffic the same
rows carry.

The load figures are the one line ``/proc/loadavg``
carries — no dependency, no agent. The boot stamp
is the machine's boot identity
(``/proc/sys/kernel/random/boot_id``), read at each
sample and carried on the row: a VM replacement
changes it, so one machine's span is bounded inside
the series itself instead of silently mixing into
the next machine's days.

Two lines price a day's figures, both named from
the record. The saturation line is 1.5 — this VM's
shared CPUs; a fifteen-minute load at it is a
machine fully spoken for. The crisis band begins
at 9.0: every crisis spot read the house holds
stood in it (9.27 and 9.40 over fifteen minutes on
2026-12-19 and 2026-12-17, 9.30 in the asking act
of 2026-12-29). The shares are read on load15, the
figure those readings carried.

The writer's standing form is a supervised runner
in the VM deployment beside ``monitor_runner.py``
(the deployment's own file, in the Surface Monitor
runner's shape); this module carries the sample
and the read, the runner carries the cadence and
the deployment's DSN discipline. The table's
retention stands under GR #1760's open history
question, which this build does not decide — at
one row a minute the table grows 1,440 rows a day.
"""
from __future__ import annotations

import socket
import statistics
from datetime import datetime
from pathlib import Path

#: The sampler's interval: sixty seconds — ample
#: for day-distribution reads, half the serve
#: sampler's row rate (GR #2010 stands at thirty).
SAMPLE_INTERVAL_SECONDS = 60.0

#: This VM's shared CPUs: a fifteen-minute load at
#: the line is a machine fully spoken for.
SATURATION_LOAD = 1.5

#: The crisis band's floor, named from the spot
#: reads: every crisis reading the house holds
#: (9.27, 9.30, 9.40 over fifteen minutes) stood
#: at or over it.
CRISIS_LOAD = 9.0

LOADAVG_PATH = Path("/proc/loadavg")
BOOT_ID_PATH = Path("/proc/sys/kernel/random/boot_id")


def parse_loadavg(text: str) -> tuple[float, float, float]:
    """The three load averages from /proc/loadavg's
    one line; the running/total and last-pid fields
    the line also carries are not the series'."""
    fields = text.split()
    if len(fields) < 3:
        raise ValueError(
            f"the load line carries {len(fields)} fields,"
            " fewer than the three averages")
    return (float(fields[0]), float(fields[1]),
            float(fields[2]))


def read_boot_id(text: str) -> str:
    """The boot identity, in the file's own form:
    one line, its whitespace no part of the stamp."""
    stamp = text.strip()
    if not stamp:
        raise ValueError("the boot identity stands empty")
    return stamp


def host_name() -> str:
    return socket.gethostname()


def standing_workers(db) -> int:
    """The standing workers count: the workers
    table's rows standing open at the moment."""
    row = db.execute(
        "SELECT count(*) FROM workers"
        " WHERE standing = 'open'").fetchone()
    return int(row[0])


def write_sample(db, host: str, boot: str,
                 loads: tuple[float, float, float],
                 workers: int) -> None:
    """One row of the series, committed as its own
    act: a failed sample writes nothing and the
    next cadence stands on its own."""
    db.execute(
        "INSERT INTO host_samples"
        " (host, boot, load1, load5, load15,"
        " workers_standing)"
        " VALUES (%s, %s, %s, %s, %s, %s)",
        (host, boot, loads[0], loads[1], loads[2],
         workers))
    db.commit()


def land_sample(db, host: str, boot: str,
                loads: tuple[float, float, float],
                sampled_at: float) -> dict:
    """One remote host's sample, landed by the serve
    (GR #3040, leg 5): the sampler on the remote host
    carries only its own machine's facts — the boot
    stamp, the three load averages, the moment it
    read them — and the serve lands the row in its
    own transaction, computing ``workers_standing``
    beside the database at the landing, the count
    being the layer's own fact at that moment. The
    row's ``at`` is the sample's own moment, so the
    series keeps the sampling machine's cadence, not
    the landing's.

    The series stands append-only in time order per
    host and boot, and the landing states that form:
    a sample whose moment already stands as a row
    for the same host and boot is a duplicate, and
    one whose moment falls before the newest
    standing row is stale — both land nothing, and
    the answer names which. A retry of a sample
    whose first landing's answer was lost therefore
    lands nothing twice, and a clock set back on the
    sampling machine cannot rewrite the series'
    standing span."""
    from datetime import timezone

    moment = datetime.fromtimestamp(
        float(sampled_at), tz=timezone.utc)
    row = db.execute(
        "SELECT max(at) FROM host_samples"
        " WHERE host = %s AND boot = %s",
        (host, boot)).fetchone()
    newest = row[0] if row else None
    if newest is not None and moment <= newest:
        return {"landed": False,
                "duplicate": moment == newest,
                "stale": moment < newest,
                "workers_standing": None}
    workers = standing_workers(db)
    db.execute(
        "INSERT INTO host_samples"
        " (at, host, boot, load1, load5, load15,"
        " workers_standing)"
        " VALUES (%s, %s, %s, %s, %s, %s, %s)",
        (moment, host, boot, loads[0], loads[1],
         loads[2], workers))
    db.commit()
    return {"landed": True, "duplicate": False,
            "stale": False,
            "workers_standing": workers}


def sample_once(db, host: str | None = None,
                loadavg_path: Path = LOADAVG_PATH,
                boot_id_path: Path = BOOT_ID_PATH) -> dict:
    """One sample, whole: the host's loads and boot
    stamp read from the machine's standing files,
    the standing workers count read from the layer,
    the row written. The paths are the call's to
    name so a specimen stands the same act over its
    own files."""
    loads = parse_loadavg(loadavg_path.read_text())
    boot = read_boot_id(boot_id_path.read_text())
    workers = standing_workers(db)
    write_sample(db, host or host_name(), boot, loads,
                 workers)
    return {"host": host or host_name(), "boot": boot,
            "load1": loads[0], "load5": loads[1],
            "load15": loads[2],
            "workers_standing": workers}


def read_series(db, host: str | None = None) -> list[dict]:
    """The series' rows, oldest first — one host's,
    where the host is named."""
    from .domainread.reads import _dict_rows

    if host:
        return _dict_rows(
            db,
            "SELECT at, host, boot, load1, load5,"
            " load15, workers_standing FROM host_samples"
            " WHERE host = %s ORDER BY at",
            (host,))
    return _dict_rows(
        db,
        "SELECT at, host, boot, load1, load5, load15,"
        " workers_standing FROM host_samples"
        " ORDER BY at")


def _percentile(values: list[float], pct: float) -> float:
    """The nearest-rank percentile: the smallest
    standing value at or over the rank."""
    ordered = sorted(values)
    rank = max(1, -(-len(ordered) * pct // 100))
    return ordered[min(rank, len(ordered)) - 1]


def day_reads(rows: list[dict]) -> list[dict]:
    """The per-working-day read: each row's day is
    its own calendar day at the reading machine,
    and a day's figures price its load15
    distribution against the traffic its own rows
    carry — the median and highest standing
    workers counts of the same span. A day whose
    rows carry more than one boot stamp says so:
    a replacement fell inside it, and its figures
    stand across the seam, named rather than
    smoothed."""
    by_day: dict = {}
    for row in rows:
        at = row["at"]
        if isinstance(at, datetime) and at.tzinfo is not None:
            at = at.astimezone()
        day = at.date() if isinstance(at, datetime) else at
        by_day.setdefault(day, []).append(row)
    reads = []
    for day in sorted(by_day):
        span = by_day[day]
        loads = [float(row["load15"]) for row in span]
        workers = [int(row["workers_standing"])
                   for row in span]
        reads.append({
            "day": day,
            "samples": len(span),
            "boots": len({row["boot"] for row in span}),
            "load15_median": statistics.median(loads),
            "load15_p90": _percentile(loads, 90),
            "over_saturation": (
                sum(1 for value in loads
                    if value > SATURATION_LOAD)
                / len(loads)),
            "over_crisis": (
                sum(1 for value in loads
                    if value >= CRISIS_LOAD)
                / len(loads)),
            "workers_median": statistics.median(workers),
            "workers_max": max(workers),
        })
    return reads
