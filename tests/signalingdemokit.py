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





class SignalingPageFixture(unittest.TestCase):
    def _page(self) -> str:
        showcase = _load_generator()
        files, problems = showcase.build(ROOT)
        self.assertEqual(problems, [])
        return files["signaling/index.html"]
