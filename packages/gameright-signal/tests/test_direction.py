"""The direction event (issue #1082): the Author's direction
as a journal event — who she directed, at what, and the
receiving desk's authored summary — denominated in the
envelope, built by one deriver, and recorded through the
publish route into a journal's read-back.

The form's refusals are the denomination's: a direction
naming no directed party, carrying no work reference, or
carrying no authored summary is refused in plain words at
every door, and its summary stands under the viewer line's
own discipline — at most 15 words, authored by the
receiving desk at the act of receiving, never raw chat
text and never extracted by a model.
"""

from __future__ import annotations

import io
import json as _json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.core import cli  # noqa: E402
from gameright.signal.direction import direction_event  # noqa: E402
from gameright.signal.envelope import DIRECTED_TYPE, Event  # noqa: E402

LINE = "Take the rename chain next, ahead of the sweep work"


def _run(argv: list[str], log_root: Path) -> tuple[int, str]:
    stream = io.StringIO()
    code = cli.main(argv, stream=stream, log_root=log_root)
    return code, stream.getvalue()


class DirectionEventTests(unittest.TestCase):
    def build(self, **overrides):
        fields = dict(
            desk="GameRight", refs={"issue_ref": "GameRight#1082"},
            repo="ViraXVespa/GameRight", line=LINE,
            now=1000.0, ingress="gameright",
        )
        fields.update(overrides)
        return direction_event(**fields)

    def test_a_direction_event_carries_its_form(self):
        event = self.build()
        assert event.type == DIRECTED_TYPE
        assert event.sub_contact == "GameRight"
        assert event.worker == ""
        assert event.refs == {"issue_ref": "GameRight#1082"}
        assert event.line == LINE
        assert event.provenance == "reported"
        # The record line is the act's mechanical statement,
        # built from the event's own fields — the authored
        # summary is the line, never the summary's substitute.
        assert event.summary == "The Author directed GameRight at GameRight#1082"
        assert event.source_key == "principal:directed:GameRight:1000.000"
        assert Event.from_dict(event.to_dict()) == event

    def test_a_direction_at_a_worker_names_the_worker(self):
        event = self.build(worker="w-9")
        assert event.worker == "w-9"
        assert event.summary == "The Author directed w-9 at GameRight#1082"

    def test_the_same_direction_recorded_twice_keys_identically(self):
        # The same act, derived twice in the same moment by
        # two doors, is one event: the journal fires it once.
        assert self.build().dedupe_key == self.build().dedupe_key
        assert self.build().event_id == self.build().event_id

    def test_an_authored_summary_is_part_of_the_chained_record(self):
        keys = set(_json.loads(self.build().canonical()))
        assert "line" in keys

    def test_a_direction_naming_no_party_is_refused(self):
        with self.assertRaises(ValueError) as caught:
            self.build(desk="", worker="")
        assert "names who the Author directed" in str(caught.exception)

    def test_a_direction_at_nothing_is_refused(self):
        with self.assertRaises(ValueError) as caught:
            self.build(refs={}, repo="")
        assert "no reference" in str(caught.exception)

    def test_a_direction_without_its_summary_is_refused(self):
        with self.assertRaises(ValueError) as caught:
            self.build(line="")
        assert "never raw chat text" in str(caught.exception)

    def test_a_summary_over_the_line_limit_is_refused_never_trimmed(self):
        sixteen = " ".join(f"word{i}" for i in range(16))
        with self.assertRaises(ValueError):
            self.build(line=sixteen)


if __name__ == "__main__":
    unittest.main()
