"""Roadmap tests: the subset parser, derived milestone state, in-place
edits, render, and check.

The refusal cases assert the source file is byte-for-byte unchanged
afterwards — a roadmap tool that writes on a refused edit corrupts
the single source of truth it exists to protect.
"""

import json
import sys
import tempfile
import unittest
from gameright.core.doclayout import relocate_text, tree_path
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))

from unittest import mock
from gameright.core import found as found_mod
from gameright.doc.roadmap import board_read as board_read_mod
from gameright.doc.roadmap import (
    badge_text,
    build_roadmap,
    milestone_state,
    parse_roadmap,
    readme_block,
    roadmap_doc,
    roadmap_problems,
    Item,
    _Refused,
)






SOURCE = """\
# A comment that must survive edits.
milestones:
  M1: "Core: the foundation"
  M2: Toolsets

items:
  - id: first-piece
    title: First piece
    manual: fixture — no GitHub board
    milestone: M1
    status: done
    want: >-
      A long want that folds
      across two lines.
  - id: second-piece
    title: 'Second piece'
    manual: fixture — no GitHub board
    milestone: M2
    needs: gpu
"""


README = "# Demo\n\n<!-- roadmap:begin -->\n<!-- roadmap:end -->\n"


def item(status):
    return Item(fields={"status": status} if status else {})


class RefusedCase:
    """The parser classes' shared refusal assertion: a source is
    refused with a _Refused whose words name the needle."""

    def assertRefused(self, text, needle):
        with self.assertRaises(_Refused) as caught:
            parse_roadmap(text)
        self.assertIn(needle, str(caught.exception))


class TreeCase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def write(self, rel: str, text: str) -> Path:
        path = tree_path(self.root, rel)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(relocate_text(self.root, text).encode("utf-8"))
        return path

    def roadmap(self, action, **opts):
        return build_roadmap(self.root, action, opts)

    def run_issues(self, gh, **opts):
        opts.setdefault("repo", "Owner/Repo")
        with mock.patch.object(found_mod, "_gh", gh), mock.patch.object(
            board_read_mod, "_gh_on_path", lambda: True
        ):
            return self.roadmap("issues", **opts)

    def run_sync(self, gh, **opts):
        opts.setdefault("repo", "Owner/Repo")
        with mock.patch.object(found_mod, "_gh", gh), mock.patch.object(
            board_read_mod, "_gh_on_path", lambda: True
        ):
            return self.roadmap("sync", **opts)

    def run_render(self, gh, **opts):
        opts.setdefault("repo", "Owner/Repo")
        with mock.patch.object(found_mod, "_gh", gh), mock.patch.object(
            board_read_mod, "_gh_on_path", lambda: True
        ):
            return self.roadmap("render", **opts)

    def source_text(self) -> str:
        return tree_path(self.root, "design/roadmap.yaml").read_text(encoding="utf-8")


def gh_issue(number, state="OPEN", labels=(), title=""):
    return {
        "number": number,
        "state": state,
        "labels": [{"name": name} for name in labels],
        "title": title,
    }


class FakeGh:
    """Fixture `gh`: label reads answer per milestone label, views
    per issue number (a missing view answers None, as a failed gh
    call does). Any other verb raises — the read is read-only."""

    def __init__(self, labelled=None, views=None, fail_lists=False):
        self.labelled = labelled or {}
        self.views = views or {}
        self.fail_lists = fail_lists
        self.calls = []

    def __call__(self, *args):
        self.calls.append(args)
        if args[:2] == ("api", "graphql"):
            # The composed scoped read (issue #1717) does not
            # answer through this fixture: the standing read
            # serves, as it does whenever the scoped form
            # cannot stand.
            return None
        if args[:2] == ("issue", "list"):
            if self.fail_lists:
                return None
            label = args[args.index("--label") + 1]
            return json.dumps(self.labelled.get(label, []))
        if args[:2] == ("issue", "view"):
            rec = self.views.get(int(args[2]))
            return json.dumps(rec) if rec is not None else None
        raise AssertionError(f"unexpected gh call: {args}")


def clean_gh():
    """A GitHub side in full agreement with ISSUES_SOURCE."""
    return FakeGh(
        labelled={
            "milestone:M1": [
                gh_issue(11, "OPEN", ["milestone:M1"], "Claimed"),
                gh_issue(12, "CLOSED", ["milestone:M1"], "Done"),
            ],
            "milestone:M2": [],
        },
        views={13: gh_issue(13, "OPEN", [], "Pen")},
    )


def gql_issue(number, state="OPEN", labels=(), title="", body="",
              comments=(), closers=(), milestone=None):
    return {
        "number": number,
        "state": state,
        "title": title,
        "labels": {
            "pageInfo": {"hasNextPage": False},
            "nodes": [{"name": name} for name in labels],
        },
        "milestone": {"title": milestone} if milestone else None,
        "body": body,
        "comments": {
            "pageInfo": {"hasNextPage": False},
            "nodes": [{"body": text} for text in comments],
        },
        "closedByPullRequestsReferences": {
            "pageInfo": {"hasNextPage": False},
            "nodes": list(closers),
        },
    }


def gql_pr(number, created, files):
    return {
        "number": number,
        "state": "MERGED",
        "createdAt": created,
        "files": {
            "pageInfo": {"hasNextPage": False},
            "nodes": [{"path": path} for path in files],
        },
    }


def composed_payload(**overrides):
    repo = {
        "g0": {
            "pageInfo": {"hasNextPage": False},
            "nodes": [
                gql_issue(11, "OPEN", ["milestone:M1"], "Claimed"),
                gql_issue(12, "CLOSED", ["milestone:M1"], "Done"),
            ],
        },
        "g1": {"pageInfo": {"hasNextPage": False}, "nodes": []},
        "i11": gql_issue(11, "OPEN", ["milestone:M1"], "Claimed"),
        "i12": gql_issue(
            12, "CLOSED", ["milestone:M1"], "Done",
            closers=[gql_pr(50, "2026-01-01T00:00:00Z", ["packages/x.py"])],
        ),
        "i13": gql_issue(13, "OPEN", [], "Pen"),
    }
    repo.update(overrides)
    return {"data": {"repository": repo}}


class ComposedGh:
    """Fixture `gh` for the composed read (issue #1717): the
    one GraphQL request answers with the composed payload;
    when a fallback stands, the standing verbs answer from
    the wrapped FakeGh. Every call is recorded."""

    def __init__(self, payload, standing=None):
        self.payload = payload
        self.standing = standing
        self.calls = []

    def __call__(self, *args):
        self.calls.append(args)
        if args[:2] == ("api", "graphql"):
            return json.dumps(self.payload)
        if self.standing is not None:
            return self.standing(*args)
        raise AssertionError(f"unexpected gh call: {args}")
