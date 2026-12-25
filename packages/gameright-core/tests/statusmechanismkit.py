import json
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from unittest import mock
from gameright.core import definitions, found, mcp, platformfact, statusmechanism, statuspacket, statustool
from gameright.core.statusmechanism import (
    compute_section,
    extract_references,
    parse_next_steps,
    resolve_references,
    run_mechanism_check,
)






NOW = datetime(2026, 1, 16, 12, 0, 0, tzinfo=timezone.utc)


def issue(number, state="OPEN", created="2026-01-01T00:00:00Z", closed=None):
    return {
        "number": number, "title": f"Issue {number}", "state": state,
        "createdAt": created, "closedAt": closed,
    }


def pr(number, state="OPEN", created="2026-01-01T00:00:00Z", merged=None):
    return {
        "number": number, "title": f"PR {number}", "state": state,
        "createdAt": created, "mergedAt": merged,
    }


class FakeGh:
    """The seams' fixture: list reads by repo (issues, PRs,
    and comment-carrying open issues, known by the --json
    field list), and single-number views for the probe,
    keyed (verb, repo, number) — a view the fixture does not
    carry answers None, as a failed gh call does."""

    def __init__(self, issues=None, prs=None, comments=None, views=None):
        self.issues = issues or {}
        self.prs = prs or {}
        self.comments = comments or {}
        self.views = views or {}

    def __call__(self, *args):
        verb, action = args[0], args[1]
        repo = args[args.index("--repo") + 1]
        if action == "view":
            record = self.views.get((verb, repo, int(args[2])))
            return json.dumps(record) if record is not None else None
        fields = args[args.index("--json") + 1] if "--json" in args else ""
        if verb == "issue" and "comments" in fields:
            data = self.comments.get(repo, [])
        elif verb == "issue":
            data = self.issues.get(repo, [])
        else:
            data = self.prs.get(repo, [])
        return json.dumps(data)


def _current_published(dist):
    """The PyPI seam's fixture (issue #566): the running build
    is the current published release, so packet builds in this
    suite never touch the network and the tool section's state
    is deterministic."""
    return {
        "latest": statustool.__version__,
        "versions": [statustool.__version__],
    }


def patched(gh):
    return (
        mock.patch.object(found, "_gh", gh),
        mock.patch.object(statuspacket.ghseam, "_gh_on_path", lambda: True),
        mock.patch.object(statustool, "_pypi_read", _current_published),
    )


def fake_substrates(outputs):
    """Patch the substrate seam: {command: (output, problem)}."""

    def run(command, root):
        return outputs.get(
            command, (None, "no such command in the fixture")
        )

    return mock.patch.object(statusmechanism.substrates, "_substrate_output", run)


def make_tree(files=None):
    tmp = tempfile.TemporaryDirectory()
    root = Path(tmp.name)
    for rel, text in (files or {}).items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return tmp, root


def board(repo, prs=(), issues=(), claims=0, problem=""):
    return {
        "repo": repo,
        "open_prs": set(prs) if problem == "" else None,
        "open_issues": set(issues) if problem == "" else None,
        "live_claims": claims if problem == "" else None,
        "problem": problem,
    }


def substrates(**kinds):
    """A substrates read by hand: each kind maps to a
    (command, output, problem) triple; an undeclared kind is
    the default empty entry."""
    out = {}
    for kind in statuspacket.MECHANISM_KINDS:
        command, output, problem = kinds.get(kind, ("", None, ""))
        out[kind] = {
            "command": command, "output": output, "problem": problem,
        }
    return out


def section_for(text, boards, subs=None, resolutions=None):
    steps = parse_next_steps(text)
    if resolutions is None:
        resolutions = resolve_references(steps, boards)
    return compute_section(
        steps, boards, resolutions, subs or substrates(), "prov"
    )


CHECKPOINT = """\
# Driver checkpoint

## Program 1 — Widgets
Next step (live mechanism): the running worker advances PR #10 toward merge, with laptop-queue jobs behind it.

## Program 2 — Gadgets
Next step (live mechanism): Vira's review pass decides the gadgets question.
"""


CONFIG = """\
mode: rolling
read: checkout
repos:
  - acme/widgets
  - acme/gadgets
requesters:
  hub:
    repos:
      - acme/widgets
      - acme/gadgets
    checkpoint: checkpoint.md
    mechanisms:
      queue: queue-status
      worker: worker-list
"""


QUEUE_LIVE = ("queue-status", "pending: 1 file(s)\nrunning: 1 file(s)\ndone: 3 file(s)\n", "")


WORKERS_LIVE = ("worker-list", "worker-a\nworker-b\n", "")


def check_tree(config=CONFIG, checkpoint=CHECKPOINT):
    files = {"design/status.yaml": config}
    if checkpoint is not None:
        files["checkpoint.md"] = checkpoint
    return make_tree(files)


def run_check(root, gh, sub_patch=None, **kwargs):
    kwargs.setdefault("now", NOW)
    kwargs.setdefault("requester", "hub")
    gh_patch, path_patch, pypi_patch = patched(gh)
    with gh_patch, path_patch, pypi_patch:
        if sub_patch is None:
            return run_mechanism_check(root, **kwargs)
        with sub_patch:
            return run_mechanism_check(root, **kwargs)


ROADMAP = """\
items:
  - id: a
    title: A
    milestone: M1
    status: done
  - id: b
    title: B
    milestone: M1
    status: planned
"""


REPORT_CONFIG = """\
mode: rolling
read: checkout
repos:
  - acme/widgets
requesters:
  hub:
    repos:
      - acme/widgets
    deadlines:
      game release: 2026-01-20T00:00:00Z
    checkpoint: checkpoint.md
checkouts:
  acme/widgets: checkout
"""


REPORT_CHECKPOINT = """\
# Driver checkpoint

## Program 1 — Widgets
Next step (live mechanism): the running worker advances PR #10 toward merge.

## Active Work (machine-lifted — gameright status report)
- widgets - Wiring the status report
"""


def report_tree(checkpoint=REPORT_CHECKPOINT):
    tmp, root = make_tree(
        {
            "design/status.yaml": REPORT_CONFIG,
            "checkout/design/roadmap.yaml": ROADMAP,
            "checkpoint.md": checkpoint,
        }
    )
    state = {
        "version": 2,
        "watermarks": {"hub": {"acme/widgets": "2026-01-15T12:00:00Z"}},
        "roadmaps": {
            "hub": {
                "acme/widgets": {"done": 1, "total": 2, "percent": 50}
            }
        },
    }
    (root / "design" / "status-watermarks.json").write_text(
        json.dumps(state), encoding="utf-8"
    )
    return tmp, root
