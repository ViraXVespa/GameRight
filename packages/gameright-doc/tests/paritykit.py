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
from datetime import date
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(
    0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src")
)

from unittest import mock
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
