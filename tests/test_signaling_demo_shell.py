"""The signaling demo suite (its notes stand in tests/signalingdemonotes_a.py and tests/signalingdemonotes_b.py)."""
from __future__ import annotations

import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _load_generator():
    spec = importlib.util.spec_from_file_location(
        "showcase", ROOT / "tools" / "showcase.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class SignalingShellTests(unittest.TestCase):
    def test_page_is_generated_and_no_feed_is(self):
        showcase = _load_generator()
        files, problems = showcase.build(ROOT)
        self.assertEqual(problems, [])
        self.assertIn("signaling/index.html", files)
        self.assertNotIn(
            "signaling/movements.json",
            files,
            "the generator renders no export feed for the demo — "
            "the board's data path is the live journal",
        )

    def test_demo_generation_is_deterministic(self):
        showcase = _load_generator()
        first, problems = showcase.build(ROOT)
        self.assertEqual(problems, [])
        second, problems = showcase.build(ROOT)
        self.assertEqual(problems, [])
        self.assertEqual(
            first["signaling/index.html"], second["signaling/index.html"]
        )

    def test_the_envelope_contract_stands_stated(self):
        showcase = _load_generator()
        self.assertEqual(
            showcase.ENVELOPE_FIELDS,
            (
                "event_id",
                "type",
                "occurred_at",
                "observed_at",
                "provenance",
                "ingress",
                "sub_contact",
                "worker",
                "repo",
                "refs",
                "summary",
                "source_hash",
                "line",
                "line_source",
                "label",
                "phase",
                "door",
            ),
        )
