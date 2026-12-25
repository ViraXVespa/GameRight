from __future__ import annotations
import re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from gameright.core.found import (
    Found,
    _action_result,
    _content_line,
    _fail,
    _folded_block,
    _gh,
    _gh_json,
    _gh_on_path,
    _git,
    _missing_root,
    _pass,
    github_stand_down,
    read_only_stand_down,
    read_routes,
)
from .model import Item, Roadmap
from .constants import _Refused


# ---------------------------------------------------------------------------
# the GitHub drift read (the `issues` action) — read-only throughout:
# it lists and views issues through the `gh` CLI and never writes to
# GitHub; creating the group labels stays a human act. The `gh` seam
# itself (_gh / _gh_json / _gh_on_path) lives in gameright.core.found
# (issue #288) and is imported above.
# ---------------------------------------------------------------------------


REPO_RE = re.compile(r"[^/\s]+/[^/\s]+$")


ORIGIN_RE = re.compile(r"github\.com[:/]([^/\s]+)/([^/\s]+?)(?:\.git)?/?$")


# The label prefix tying an issue to its roadmap grouping: one
# label per group — `milestone:<id>` in milestone mode,
# `pillar:<id>` in pillar mode. The plumbing keys off the mode's
# prefix, never the word.
GROUP_LABEL_PREFIX = "milestone:"


GROUP_LABEL_PREFIXES = {"milestones": "milestone:", "pillars": "pillar:"}


def _group_label_prefix(rm: Roadmap) -> str:
    return GROUP_LABEL_PREFIXES[rm.mode]


def _repo_from_origin(root: Path) -> str | None:
    """owner/name from the tree's git origin, or None when there is
    no origin or it is not a GitHub remote."""
    code, out, _err = _git(root, "remote", "get-url", "origin")
    if code != 0:
        return None
    m = ORIGIN_RE.search(out.strip())
    if not m:
        return None
    return f"{m.group(1)}/{m.group(2)}"


def _issue_record(raw: object) -> tuple[int, dict] | None:
    """One gh issue object → (number, {state, labels, title,
    milestone}): the record every board read in this module
    carries, the milestone being the issue's native-field
    assignment (its title, "" when unassigned) the milestone
    layer (#836) judges."""
    if not isinstance(raw, dict):
        return None
    number = raw.get("number")
    if not isinstance(number, int):
        return None
    labels: set[str] = set()
    for lab in raw.get("labels") or []:
        if isinstance(lab, dict) and isinstance(lab.get("name"), str):
            labels.add(lab["name"])
        elif isinstance(lab, str):
            labels.add(lab)
    milestone = raw.get("milestone")
    return number, {
        "state": str(raw.get("state") or ""),
        "labels": labels,
        "title": str(raw.get("title") or ""),
        "milestone": (
            str(milestone.get("title") or "")
            if isinstance(milestone, dict) else ""
        ),
    }


def _universe_info(lines: list[str], repo: str, **counts: int) -> Found:
    """The degraded-read INFO both GitHub-side actions answer with:
    the repo, zero issues read, and the action's own counters at
    zero — each action names its counters, in its own order."""
    return Found(
        lines=lines, status="INFO", fields={"repo": repo, "issues": 0, **counts}
    )


def _issues_info(lines: list[str], repo: str = "") -> Found:
    return _universe_info(lines, repo, drift=0)


# The board read's concurrency (issue #1676): its per-group and
# per-issue reads are independent round trips whose results are
# consumed keyed by group or issue number, so they fetch
# concurrently under a bounded pool. The serial form was the
# measured defect: some 200 serial `gh` round trips per roadmap
# render, twice per `setup generate` act — minutes of wall for
# seconds of compute. Results come back in the caller's key
# order; the read's content is the serial read's, only its span
# changes. The width was measured on the census's own drill:
# 12 workers priced the capture at 94.0s of wall, 24 at 54.7s
# under heavier contention — and 24 stands well inside the
# host's tolerance for concurrent reads.
_BOARD_READ_WORKERS = 24


def _read_concurrently(fn, keys):
    """Map ``fn`` over ``keys`` under the board read's pool,
    results in key order. One key or none runs inline — no pool
    stands up for a single read."""
    keys = list(keys)
    if len(keys) <= 1:
        return [fn(key) for key in keys]
    with ThreadPoolExecutor(max_workers=_BOARD_READ_WORKERS) as pool:
        return list(pool.map(fn, keys))


def _read_universe(
    root: Path, rm: Roadmap, opts: dict, what: str, tail: str, info,
):
    """Resolve the repo and read the GitHub universe the GitHub-side
    actions reconcile against: every issue carrying a group label
    (one `gh issue list` per declared group), plus every issue an
    item names (a `gh issue view` for the ones the label reads did
    not surface). Read-only, through the `gh` CLI.

    Returns ``(repo, known, unreadable)`` — ``known`` maps issue
    numbers to their records, ``unreadable`` lists the items whose
    named issue could not be read — or the ``Found`` the caller
    should return when the read degrades (no inferable repo, no
    `gh`, a failed read): a plain-words INFO built by ``info``,
    in the caller's own fields. ``what`` names the action in the
    degradation lines ("drift read" / "sync"); ``tail`` extends
    the not-run sentence (sync adds "; nothing was written")."""
    repo = str(opts.get("repo") or "")
    if repo:
        if not REPO_RE.fullmatch(repo):
            raise _Refused(
                f"--repo is {repo!r}; a repo is owner/name "
                "(e.g. --repo ViraXVespa/GameRight)."
            )
    else:
        inferred = _repo_from_origin(root)
        if inferred is None:
            return info([
                "could not infer the GitHub repo from this tree's git "
                "origin; pass --repo owner/name to name it. "
                f"The {what} was not run{tail}."
            ])
        repo = inferred
    if not _gh_on_path():
        return info([
            f"the GitHub CLI (`gh`) is not on PATH; the {what} "
            "reads issues through it. Install gh from "
            "https://cli.github.com and run `gh auth login` once. "
            f"The {what} was not run{tail}."
        ], repo)
    prefix = _group_label_prefix(rm)
    # The labelled universe: one read per declared group,
    # fetched concurrently (issue #1676) and consumed in the
    # groups' declared order, so a failed read names its group
    # exactly as the serial read did.
    groups = rm.groups()

    def _group_raw(g):
        return _gh_json(
            "issue", "list", "--repo", repo, "--label",
            f"{prefix}{g.id}",
            "--state", "all", "--limit", "1000",
            "--json", "number,state,labels,title,milestone",
        )

    known: dict[int, dict] = {}
    for g, raw in zip(groups, _read_concurrently(_group_raw, groups)):
        if not isinstance(raw, list):
            return info([
                f"could not read issues from {repo} through `gh` "
                f"(the {prefix}{g.id} read failed — no "
                "network, or `gh` is not signed in). "
                f"The {what} was not run{tail}."
            ], repo)
        for entry in raw:
            rec = _issue_record(entry)
            if rec is not None:
                known[rec[0]] = rec[1]
    # Then the issues the items name, for the ones the label reads
    # did not already surface. An item citing several issues —
    # through its `issue:` field or its "also cites" prose — needs
    # every one of them read; one failed view makes the item
    # unreadable. The views fetch concurrently, keyed by number;
    # the assembly walks the items in their own order, as the
    # serial read did.
    needed: list[int] = []
    for it in rm.items:
        for num in it.cited_issues:
            if num not in known and num not in needed:
                needed.append(num)

    def _view_raw(num):
        return _gh_json(
            "issue", "view", str(num), "--repo", repo,
            "--json", "number,state,labels,title,milestone",
        )

    fetched = {
        num: _issue_record(raw)
        for num, raw in zip(
            needed, _read_concurrently(_view_raw, needed)
        )
    }
    unreadable: list[Item] = []
    for it in rm.items:
        for num in it.cited_issues:
            if num in known:
                continue
            rec = fetched.get(num)
            if rec is None:
                if it not in unreadable:
                    unreadable.append(it)
            else:
                known[rec[0]] = rec[1]
    return repo, known, unreadable
