"""Export: sample rows out of the log, as CSV or JSON."""
from __future__ import annotations

import csv
import io
import json

HEADER = ["pool", "species", "count"]


def to_csv(rows: list[tuple[str, str, int]]) -> str:
    """The survey CSV: a header row, then one row per sample."""
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(HEADER)
    for row in rows:
        writer.writerow(row)
    return buf.getvalue()


def to_json(rows: list[tuple[str, str, int]]) -> str:
    return json.dumps(
        [{"pool": p, "species": s, "count": c} for p, s, c in rows],
        indent=2,
        sort_keys=True,
    )
