"""The host-load series' specimens, no server (GR #2788).

The parse and the per-day derivation are judged on
planted rows; the write is judged on a recording
fake — no store stands for either. The PG-backed
proof of the table and the sampler over a real
server stands in test_hostsamples_2.
"""
from __future__ import annotations

import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(
    0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal import domainschema, hostsamples  # noqa: E402


class _RecordingDb:
    def __init__(self, workers=0):
        self.inserts = []
        self.commits = 0
        self._workers = workers

    def execute(self, sql, params=()):
        if sql.startswith("SELECT count(*)"):
            return _CountCursor(self._workers)
        self.inserts.append((sql, params))
        return None

    def commit(self):
        self.commits += 1


class _CountCursor:
    def __init__(self, count):
        self._count = count

    def fetchone(self):
        return (self._count,)


def _row(day, load15, workers=3, boot="boot-a", hour=12):
    return {
        "at": datetime(2026, 12, day, hour, tzinfo=timezone.utc),
        "host": "vm", "boot": boot,
        "load1": load15, "load5": load15, "load15": load15,
        "workers_standing": workers,
    }


class ParseTests(unittest.TestCase):
    def test_the_load_line_parses_its_three_averages(self):
        self.assertEqual(
            hostsamples.parse_loadavg(
                "9.40 8.09 5.12 2/417 12345\n"),
            (9.40, 8.09, 5.12))

    def test_a_short_load_line_refuses(self):
        with self.assertRaises(ValueError):
            hostsamples.parse_loadavg("1.0 2.0\n")

    def test_the_boot_stamp_is_the_file_line_stripped(self):
        self.assertEqual(
            hostsamples.read_boot_id("  abc-123 \n"), "abc-123")
        with self.assertRaises(ValueError):
            hostsamples.read_boot_id("\n")


class DayReadTests(unittest.TestCase):
    def test_a_day_prices_its_load_against_its_traffic(self):
        rows = [_row(20, 1.0, workers=2),
                _row(20, 2.0, workers=4),
                _row(20, 10.0, workers=6),
                _row(20, 0.5, workers=4)]
        (read,) = hostsamples.day_reads(rows)
        self.assertEqual(read["samples"], 4)
        self.assertEqual(read["load15_median"], 1.5)
        self.assertEqual(read["load15_p90"], 10.0)
        self.assertEqual(read["over_saturation"], 0.5)
        self.assertEqual(read["over_crisis"], 0.25)
        self.assertEqual(read["workers_median"], 4)
        self.assertEqual(read["workers_max"], 6)
        self.assertEqual(read["boots"], 1)

    def test_a_replacement_inside_a_day_stands_named(self):
        rows = [_row(20, 1.0, boot="boot-a"),
                _row(20, 1.0, boot="boot-b")]
        (read,) = hostsamples.day_reads(rows)
        self.assertEqual(read["boots"], 2)

    def test_days_stand_in_order(self):
        rows = [_row(21, 1.0), _row(20, 1.0)]
        reads = hostsamples.day_reads(rows)
        self.assertEqual(
            [str(read["day"]) for read in reads],
            ["2026-12-20", "2026-12-21"])


class WriteTests(unittest.TestCase):
    def test_a_sample_writes_its_row_and_commits(self):
        db = _RecordingDb(workers=5)
        hostsamples.write_sample(
            db, "vm", "boot-a", (1.0, 2.0, 3.0), 5)
        self.assertEqual(len(db.inserts), 1)
        sql, params = db.inserts[0]
        self.assertIn("INSERT INTO host_samples", sql)
        self.assertEqual(
            params, ("vm", "boot-a", 1.0, 2.0, 3.0, 5))
        self.assertEqual(db.commits, 1)

    def test_sample_once_reads_the_machine_files(self):
        import tempfile

        db = _RecordingDb(workers=7)
        with tempfile.TemporaryDirectory() as folder:
            load = Path(folder) / "loadavg"
            boot = Path(folder) / "boot_id"
            load.write_text("4.0 3.0 2.0 1/100 999\n")
            boot.write_text("boot-x\n")
            sample = hostsamples.sample_once(
                db, host="vm", loadavg_path=load,
                boot_id_path=boot)
        self.assertEqual(sample["boot"], "boot-x")
        self.assertEqual(sample["load15"], 2.0)
        self.assertEqual(sample["workers_standing"], 7)


class SchemaSpecTests(unittest.TestCase):
    def test_the_table_stands_in_the_schema_untwinned(self):
        by_name = {spec["name"]: spec
                   for spec in domainschema.TABLES}
        self.assertIn("host_samples", by_name)
        spec = by_name["host_samples"]
        self.assertFalse(spec["twin"])
        columns = {name for name, _ in spec["columns"]}
        self.assertEqual(
            columns,
            {"id", "at", "host", "boot", "load1", "load5",
             "load15", "workers_standing"})

    def test_the_series_read_is_indexed_by_host_and_moment(self):
        whole = "\n".join(domainschema.SCHEMA_STATEMENTS)
        self.assertIn(
            "CREATE INDEX IF NOT EXISTS host_samples_host_at"
            " ON host_samples(host, at)", whole)


if __name__ == "__main__":
    unittest.main()
