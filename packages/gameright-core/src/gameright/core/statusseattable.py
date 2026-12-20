"""The seat-table read: the phase table over the
seat-span store (issue #1480).

Split from ``statusseat`` at the file cap's seam: that
module carries the record — its grammar, its append,
its store resolution — and this one carries the read
the filing's acceptance stands on. ``status
seat-table`` renders the store as one markdown row
per seat with the medians under it: the whole
store's, and the small builds' own against the
1800-second bar the acceptance states, with the
record count standing on the table's face so a
median is never read as a verdict before its
accrual stands. A record the read cannot parse
fails the read and names its file — a table built
over a silent skip would be a fabricated figure —
and a store that does not stand, or stands empty,
refuses in plain words: an empty table is not a
reading.

MCP classification (see ``gameright.core.mcp.ACCESS``):
**read** — it writes nothing.
"""
from __future__ import annotations

from statistics import median

from .statusseatrecord import (
    SPAN_FIELDS,
    STORE_README,
    Refusal,
    SeatRecord,
    _store_path,
    parse_record,
)


def _fmt_seconds(value: float) -> str:
    if float(value).is_integer():
        return str(int(value))
    return f"{value:.1f}"


def seat_table(ctx) -> tuple[str, dict]:
    """Handler for ``gameright status seat-table``."""
    try:
        return _seat_table(ctx)
    except Refusal as refusal:
        ctx.out.line(f"Seat table refused: {refusal.message}")
        return "FAIL", {"state": "refused", "error": refusal.slug}


def _seat_table(ctx) -> tuple[str, dict]:
    store = _store_path(ctx)
    if not store.is_dir():
        raise Refusal(
            "no-store",
            f"no seat-span store stands at {store} — no seat has "
            "recorded a cycle yet, and an empty table is not a reading",
        )
    records: list[SeatRecord] = []
    for path in sorted(store.glob("*.md")):
        if path.name == STORE_README:
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            raise Refusal(
                "malformed-record", f"{path}: the record does not read: {exc}"
            ) from None
        records.append(parse_record(text, str(path)))
    if not records:
        raise Refusal(
            "no-records",
            f"the seat-span store at {store} holds no records — an "
            "empty table is not a reading",
        )
    records.sort(key=lambda record: (record.date, record.seat))
    header = (
        "| seat | date | work | build | setup | survey | build | "
        "prove cheap | prove heavy (local) | ci wait | re-gates | "
        "landing | total |"
    )
    divider = "|" + "---|" * 13
    ctx.out.line(header)
    ctx.out.line(divider)
    for record in records:
        cells = [
            record.seat,
            record.date,
            f"{record.repo}#{record.issue}",
            record.build,
            *(str(record.spans[name]) for name in SPAN_FIELDS[:3]),
            str(record.spans["prove_cheap"]),
            str(record.spans["prove_heavy_local"]),
            str(record.spans["ci_wait"]),
            str(record.regates),
            str(record.spans["landing"]),
            str(record.total),
        ]
        ctx.out.line("| " + " | ".join(cells) + " |")
    totals = [record.total for record in records]
    small = [record.total for record in records if record.build == "small"]
    ctx.out.line("")
    ctx.out.line(
        f"records: {len(records)} — median total "
        f"{_fmt_seconds(median(totals))}s"
    )
    for name in SPAN_FIELDS:
        values = [record.spans[name] for record in records]
        ctx.out.line(
            f"median {name.replace('_', ' ')}: "
            f"{_fmt_seconds(median(values))}s"
        )
    if small:
        ctx.out.line(
            f"small builds: {len(small)} — median total "
            f"{_fmt_seconds(median(small))}s (the acceptance's figure: "
            "at or under 1800s)"
        )
    else:
        ctx.out.line("small builds: none recorded yet")
    ctx.out.line(f"store: {store}")
    fields: dict[str, object] = {
        "state": "read",
        "records": len(records),
        "median_total_s": median(totals),
        "store": str(store),
    }
    if small:
        fields["median_small_total_s"] = median(small)
    return "PASS", fields
