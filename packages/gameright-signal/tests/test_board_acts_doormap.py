"""``GhBoardActs.door_map`` tests (GR #3064): the board's
carried map reads the database form first where a design
database stands for the repo, and the GitHub transport
where none stands — the same combination rule the packet's
axis follows, so the reconciler judges against the same
map copy the packet derives from.
"""

from __future__ import annotations
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.core import statusdoors  # noqa: E402
from gameright.signal.sources_live import board_acts  # noqa: E402

REPO = "ViraXVespa/GameRight"


class DoorMapReadTests(unittest.TestCase):
    def test_the_database_form_is_read_first(self):
        sentinel = object()
        github = mock.Mock(
            return_value=(None, None, "github must not answer")
        )
        acts = board_acts.GhBoardActs()
        with mock.patch.object(
            statusdoors,
            "read_map_database",
            return_value=(sentinel, {"source": "database"}, ""),
        ), mock.patch.object(statusdoors, "read_map_github", github):
            self.assertIs(acts.door_map(REPO), sentinel)
        github.assert_not_called()
        self.assertEqual(acts.map_notes, {})

    def test_the_github_transport_answers_where_no_database_stands(self):
        sentinel = object()
        acts = board_acts.GhBoardActs()
        with mock.patch.object(
            statusdoors,
            "read_map_database",
            return_value=(None, None, "no database stands"),
        ), mock.patch.object(
            statusdoors,
            "read_map_github",
            return_value=(sentinel, {"source": "github"}, ""),
        ) as github:
            self.assertIs(acts.door_map(REPO), sentinel)
        github.assert_called_once_with(REPO)

    def test_a_failed_read_stands_its_note_on_map_notes(self):
        acts = board_acts.GhBoardActs()
        with mock.patch.object(
            statusdoors,
            "read_map_database",
            return_value=(None, None, "no database stands"),
        ), mock.patch.object(
            statusdoors,
            "read_map_github",
            return_value=(None, None, "the map was not read"),
        ):
            self.assertIsNone(acts.door_map(REPO))
        self.assertEqual(acts.map_notes[REPO], "the map was not read")


if __name__ == "__main__":
    unittest.main()
