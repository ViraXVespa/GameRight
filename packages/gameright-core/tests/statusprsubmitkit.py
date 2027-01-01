import io
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.core import definitions, statusprsubmit
from gameright.core.cli import Context
from gameright.core.contract import Reporter
from gameright.core.registry import Command, Registry
from gameright.core.statusprsubmit import submit as submit_module


ISSUE_TITLE = "The specimen issue's own title"
PR_URL = "https://github.com/specimen/repo/pull/7"

COMPLETED_ENTRY = (
    "bump: minor\n"
    "ship: yes\n"
    "kind: added\n"
    "\n"
    "The specimen change stands, in plain words.\n"
)


def git(root, *argv):
    result = subprocess.run(
        ["git", "-C", str(root), *argv],
        capture_output=True, text=True,
    )
    if result.returncode != 0:
        raise AssertionError(
            f"git {' '.join(argv)} failed in {root}: {result.stderr}"
        )
    return result.stdout


def write(root, rel, text):
    path = Path(root) / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def commit(root, message):
    git(root, "add", "-A")
    git(root, "commit", "-m", message)


def make_tree(base):
    """A specimen repo: a bare origin carrying main, and a
    working tree standing on the course branch
    seat/3035-pr-submit, its changelog in the pooled mode
    with an empty pending pool. Returns (tree, remote)."""
    base = Path(base)
    remote = base / "remote.git"
    subprocess.run(
        ["git", "init", "--bare", str(remote)],
        capture_output=True, text=True, check=True,
    )
    tree = base / "tree"
    tree.mkdir()
    git(tree, "init", "-b", "main")
    git(tree, "config", "user.email", "specimen@example.invalid")
    git(tree, "config", "user.name", "Specimen")
    write(tree, "CHANGELOG.md", "# Changelog\n\n## [0.3.9] - 2026-12-19\n")
    write(tree, "changelog/mode", "mode: pooled\n")
    write(tree, "changelog/unreleased/README.md", "Pending entries.\n")
    write(tree, "src.txt", "the base state\n")
    commit(tree, "the base")
    git(tree, "remote", "add", "origin", str(remote))
    git(tree, "push", "origin", "main")
    git(tree, "remote", "set-head", "origin", "main")
    git(tree, "checkout", "-b", "seat/3035-pr-submit")
    return tree, remote


def change_commit(tree, rel="code.txt", text="the change\n"):
    write(tree, rel, text)
    commit(tree, "the change")


def entry_commit(tree, name, text=COMPLETED_ENTRY):
    write(tree, f"changelog/unreleased/{name}", text)
    commit(tree, "the entry")


class GhStub:
    """The gh seam, stubbed: every call recorded, the issue
    read answering the specimen title, the PR open answering
    its URL, the auto-merge arming answering empty success."""

    def __init__(self):
        self.calls = []
        self.json_calls = []
        #: The branch's standing open PR, as a ``pr list``
        #: row ({"number": ..., "url": ...}); None stands for
        #: no PR standing — the open path.
        self.standing_pr = None

    def gh(self, *args):
        self.calls.append(args)
        if args[:2] == ("pr", "create"):
            return PR_URL + "\n"
        return ""

    def gh_json(self, *args):
        self.json_calls.append(args)
        if args[:2] == ("issue", "view"):
            return {"title": ISSUE_TITLE}
        if args[:2] == ("pr", "list"):
            return [self.standing_pr] if self.standing_pr else []
        return None


#: Every arming call the registration step makes, recorded:
#: the fake ``signal trigger-arm`` handler below stands in
#: the specimen registry under the standing handler form,
#: so the registration's invocation is judged by its args —
#: the condition it arms names the worker and the PR.
ARM_CALLS: list = []
_arm_status = "PASS"


def fake_trigger_arm(ctx):
    """The arming act's specimen stand-in: records the
    composed context's args and answers the standing
    verdict the kit's ``_arm_status`` states."""
    ARM_CALLS.append(ctx.args)
    if _arm_status != "PASS":
        ctx.out.line("the arming is refused: specimen refusal")
        return "FAIL", {"ok": False}
    ctx.out.line(f"{ctx.args.name} armed")
    return "PASS", {"ok": True, "writes": ["trigger.armed"]}


def run_submit(tree, gh=None, arm_status="PASS", **overrides):
    """Run the handler over a specimen tree with the gh seam
    stubbed. Returns (status, fields, lines, gh). The repo is
    named explicitly: the specimen's origin is a local path,
    which names no OWNER/REPO — the derivation from a remote
    URL is the scaffold tests' specimen, and one handler test
    below reads its refusal on this very tree."""
    global _arm_status
    _arm_status = arm_status
    ARM_CALLS.clear()
    gh = gh or GhStub()
    args = SimpleNamespace(
        root=str(tree),
        base_ref="",
        repo="specimen/repo",
        slug="",
        title="",
        body="",
        body_file="",
        auto_merge=False,
        worker="",
        desk="",
        deployment="",
    )
    for key, value in overrides.items():
        setattr(args, key, value)
    registry = Registry()
    definitions.register(registry)
    registry.register(
        Command(
            name="trigger-arm",
            group="signal",
            help="The specimen's arming act.",
            handler="statusprsubmitkit:fake_trigger_arm",
        )
    )
    out = Reporter(io.StringIO())
    ctx = Context(registry.get("status", "pr-submit"), args, out, registry)
    saved = submit_module._gh, submit_module._gh_json
    submit_module._gh, submit_module._gh_json = gh.gh, gh.gh_json
    try:
        status, fields = statusprsubmit.pr_submit(ctx)
    finally:
        submit_module._gh, submit_module._gh_json = saved
    return status, fields, out.buffered, gh


def remote_branches(remote):
    out = subprocess.run(
        ["git", "--git-dir", str(remote), "branch", "--format=%(refname:short)"],
        capture_output=True, text=True, check=True,
    ).stdout
    return [line.strip() for line in out.splitlines() if line.strip()]
