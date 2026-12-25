"""`gameright doc roadmap diagnose` (issue #726): the
staleness protocol the retired read-roadmap-staleness skill
carried as prose, performed as machinery — the check under
both judges, each surface's freshness stated on the
sitting judge's own basis, its cause named, its remedy, and
the stored-vs-derived divergence with its sync remedy.
Since #733 a surface behind its source is a regeneration
note, never a failure; the divergence and authored
problems are what fail. Fixtures: a cited source and a
fixture board on the `_gh` seam — no network."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock
import gameright.core.found as found_mod
from gameright.doc.roadmap import board_read as board_read_mod
from gameright.doc.roadmap import build_roadmap


README = "# Demo\n\n<!-- roadmap:begin -->\n<!-- roadmap:end -->\n"


DERIVE_SOURCE = """\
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
    manual: kept by hand
    status: in-progress
"""


def gh_issue(number, state="OPEN", labels=(), title=""):
    return {
        "number": number, "state": state, "title": title,
        "labels": [{"name": name} for name in labels],
    }


class FakeGh:
    """Fixture `gh`: label reads answer per milestone label,
    views per issue number (a missing view answers None)."""

    def __init__(self, labelled=None, views=None):
        self.labelled = labelled or {}
        self.views = views or {}

    def __call__(self, *args):
        if args[:2] == ("api", "graphql"):
            # The composed scoped read (issue #1717) does not
            # answer through this fixture: the standing read
            # serves, as it does whenever the scoped form
            # cannot stand.
            return None
        if args[:2] == ("issue", "list"):
            label = args[args.index("--label") + 1]
            return json.dumps(self.labelled.get(label, []))
        if args[:2] == ("issue", "view"):
            rec = self.views.get(int(args[2]))
            return json.dumps(rec) if rec is not None else None
        raise AssertionError(f"unexpected gh call: {args}")


def derive_gh():
    """DERIVE_SOURCE's board: #11 closed, #12 closed + #13
    open, #14 open — three stored statuses diverge from it."""
    return FakeGh(
        labelled={"milestone:M1": []},
        views={
            11: gh_issue(11, "CLOSED", [], "Landed"),
            12: gh_issue(12, "CLOSED", [], "Half A"),
            13: gh_issue(13, "OPEN", [], "Half B"),
            14: gh_issue(14, "OPEN", [], "Open"),
        },
    )


class DiagnoseCase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.write("design/roadmap.yaml", DERIVE_SOURCE)
        self.write("README.md", README)

    def tearDown(self):
        self._tmp.cleanup()

    def write(self, rel, text):
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text.encode("utf-8"))
        return path

    def roadmap(self, action, **opts):
        return build_roadmap(self.root, action, opts)

    def run_board(self, action, **opts):
        opts.setdefault("repo", "Owner/Repo")
        with mock.patch.object(
            found_mod, "_gh", derive_gh()
        ), mock.patch.object(board_read_mod, "_gh_on_path", lambda: True):
            return self.roadmap(action, **opts)

    def run_offline(self, action, **opts):
        opts.setdefault("repo", "Owner/Repo")
        with mock.patch.object(board_read_mod, "_gh_on_path", lambda: False):
            return self.roadmap(action, **opts)

    def tree_bytes(self):
        return {
            str(p.relative_to(self.root)): p.read_bytes()
            for p in sorted(self.root.rglob("*"))
            if p.is_file()
        }

    def stale_the_doc(self):
        doc_path = self.root / "ROADMAP.md"
        doc_path.write_text(
            doc_path.read_text(encoding="utf-8") + "hand edit\n",
            encoding="utf-8",
        )

    def stored_status(self, item_id):
        from gameright.doc.roadmap import parse_roadmap
        text = (self.root / "design/roadmap.yaml").read_text("utf-8")
        return parse_roadmap(text).item_by_id(item_id).status


# #757: the disagreement report names two classes distinctly —
# the board-moved divergence (a lag, the sync bridge its
# remedy, the diagnosis's one freshness-side failure) and the
# stated divergence (a standing lead on named evidence,
# never a verdict input).
AHEAD_SOURCE = """\
milestones:
  M1: Core

items:
  - id: programme-piece
    title: Programme piece
    milestone: M1
    issue: 21
    ahead: >-
      two of the three batches stand landed; the issue
      closes when the last batch lands
    status: in-progress
  - id: twin-piece
    title: Twin piece
    milestone: M1
    issue: 22
    status: in-progress
"""


DERIVED_ONLY_SOURCE = """\
milestones:
  M1: Core

items:
  - id: programme-piece
    title: Programme piece
    milestone: M1
    issue: 21
    ahead: >-
      two of the three batches stand landed; the issue
      closes when the last batch lands
    status: in-progress
"""


def ahead_gh():
    """AHEAD_SOURCE's board: both issues open — the
    stated item stands ahead on its mark, the unmarked
    twin diverges the board-moved way."""
    return FakeGh(
        labelled={"milestone:M1": []},
        views={
            21: gh_issue(21, "OPEN", [], "Programme"),
            22: gh_issue(22, "OPEN", [], "Twin"),
        },
    )
