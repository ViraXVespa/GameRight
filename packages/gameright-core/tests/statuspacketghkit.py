import base64
import json
import re
import subprocess
import sys
import tempfile
from gameright.core.doclayout import tree_path
from datetime import datetime, timezone
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from unittest import mock
from gameright.core import definitions, found, mcp, statuspacket, statustool
from statuspacketkit import *  # noqa: F401,F403
from gameright.core.statuspacket import (
    build_packet, roadmap_item_states, roadmap_summary,
)


GITHUB_ROADMAP_SOURCE = """\
milestones:
  M1: Core

items:
  - id: a
    title: A
    milestone: M1
    status: done
  - id: b
    title: B
    milestone: M1
    status: done
  - id: c
    title: C
    milestone: M1
    status: planned
"""


BLOB_SHA = "1a8e1eddb5137ffb4aaf0c8d5918e7e929dc82c1"


class FakeGhApi(FakeGh):
    """FakeGh plus the `gh api` calls the github roadmap read
    makes: answers per URL path from ``api`` (already-decoded JSON
    values); a path outside the map answers None, as a failed gh
    call does."""

    def __init__(self, *args, api=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.api = api or {}

    def __call__(self, *args):
        if args[0] != "api":
            return super().__call__(*args)
        self.calls.append(args)
        if args[1] not in self.api:
            return None
        return json.dumps(self.api[args[1]])


def github_api(text=GITHUB_ROADMAP_SOURCE, repo="acme/widgets"):
    """The api fixture map for one repo whose default branch
    carries ``text`` as its design/roadmap.yaml. The design
    listing answers with the roadmap alone, as a repo with
    no other design files does — the door axis's absence
    proof (issue #1228) reads it, as the roadmap read's own
    absence proof does."""
    raw = text.encode("utf-8")
    return {
        f"repos/{repo}": {"default_branch": "main"},
        f"repos/{repo}/contents/design/roadmap.yaml": {
            "sha": BLOB_SHA,
            "size": len(raw),
            "content": base64.b64encode(raw).decode("ascii"),
        },
        f"repos/{repo}/contents/design": [{"name": "roadmap.yaml"}],
    }


def github_gh(api=None):
    return FakeGhApi(
        issues={"acme/widgets": WIDGET_ISSUES, "acme/gadgets": []},
        prs={"acme/widgets": WIDGET_PRS, "acme/gadgets": []},
        api=github_api() if api is None else api,
    )


class WindowedGhApi(FakeGhApi):
    """FakeGhApi with a real list window: a `gh ... list` call
    answers only the newest ``--limit`` records, exactly as the
    real CLI does — the shape issue #876's silent truncation
    wore. ``limits`` records the window each list call was made
    with, per verb."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.limits = {}

    def __call__(self, *args):
        if args[0] not in ("issue", "pr"):
            return super().__call__(*args)
        self.calls.append(args)
        verb = args[0]
        repo = args[args.index("--repo") + 1]
        if (verb, repo) in self.fail:
            return None
        limit = int(args[args.index("--limit") + 1])
        self.limits.setdefault(verb, []).append(limit)
        data = (self.issues if verb == "issue" else self.prs).get(repo, [])
        newest = sorted(data, key=lambda r: r["number"], reverse=True)
        return json.dumps(newest[:limit])


class EndlessGh(FakeGh):
    """A gh whose list reads always fill the window exactly,
    however wide it grows — the read can never prove itself
    whole."""

    def __call__(self, *args):
        if args[0] not in ("issue", "pr"):
            return super().__call__(*args)
        self.calls.append(args)
        limit = int(args[args.index("--limit") + 1])
        return json.dumps([issue(n) for n in range(1, limit + 1)])


DERIVE_BOARD_ISSUES = [
    issue(11, state="CLOSED", closed="2026-01-11T00:00:00Z"),
    issue(12, state="CLOSED", closed="2026-01-12T00:00:00Z"),
    issue(13),
    issue(14),
    issue(15, state="CLOSED", closed="2026-01-13T00:00:00Z"),
]


def derive_gh(issues=DERIVE_BOARD_ISSUES, text=DERIVE_ROADMAP_SOURCE):
    """A github-mode gh whose roadmap source cites the issues
    its issue read answers — the packet's two GitHub reads
    standing over one board, as in a real run."""
    return FakeGhApi(
        issues={"acme/widgets": issues},
        prs={"acme/widgets": []},
        api=github_api(text),
    )


WINDOW_ROADMAP_SOURCE = """\
milestones:
  M1: Core

items:
  - id: old-piece
    title: Old piece
    milestone: M1
    issue: 3
    status: planned
  - id: new-piece
    title: New piece
    milestone: M1
    issue: 1005
    status: planned
"""


LATER_ISO = "2026-01-17T12:00:00Z"


THIRD = datetime(2026, 1, 18, 12, 0, 0, tzinfo=timezone.utc)


THIRD_ISO = "2026-01-18T12:00:00Z"


class StampGh(FakeGhApi):
    """FakeGhApi plus the run stamp's probe answers (issue
    #875): the repository read carries the open count the
    probe checks (open issues and PRs together, the REST
    figure), the ``since`` activity read answers the records
    the test says were touched since the stamp (``activity``,
    empty by default), and the GraphQL citation read answers
    each cited issue's state from ``graphql_states`` — a
    number absent from the map answers null, an issue GitHub
    no longer has."""

    def __init__(self, *args, activity=None, graphql_states=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.activity = activity if activity is not None else []
        self.graphql_states = graphql_states or {}

    def __call__(self, *args):
        if args[0] == "api" and len(args) > 1:
            path = args[1]
            if path == "graphql":
                self.calls.append(args)
                query = next(a for a in args if a.startswith("query="))
                numbers = [
                    int(n)
                    for n in re.findall(r"issue\(number: (\d+)\)", query)
                ]
                repository = {}
                for k, number in enumerate(numbers):
                    state = self.graphql_states.get(number)
                    repository[f"c{k}"] = (
                        None if state is None else {"state": state}
                    )
                return json.dumps({"data": {"repository": repository}})
            if "/issues?since=" in path:
                self.calls.append(args)
                return json.dumps(self.activity)
            base = self.api.get(path)
            if isinstance(base, dict) and "default_branch" in base:
                self.calls.append(args)
                repo = path[len("repos/"):]
                open_total = sum(
                    1
                    for rec in self.issues.get(repo, [])
                    if rec["state"] == "OPEN"
                ) + sum(
                    1
                    for rec in self.prs.get(repo, [])
                    if rec["state"] == "OPEN"
                )
                return json.dumps(
                    {**base, "open_issues_count": open_total}
                )
        return super().__call__(*args)


def stamp_gh(issues=DERIVE_BOARD_ISSUES, text=DERIVE_ROADMAP_SOURCE, **kwargs):
    """A github-mode StampGh whose roadmap source cites the
    issues its reads answer — board, GraphQL citation read
    and probes standing over one fixture, as in a real run."""
    kwargs.setdefault(
        "graphql_states",
        {rec["number"]: rec["state"] for rec in issues},
    )
    return StampGh(
        issues={"acme/widgets": issues},
        prs={"acme/widgets": []},
        api=github_api(text),
        **kwargs,
    )


def read_stamps(root):
    path = tree_path(root, "design/status-watermarks.json")
    return json.loads(path.read_text(encoding="utf-8")).get("stamps", {})


def list_calls(gh):
    """The full-read calls a run made: the `gh issue/pr list`
    reads the stamp reuse exists to skip."""
    return [c for c in gh.calls if c[0] in ("issue", "pr")]
