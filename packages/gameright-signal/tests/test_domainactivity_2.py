from __future__ import annotations
from domainactivitykit import *  # noqa: F401,F403
import unittest
from datetime import datetime, timedelta, timezone  # noqa: E402
from gameright.signal.commands.activity import (  # noqa: E402
    _aggregate,
    _route_line,
    _span,
    _summary_line,
)

NOW = datetime(2026, 12, 29, 12, 0, tzinfo=timezone.utc)


def _row(route, *, recorded=True, acts=0, last=None, pending=0,
         instance="grok-bot"):
    return {"surface": "grok-bot", "instance": instance,
            "route": route, "recorded": recorded, "acts": acts,
            "last_act": last, "pending": pending}


class ActivityLineShapeTests(unittest.TestCase):
    """The command's line shaping, no server (GR
    #2753): the silence span's units, the unrecorded
    route stated as itself and never as a zero (the
    form stands for any route the view ever marks
    unrecorded — none stands so since GR #2760
    recorded the serve's routes), the aggregate over
    instance rows, and the summary line's figures."""

    def test_span_units(self):
        self.assertEqual(
            _span(NOW - timedelta(seconds=38), NOW), "38s")
        self.assertEqual(
            _span(NOW - timedelta(minutes=41), NOW), "41m")
        self.assertEqual(
            _span(NOW - timedelta(hours=2, minutes=5), NOW),
            "2h 5m")
        self.assertEqual(
            _span(NOW - timedelta(days=3, hours=4), NOW),
            "3d 4h")
        self.assertEqual(_span(None, NOW), "")

    def test_unrecorded_route_line(self):
        line = _route_line(_row("publish", recorded=False), NOW)
        self.assertIn("unrecorded", line)
        self.assertNotIn("0 acts", line)

    def test_recorded_route_lines(self):
        line = _route_line(
            _row("observations", acts=533,
                 last=NOW - timedelta(minutes=41)), NOW)
        self.assertIn("533 acts", line)
        self.assertIn("silent 41m", line)
        line = _route_line(_row("deliveries-written"), NOW)
        self.assertIn("no acts stand", line)
        line = _route_line(
            _row("deliveries-ack", acts=19, pending=2,
                 last=NOW - timedelta(hours=1)), NOW)
        self.assertIn("2 standing undelivered", line)

    def test_aggregate_sums_instances(self):
        rows = [
            _row("observations", acts=3, instance="refactorer",
                 last=NOW - timedelta(hours=2)),
            _row("observations", acts=2, instance="graphpaw",
                 last=NOW - timedelta(minutes=30)),
            _row("observations", acts=1,
                 last=NOW - timedelta(hours=3)),
        ]
        routes = _aggregate(rows)
        self.assertEqual(len(routes), 1)
        self.assertEqual(routes[0]["acts"], 6)
        self.assertEqual(routes[0]["last_act"],
                         NOW - timedelta(minutes=30))

    def test_summary_line(self):
        meta = {"key": "grok-bot", "desk": "Grok Bot",
                "shape": "cloud", "host": None,
                "enrolled_at": None}
        rows = [
            _row("observations", acts=533,
                 last=NOW - timedelta(minutes=25)),
            _row("publish"),
            _row("deliveries-read"),
            _row("deliveries-ack", acts=19,
                 last=NOW - timedelta(hours=5)),
            _row("deliveries-written", acts=0),
            _row("claims-read"),
            _row("state-read"),
        ]
        line = _summary_line(meta, rows, NOW)
        self.assertIn("552 acts over 7 recorded routes", line)
        self.assertIn("0 routes unrecorded", line)
        self.assertIn("(observations)", line)
