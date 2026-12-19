"""The roadmap-currency check (issue #1293): each board's
roadmap read against its live open set, divergences flagged
in the triage flags' form.

The classes are judged from the cured reader's per-item
derivation records (fixtures in roadmap_item_states' output
shape): open work uncited, cited work closed under an item
standing open, and a stored status the board contradicts —
with an item standing ahead on its stated evidence never
flagged. The emission is flagemit's episode discipline: a
flag fires once when its episode opens, stands latched and
silent while it stands, and fires again only after a cycle
finds it cleared and it recurs. The journal half is proven
by appending a firing into a real journal and reading it
back from the journal itself.
"""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal.journal import open_journal  # noqa: E402
from gameright.signal.roadmapcheck import (  # noqa: E402
    FORM_CITED_DONE, FORM_CITED_STALE, FORM_UNCITED, KIND,
    emit_roadmap_flags, roadmap_flags,
)
from gameright.signal.router import ORCHESTRATOR  # noqa: E402

R = "ViraXVespa/GameRight"
DD = "ViraXVespa/DepthDriver"
NOW = 1_800_000_000.0
DESKS = {R: "GameRight", DD: "DepthDriver HQ"}


def record(item, stored, board, citations, ahead=False, title=""):
    return {
        "id": item, "title": title or f"Item {item}", "group": "M1",
        "stored": stored, "board": board, "ahead": ahead,
        "carried": stored if (board is None or ahead) else board,
        "citations": list(citations),
    }


def forms(flags):
    return sorted(f.form for f in flags)


class DivergenceTests(unittest.TestCase):
    def test_open_work_uncited(self):
        items = [record("alpha", "planned", "planned", [10])]
        flags = roadmap_flags(R, items, {10: "Cited", 11: "Uncited"})
        self.assertEqual(forms(flags), [FORM_UNCITED])
        self.assertEqual(flags[0].issue, 11)
        self.assertEqual(flags[0].title, "Uncited")

    def test_cited_done(self):
        items = [record("alpha", "planned", "done", [10])]
        flags = roadmap_flags(R, items, {})
        self.assertEqual(forms(flags), [FORM_CITED_DONE])
        self.assertEqual(flags[0].item, "alpha")
        self.assertEqual(flags[0].stored, "planned")
        self.assertEqual(flags[0].derived, "done")
        self.assertEqual(flags[0].citations, (10,))

    def test_cited_stale_both_directions(self):
        items = [
            record("beta", "done", "in-progress", [12]),
            record("gamma", "planned", "in-progress", [13]),
        ]
        flags = roadmap_flags(R, items, {})
        self.assertEqual(forms(flags), [FORM_CITED_STALE, FORM_CITED_STALE])
        self.assertEqual({f.item for f in flags}, {"beta", "gamma"})

    def test_ahead_item_is_never_flagged(self):
        items = [record("gamma", "in-progress", "planned", [13], ahead=True)]
        self.assertEqual(roadmap_flags(R, items, {}), [])

    def test_agreeing_item_is_not_flagged(self):
        items = [record("alpha", "in-progress", "in-progress", [10])]
        self.assertEqual(roadmap_flags(R, items, {10: "Open cited"}), [])

    def test_uncited_item_raises_no_cited_class(self):
        items = [record("delta", "planned", None, [])]
        self.assertEqual(roadmap_flags(R, items, {}), [])

    def test_converged_board_flags_nothing(self):
        items = [
            record("alpha", "done", "done", [10]),
            record("beta", "planned", "planned", [11]),
        ]
        open_issues = {11: "Open and cited"}
        self.assertEqual(roadmap_flags(R, items, open_issues), [])


class EmissionTests(unittest.TestCase):
    def flags(self):
        items = [
            record("alpha", "planned", "done", [10]),
            record("beta", "done", "planned", [12]),
        ]
        return roadmap_flags(R, items, {99: "Uncited work"})

    def test_episode_discipline(self):
        flags = self.flags()
        emission, state = emit_roadmap_flags(flags, {}, NOW, DESKS)
        self.assertEqual(len(emission.events), 3)
        self.assertEqual(len(emission.fired), 3)
        self.assertEqual(emission.latched, [])
        # Standing: latched and silent.
        emission2, state = emit_roadmap_flags(flags, state, NOW + 60, DESKS)
        self.assertEqual(emission2.events, [])
        self.assertEqual(len(emission2.latched), 3)
        # Cleared: the episodes close.
        emission3, state = emit_roadmap_flags([], state, NOW + 120, DESKS)
        self.assertEqual(emission3.events, [])
        self.assertEqual(len(emission3.cleared), 3)
        # Recurrence: a new episode fires again.
        emission4, _state = emit_roadmap_flags(flags, state, NOW + 180, DESKS)
        self.assertEqual(len(emission4.events), 3)

    def test_event_and_signal_form(self):
        emission, _ = emit_roadmap_flags(self.flags(), {}, NOW, DESKS)
        by_form = {}
        for event in emission.events:
            by_form[event.refs["flag"]] = event
            self.assertEqual(event.type, KIND)
            self.assertEqual(event.ingress, "reconciler")
            self.assertEqual(event.provenance, "derived")
            self.assertEqual(event.repo, R)
        uncited = by_form[FORM_UNCITED]
        self.assertEqual(uncited.refs["issue"], 99)
        self.assertTrue(uncited.source_key.startswith(
            f"triage-flag:{R}#99:roadmap-uncited:"))
        self.assertTrue(uncited.source_hash)
        done = by_form[FORM_CITED_DONE]
        self.assertEqual(done.refs["item"], "alpha")
        self.assertTrue(done.source_key.startswith(
            f"triage-flag:{R}#item:alpha:roadmap-cited-done:"))
        self.assertTrue(done.source_hash)
        receivers = {s.receiver for s in emission.signals}
        self.assertEqual(receivers, {"GameRight", ORCHESTRATOR})
        for signal in emission.signals:
            self.assertEqual(signal.kind, KIND)

    def test_undesks_board_routes_to_the_orchestrator_alone(self):
        flags = roadmap_flags("ViraXVespa/WhatDwellsBelow",
                               [record("alpha", "planned", "done", [10])], {})
        emission, _ = emit_roadmap_flags(flags, {}, NOW, DESKS)
        receivers = {s.receiver for s in emission.signals}
        self.assertEqual(receivers, {ORCHESTRATOR})
        self.assertEqual(emission.events[0].sub_contact, "")

    def test_firing_stands_in_a_real_journal(self):
        emission, _ = emit_roadmap_flags(self.flags(), {}, NOW, DESKS)
        with tempfile.TemporaryDirectory() as td:
            journal = open_journal(str(Path(td) / "journal.jsonl"))
            for event in emission.events:
                journal.append(event)
            read = journal.read()
            journal.close()
        carried = [ev for _seq, ev in read.events if ev.type == KIND]
        self.assertEqual(len(carried), 3)
        self.assertEqual(
            {ev.refs["flag"] for ev in carried},
            {FORM_UNCITED, FORM_CITED_DONE, FORM_CITED_STALE},
        )
        self.assertEqual(len({ev.source_key for ev in carried}), 3)


if __name__ == "__main__":
    unittest.main()
