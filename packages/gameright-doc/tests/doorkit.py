"""Roadmap door-axis tests (#469): the door side of the
adopted door/row triage — door derivation for doc-shaped
items (measured from a closing PR's design-doc files,
predicted from the record's `Row: none — door:<name>`
exception line), the declared row→door join in
design/routes.yaml (a door's `systems:` list, the
`doorless_systems:` decisions, checked like the code-map),
and the `batch` door-batch packet.

The fixtures stand in the settled shapes: routes data as
core's routes reader parses it, the record grammar of
test_roadmap_rows_grammar.py, and DD's live exception population —
`Row: none — door:story-scenes` — in miniature.
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))

from roadmapkit import TreeCase, gh_issue
from labelskit import M1
from rowskit import CODEMAP, RowsGh, view






ROUTES = """\
version: 1

doors:
  alpha-guide:
    file: design/alpha-guide.md
    read_when: "working on the alpha system's design"
    systems: [Alpha]
  beta-guide:
    file: design/beta-guide.md
    read_when: "working on the beta system's design"
    systems: [Beta]
  scenes:
    file: design/scenes.md
    read_when: "authored scenes for the moment"
"""


ROUTES_DOORLESS = ROUTES + """
doorless_systems: [Gamma & delta]
"""


DOORS_SOURCE = """\
milestones:
  M1: Core

items:
  - id: door-measured
    title: Door measured
    milestone: M1
    issue: 61
    status: done
  - id: door-predicted
    title: Door predicted
    milestone: M1
    issue: 62
    status: planned
  - id: programme-piece
    title: Programme piece
    milestone: M1
    issue: 63
    status: planned
  - id: row-piece
    title: Row piece
    milestone: M1
    issue: 64
    status: planned
  - id: door-and-row
    title: Door and row
    milestone: M1
    issue: 65
    status: done
  - id: row-beta-piece
    title: Row beta piece
    milestone: M1
    issue: 66
    status: planned
"""


def doors_gh():
    board = [
        gh_issue(61, "CLOSED", [M1], "Door measured"),
        gh_issue(62, "OPEN", [M1], "Door predicted"),
        gh_issue(63, "OPEN", [M1], "Programme"),
        gh_issue(64, "OPEN", [M1], "Row piece"),
        gh_issue(65, "CLOSED", [M1], "Door and row"),
        gh_issue(66, "OPEN", [M1], "Row beta"),
    ]
    views = {
        61: view(state="CLOSED"),
        62: view(body="Row: none — door:scenes"),
        63: view(body="Row: none — programme"),
        64: view(body="Row (predicted): alpha"),
        65: view(state="CLOSED"),
        66: view(body="Row (predicted): beta"),
    }
    prs = [
        {
            "number": 601,
            "files": [{"path": "documentation/design/scenes.md"}],
            "closingIssuesReferences": [{"number": 61}],
        },
        {
            "number": 602,
            "files": [
                {"path": "src/alpha/a.py"},
                {"path": "src/alpha/b.py"},
                {"path": "documentation/design/beta-guide.md"},
            ],
            "closingIssuesReferences": [{"number": 65}],
        },
    ]
    return RowsGh(labelled={M1: board}, views=views, prs=prs, sweep=[])


ROUTES_EXTERNAL = """\
version: 1

doors:
  alpha-guide:
    file: design/alpha-guide.md
    read_when: "working on the alpha system's design"
    systems: [Alpha, Coupled prove]
  beta-guide:
    file: design/beta-guide.md
    read_when: "working on the beta system's design"
    systems: [Beta]

doorless_systems: [Gamma & delta]

external_systems:
  Coupled prove: OtherTree
"""


MISS_SOURCE = """\
milestones:
  M1: Core

items:
  - id: door-miss-piece
    title: Door miss piece
    milestone: M1
    issue: 67
    status: planned
"""
