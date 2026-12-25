"""The "Try it in your game" prompt is canonical — and appears twice.

The prompt a user pastes to their agent lives in two places: the
README's "Try it in your game" section (the front door) and the
head of docs/adopting.md (the guide the prompt points at). The
two copies are one text: the benchmark's setup phase pastes it
verbatim, so a drifted copy would send agents to two different
setups. Both copies sit between the same HTML-comment markers;
this test extracts each marked region and asserts they are
byte-identical.
"""
from __future__ import annotations

import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
START = "<!-- try-it-prompt:start -->"
END = "<!-- try-it-prompt:end -->"


def _marked(text: str) -> str | None:
    if text.count(START) != 1 or text.count(END) != 1:
        return None
    return text.split(START, 1)[1].split(END, 1)[0].strip()


class TryItPromptTests(unittest.TestCase):
    def test_prompt_present_once_in_each_home(self):
        for rel in ("README/try-it-in-your-game.md", "docs/adopting/try-it-in-your-game.md"):
            text = (ROOT / rel).read_text(encoding="utf-8")
            self.assertIsNotNone(
                _marked(text), f"{rel}: the try-it-prompt markers are missing or repeated"
            )

    def test_the_two_copies_are_identical(self):
        readme = _marked((ROOT / "README/try-it-in-your-game.md").read_text(encoding="utf-8"))
        guide = _marked((ROOT / "docs/adopting/try-it-in-your-game.md").read_text(encoding="utf-8"))
        self.assertEqual(readme, guide)

    def test_prompt_points_at_the_adoption_guide(self):
        prompt = _marked((ROOT / "README/try-it-in-your-game.md").read_text(encoding="utf-8"))
        self.assertIn("docs/adopting.md", prompt)
        self.assertIn("pip install --upgrade gameright", prompt)


if __name__ == "__main__":
    unittest.main()
