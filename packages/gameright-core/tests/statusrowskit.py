import base64
import json
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from unittest import mock
from gameright.core import definitions, found, mcp, statusrows
from gameright.core.statusrows import (
    compute_section,
    find_record,
    issue_entry,
    parse_record,
    parse_vocabulary,
    run_rows_check,
)






NOW = datetime(2026, 12, 13, 22, 30, 0, tzinfo=timezone.utc)


CODEMAP = """\
# Code map

| System | Live files |
| --- | --- |
| Core store & flow | `depthdriver/core/` |
| CLI | `depthdriver/cli/` |
| gameright-core — the CLI framework | `packages/gameright-core/` |
"""


VOCAB = {"core-store-flow", "cli", "gameright-core"}


CONFIG = """\
requesters:
  hub:
    repos:
      - acme/widgets
      - acme/gadgets
"""


def record_body(slug="core-store-flow", satellites=None):
    text = f"Row (predicted): {slug}\n"
    if satellites:
        text += f"Satellites: {satellites}\n"
    return text + "Basis: the filing pass.\n"


def issue(number, body="", comments=(), labels=()):
    return {
        "number": number,
        "body": body,
        "comments": [{"body": c} for c in comments],
        "labels": [{"name": name} for name in labels],
    }


class FakeGh:
    """The seams' fixture: open-issue reads by repo, and
    the contents API for a board's code-map and its
    design listing. A repo mapped to None in `issues`
    answers the JSON null, as a failed read parses; a
    repo absent from `codemaps` answers no content, and
    its design listing follows `design_listings`."""

    def __init__(self, issues=None, codemaps=None, design_listings=None):
        self.issues = issues or {}
        self.codemaps = codemaps or {}
        self.design_listings = design_listings or {}

    def __call__(self, *args):
        verb = args[0]
        if verb == "issue":
            repo = args[args.index("--repo") + 1]
            data = self.issues.get(repo, [])
            return json.dumps(data)
        if verb == "api":
            path = args[1]
            repo = path.split("/")[1] + "/" + path.split("/")[2]
            if path.endswith("contents/design/code-map.md"):
                text = self.codemaps.get(repo)
                if text is None:
                    return json.dumps({"message": "Not Found"})
                return json.dumps(
                    {
                        "content": base64.b64encode(
                            text.encode("utf-8")
                        ).decode("ascii")
                    }
                )
            if path.endswith("contents/design"):
                names = self.design_listings.get(repo)
                if names is None:
                    return json.dumps({"message": "Not Found"})
                return json.dumps([{"name": n} for n in names])
        return json.dumps(None)


def patched(gh):
    return (
        mock.patch.object(found, "_gh", gh),
        mock.patch.object(statusrows.board, "_gh_on_path", lambda: True),
    )


def make_tree(files=None):
    tmp = tempfile.TemporaryDirectory()
    root = Path(tmp.name)
    for rel, text in (files or {}).items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return tmp, root


def check_tree(config=CONFIG):
    return make_tree({"design/status.yaml": config})


def run_check(root, gh, **kwargs):
    kwargs.setdefault("now", NOW)
    kwargs.setdefault("requester", "hub")
    gh_patch, path_patch = patched(gh)
    with gh_patch, path_patch:
        return run_rows_check(root, **kwargs)


def kinds(entry):
    return [finding["kind"] for finding in entry["findings"]]


def board(repo, issues, verdict="read", vocabulary="read", problem=""):
    entry = {
        "repo": repo,
        "verdict": verdict,
        "issues": issues,
        "vocabulary": vocabulary,
    }
    if problem:
        entry["problem"] = problem
    return entry
