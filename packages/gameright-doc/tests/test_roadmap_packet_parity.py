"""The pin between the two roadmap readers (#264).

gameright-core's status packet carries a MIRRORED summary
reader for design/roadmap.yaml: core stays stdlib-only and must
not import the doc toolset, so the counting — and, since #260,
the derivation of a cited item's state from its issues' live
states — is implemented twice. A mirror that is only asserted
in prose drifts; this suite is the mechanism instead. It runs
shared roadmap fixtures through BOTH readers over the same
board and asserts the same derived verdicts: the headline
counts, the holding-pen split, the stretch counts and phase,
the list of items whose derived state differs from the
stored fallback, and the list of stated items standing ahead
of the board on their `ahead:` evidence (#757). The readers'
accepted field sets are pinned here too (#1276): the packet's
mirror of the schema's item, group and top-level field sets
must equal the schema's own, so a field the schema gains
fails this suite loudly instead of silently taking a packet
read down, as `ahead` did.

The doc side is driven through the module's own `_derive` (the
pass list/show/render/check stand on), with the gh seam faked
the way the drift read's tests fake it. The packet side is
`gameright.core.statuspacket.roadmap_summary` fed the same
board as an issue-state map — exactly what the packet's own
issue read hands it in a github-mode run.

Citation collection is part of the pin: the `issue:` field plus
the "also cites #N" clauses in an item's `title`/`want` prose,
consumed with the strict list rule (numbers joined by commas,
"and" or "&"; a #N after other prose words is a mention, not a
citation) — DepthDriver's recorded convention, #268. Doc's
collection grows the prose shape under #268; until that lands,
the also-cites fixtures below pin the packet against the
equivalent `issue:`-field source through doc's reader, which
is the same invariant one step removed — when #268 lands,
those fixtures' doc side can drive the prose sources directly.
"""
import json
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(
    0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src")
)

from gameright.core import found, statuspacket
from gameright.core.statuspacket import roadmap_summary
from gameright.doc import roadmap as roadmap_mod
from gameright.doc.roadmap import board_read as board_read_mod
from gameright.doc.roadmap import parse_roadmap

TODAY = date(2026, 1, 16)


def gh_issue(number, state="OPEN", labels=(), title=""):
    return {
        "number": number,
        "state": state,
        "labels": [{"name": name} for name in labels],
        "title": title,
    }


class FakeGh:
    """Fixture `gh` for the doc derivation: label reads answer
    empty (no labelled universe), views answer per issue number
    from the board — a number outside the board answers None,
    as a failed gh call does. Any other verb raises."""

    def __init__(self, board):
        self.views = {
            num: gh_issue(num, state) for num, state in board.items()
        }

    def __call__(self, *args):
        if args[:2] == ("api", "graphql"):
            # The composed scoped read (issue #1717) does not
            # answer through this fixture: the standing read
            # serves, as it does whenever the scoped form
            # cannot stand.
            return None
        if args[:2] == ("issue", "list"):
            return json.dumps([])
        if args[:2] == ("issue", "view"):
            rec = self.views.get(int(args[2]))
            return json.dumps(rec) if rec is not None else None
        raise AssertionError(f"unexpected gh call: {args}")


def doc_verdict(source, board):
    """(counts, live, changed, ahead) from doc's own derivation
    pass over ``source`` against ``board`` ({number: state}):
    the derived counts, whether the derivation ran live, the
    items whose derived state differs from the stored fallback,
    and the stated items standing ahead of the board on their
    `ahead:` evidence (#757)."""
    rm = parse_roadmap(source)
    with tempfile.TemporaryDirectory() as tmp, mock.patch.object(
        found, "_gh", FakeGh(board)
    ), mock.patch.object(board_read_mod, "_gh_on_path", lambda: True):
        d = roadmap_mod._derive(Path(tmp), rm, {"repo": "Owner/Repo"})
    eff = d.rm
    done, total = roadmap_mod._counts(eff.counted_items())
    pen_unfinished, pen_done = roadmap_mod._pen_split(eff)
    stretch = eff.stretch_items()
    counts = {
        "done": done,
        "total": total,
        "holding_pen": {
            "items": pen_unfinished + pen_done,
            "done": pen_done,
        },
        "stretch": {
            "items": len(stretch),
            "done": sum(1 for it in stretch if it.status == "done"),
            "phase": eff.stretch_phase(),
        },
    }
    return counts, d.live, d.changed, [iid for iid, _board in d.derived]


def packet_verdict(source, board):
    """(counts, derivation) from the packet's mirrored reader
    over the same source and board."""
    section, problem = roadmap_summary(source, TODAY, dict(board))
    assert problem == "", problem
    assert section is not None
    counts = {
        key: section[key]
        for key in ("done", "total", "holding_pen", "stretch")
    }
    return counts, section.get("derivation")


MILESTONE_SOURCE = """\
milestones:
  M1: Core

items:
  - id: landed-piece
    title: Landed piece
    milestone: M1
    issue: 11
    status: planned
  - id: half-piece
    title: Half piece
    milestone: M1
    issue: 12, 13
    status: planned
  - id: open-piece
    title: Open piece
    milestone: M1
    issue: 14
    status: done
  - id: hand-piece
    title: Hand piece
    milestone: M1
    manual: kept by hand — this fixture's board does not track it
    status: in-progress
  - id: pen-piece
    title: Pen piece
    issue: 15
    status: planned
"""

MILESTONE_BOARD = {
    11: "CLOSED", 12: "CLOSED", 13: "OPEN", 14: "OPEN", 15: "CLOSED",
}

PILLAR_SOURCE = """\
mode: pillars

pillars:
  P1: The harness
  P2:
    title: Reach and discovery
    stretch: true

items:
  - id: core-piece
    title: Core piece
    pillar: P1
    issue: 21
    status: planned
  - id: hand-piece
    title: Hand piece
    pillar: P1
    manual: kept by hand — no board tracks it
    status: done
  - id: extra-piece
    title: Extra piece
    pillar: P2
    issue: 22
    status: planned
  - id: pen-piece
    title: Pen piece
    issue: 23
    status: done
"""

PILLAR_BOARD = {21: "CLOSED", 22: "OPEN", 23: "OPEN"}

ALSO_CITES_SOURCE = """\
milestones:
  M1: Core

items:
  - id: rel-piece
    title: Relation piece
    milestone: M1
    issue: 41
    status: done
    want: >-
      Issue #41; also cites #42 and #43
  - id: plain-piece
    title: Plain piece
    milestone: M1
    issue: 44
    status: planned
"""

FIELD_SOURCE = """\
milestones:
  M1: Core

items:
  - id: rel-piece
    title: Relation piece
    milestone: M1
    issue: 41, 42, 43
    status: done
  - id: plain-piece
    title: Plain piece
    milestone: M1
    issue: 44
    status: planned
"""

ALSO_BOARD = {41: "CLOSED", 42: "CLOSED", 43: "OPEN", 44: "CLOSED"}

STRICT_PROSE_SOURCE = """\
milestones:
  M1: Core

items:
  - id: rel-piece
    title: Relation piece
    milestone: M1
    issue: 41
    status: planned
    want: >-
      Issue #41; also cites #42, the related #43 work
"""

STRICT_FIELD_SOURCE = """\
milestones:
  M1: Core

items:
  - id: rel-piece
    title: Relation piece
    milestone: M1
    issue: 41, 42
    status: planned
"""

STRICT_BOARD = {41: "CLOSED", 42: "CLOSED", 43: "OPEN"}

AHEAD_SOURCE = """\
milestones:
  M1: Core

items:
  - id: lead-piece
    title: Lead piece
    milestone: M1
    issue: 71
    status: in-progress
    ahead: the programme is mid-flight; its issue closes at the end
  - id: landed-piece
    title: Landed piece
    milestone: M1
    issue: 72
    status: planned
"""

AHEAD_BOARD = {71: "OPEN", 72: "CLOSED"}

AHEAD_DONE_SOURCE = """\
milestones:
  M1: Core

items:
  - id: claimed-piece
    title: Claimed piece
    milestone: M1
    issue: 73
    status: done
    ahead: the work feels finished at this desk
"""

AHEAD_DONE_BOARD = {73: "OPEN"}


class ParityTests(unittest.TestCase):
    def assert_parity(self, source, board):
        doc_counts, live, changed, ahead = doc_verdict(source, board)
        packet_counts, derivation = packet_verdict(source, board)
        self.assertEqual(packet_counts, doc_counts)
        self.assertTrue(live)
        self.assertIsNotNone(derivation)
        self.assertEqual(derivation["state"], "live")
        self.assertEqual(derivation["changed"], changed)
        self.assertEqual(derivation.get("ahead", []), ahead)
        return doc_counts

    def test_field_sets_agree_with_the_schema(self):
        # #1276: the packet reader's accepted field sets mirror
        # the schema's own sets in gameright.doc.roadmap. A
        # field the schema gains must fail here, loudly —
        # `ahead` once refused the packet's whole read instead,
        # and the packet fell back to a carried figure, unread.
        self.assertEqual(
            set(roadmap_mod.ITEM_KEYS), statuspacket._ROADMAP_ITEM_KEYS
        )
        group_keys = set()
        for keys in roadmap_mod.GROUP_KEYS.values():
            group_keys.update(keys)
        self.assertEqual(group_keys, statuspacket._ROADMAP_GROUP_KEYS)
        self.assertEqual(
            set(roadmap_mod.SCALAR_TOP_KEYS),
            set(statuspacket._ROADMAP_SCALARS),
        )
        self.assertEqual(
            set(roadmap_mod.SECTION_TOP_KEYS),
            set(statuspacket._ROADMAP_SECTIONS),
        )

    def test_ahead_fixture_agrees(self):
        # #757 through both readers: lead-piece's stored
        # in-progress stands ahead of the board's planned on
        # its stated evidence — both readers count it at the
        # stored state and name it ahead, not changed.
        counts = self.assert_parity(AHEAD_SOURCE, AHEAD_BOARD)
        self.assertEqual(counts["done"], 1)
        self.assertEqual(counts["total"], 2)

    def test_ahead_never_settles_a_stored_done(self):
        # Done is the board's word alone (#757): claimed-piece's
        # stored done over its open issue is honored by neither
        # reader — it derives to planned and stands in changed.
        counts = self.assert_parity(AHEAD_DONE_SOURCE, AHEAD_DONE_BOARD)
        self.assertEqual(counts["done"], 0)
        self.assertEqual(counts["total"], 1)

    def test_milestone_fixture_agrees(self):
        counts = self.assert_parity(MILESTONE_SOURCE, MILESTONE_BOARD)
        self.assertEqual(counts["done"], 1)
        self.assertEqual(counts["total"], 4)
        self.assertEqual(counts["holding_pen"], {"items": 1, "done": 1})

    def test_pillar_fixture_agrees_including_the_stretch_phase(self):
        # Derivation flips this one: stored, core-piece is
        # planned, so the stretch phase has not begun and the
        # counts cover the plan alone (1 of 2). Derived, the
        # plan is done, stretch joins, and both readers must
        # land on 2 of 3 with the phase on.
        counts = self.assert_parity(PILLAR_SOURCE, PILLAR_BOARD)
        self.assertEqual(counts["done"], 2)
        self.assertEqual(counts["total"], 3)
        self.assertEqual(
            counts["stretch"], {"items": 1, "done": 0, "phase": True}
        )
        self.assertEqual(counts["holding_pen"], {"items": 1, "done": 0})

    def test_degradation_agrees(self):
        # #14 never answers: doc's derivation reports not-live
        # and the packet names source-state — and both fall back
        # to the same stored counts.
        board = dict(MILESTONE_BOARD)
        del board[14]
        doc_counts, live, _changed, _ahead = doc_verdict(
            MILESTONE_SOURCE, board
        )
        packet_counts, derivation = packet_verdict(
            MILESTONE_SOURCE, board
        )
        self.assertFalse(live)
        self.assertEqual(packet_counts, doc_counts)
        self.assertIsNotNone(derivation)
        self.assertEqual(derivation["state"], "source-state")
        self.assertIn("open-piece", derivation["reason"])

    def test_also_cites_source_derives_like_the_field_source(self):
        # The invariant of #268, one step removed until doc's
        # collection reads prose: the packet must derive the
        # also-cites source exactly as it derives the same
        # citations carried in the `issue:` field — and doc's
        # reader, driven on the field source, must agree with
        # both. Primary #41 closed + also-cited #43 open makes
        # rel-piece NOT done in every reading.
        field_counts, field_derivation = packet_verdict(
            FIELD_SOURCE, ALSO_BOARD
        )
        prose_counts, prose_derivation = packet_verdict(
            ALSO_CITES_SOURCE, ALSO_BOARD
        )
        self.assertEqual(prose_counts, field_counts)
        self.assertEqual(prose_derivation, field_derivation)
        self.assertEqual(prose_counts["done"], 1)  # plain-piece only
        self.assertEqual(prose_counts["total"], 2)
        doc_counts, live, changed, _ahead = doc_verdict(
            FIELD_SOURCE, ALSO_BOARD
        )
        self.assertTrue(live)
        self.assertEqual(doc_counts, prose_counts)
        self.assertEqual(changed, prose_derivation["changed"])

    def test_strict_consumption_agrees(self):
        # The consumer's strictness is part of the shared shape
        # (#268): after "also cites", only a #N list joined by
        # commas, "and" or "&" is consumed — the #43 later in
        # the prose is a mention. The prose source must derive
        # exactly like the field source naming the consumed set
        # (41, 42): done, even though the mentioned #43 is open
        # and unread by either reader.
        field_counts = self.assert_parity(
            STRICT_FIELD_SOURCE, STRICT_BOARD
        )
        self.assertEqual(field_counts["done"], 1)
        prose_counts, prose_derivation = packet_verdict(
            STRICT_PROSE_SOURCE, STRICT_BOARD
        )
        self.assertEqual(prose_counts, field_counts)
        self.assertEqual(
            prose_derivation, {"state": "live", "changed": ["rel-piece"]}
        )


if __name__ == "__main__":
    unittest.main()
