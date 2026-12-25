"""The page's drawn census against the component registry
(GR #1560) and the six routing specimens (GR #1561).

The page's TRIGGERS table is the drawn set. Every name in
the registry's seed is a row there, under a label that is
not the raw key. The six specimens no longer name a chain
that has landed as something else.
"""

from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal.typedstore import COMPONENT_SEED  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
PAGE = (
    ROOT / "tools" / "showcase_gen" / "templates"
    / "signaling_body.txt"
)


def _field(chunk: str, name: str) -> str:
    found = re.search(rf'{name}:\s*"([^"]*)"', chunk)
    return found.group(1) if found else ""


def _rows(text: str) -> list[dict]:
    start = text.index("const TRIGGERS = [")
    end = text.index("\n];", start)
    body = text[start:end]
    rows = []
    for chunk in re.split(r"\n  \{", body)[1:]:
        rows.append({
            "key": _field(chunk, "key"),
            "name": _field(chunk, "name"),
            "flow": _field(chunk, "flow"),
            "route": _field(chunk, "route"),
            "routing": _field(chunk, "routing"),
        })
    return rows


class PageCensusTests(unittest.TestCase):
    def setUp(self):
        self.text = PAGE.read_text(encoding="utf-8")
        self.rows = _rows(self.text)
        self.by_key = {}
        for row in self.rows:
            self.by_key.setdefault(row["key"], row)

    def test_every_standing_component_is_drawn_and_labelled(self):
        drawn = set(self.by_key)
        missing = [
            name for name, _kind, _detail in COMPONENT_SEED
            if name not in drawn
        ]
        self.assertEqual(missing, [])
        for name, _kind, _detail in COMPONENT_SEED:
            label = self.by_key[name]["name"]
            self.assertTrue(label)
            self.assertNotEqual(label, name)

    def test_the_six_specimens_name_the_landed_chain(self):
        webhooks = [
            row for row in self.rows if row["key"] == "webhook"]
        self.assertEqual(len(webhooks), 3)
        for row in webhooks:
            self.assertNotIn("being built", row["routing"])
            self.assertIn("board-event router", row["routing"])
            self.assertEqual(row["flow"], "router-listen")
        self.assertNotIn("still being built", self.text)
        runner = self.by_key["staffing-runner"]
        self.assertNotIn("no consumer", runner["routing"])
        self.assertEqual(runner["flow"], "staffing-evaluation")
        for key in ("runtime-poller", "script-reader",
                    "queue-poller", "board-reconciler"):
            self.assertEqual(self.by_key[key]["flow"], "journal")
        self.assertNotIn("HQ", self.by_key["queue-poller"]["routing"])
        self.assertIn(
            "DepthDriver", self.by_key["queue-poller"]["routing"])
        self.assertEqual(
            self.by_key["staffing-listener"]["flow"], "self")
        self.assertIn(
            "in-process",
            self.by_key["staffing-listener"]["routing"])
        joined = " ".join(row["routing"] for row in self.rows)
        self.assertNotIn("being built", joined)
        self.assertNotIn("no consumer carries it onward", joined)


if __name__ == "__main__":
    unittest.main()
