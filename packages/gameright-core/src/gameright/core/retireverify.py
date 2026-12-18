"""The retirement verifier's pure core (issue #1047).

Given a directory, the collectors in ``retirecollect`` produce
its full evidence set; this module owns the evidence's shape
and the fixed disposition table that renders a verdict from
it. The table is the whole judgement of the tool, and it is
deliberately small:

- ``safe-to-remove`` — the conjunction stands: a git tree,
  clean, its HEAD in the repo's main, no unpushed commits,
  no open PR, no live-process reference, no consumer
  reference across the named surfaces.
- ``holds-unmerged-work`` — work a removal would destroy:
  a dirty tree, commits that stand outside the main ref,
  or commits the remote branch has never seen.
- ``disqualified`` — a live reference or an unreadable
  state, with the reason named. A directory whose state
  cannot be read is a hold, never a guess: every evidence
  item the collectors could not read lands here, by name.

Rows are judged in severity order — disqualified facts
outrank unmerged work, which outranks the safe conjunction —
and the first row that fires names the disposition's reason.
No fact is hidden by precedence: the evidence prints whole,
whatever the verdict.

The kernel/policy split, denominated: the house instance
this kernel is drawn from let stale venv and temp dirs read
dead on their kind. The kernel records kind as evidence
(venv marker, file count, nested git) and holds every
non-git directory whose content it cannot verify.
Eligibility over kinds is the actuator's policy (issue
#1048), not evidence.
"""
from __future__ import annotations

from dataclasses import dataclass, field

SAFE = "safe-to-remove"
UNMERGED = "holds-unmerged-work"
DISQUALIFIED = "disqualified"


@dataclass
class Evidence:
    """One directory's evidence set. ``None`` on an item
    means the item could not be read — never a default."""

    path: str
    name: str
    kind: str = "unreadable"  # git | non-git | unreadable
    unreadable: str = ""
    # git facts
    branch: str | None = None  # None: detached HEAD
    head: str = ""
    main_worktree: bool = False
    worktrees_registered: int = 0
    modified: int = 0
    untracked: int = 0
    main_ref: str = ""
    refs_fetched: bool = False
    head_in_main: bool | None = None
    commits_not_in_main: int | None = None
    unpushed: int | None = None  # None: no ref to judge against
    # live references
    open_prs: list[int] | None = None  # None: check not completed
    open_pr_note: str = ""
    process_pids: list[int] | None = None  # None: table unread
    consumer_config_refs: list[str] = field(default_factory=list)
    consumer_record_refs: list[str] = field(default_factory=list)
    consumer_surfaces: int = 0  # roots named; 0: not gathered
    # non-git facts
    file_count: int | None = None
    count_capped: bool = False
    nested_git: list[str] = field(default_factory=list)
    venv: bool = False


def disposition(ev: Evidence) -> tuple[str, str]:
    """The fixed table: (disposition, reason) for one
    directory's evidence. Pure — same evidence, same verdict,
    on every machine and every run."""
    if ev.kind == "unreadable":
        return DISQUALIFIED, (
            f"state unreadable: {ev.unreadable} — hold, never a guess"
        )
    if ev.process_pids is None:
        return DISQUALIFIED, (
            "live-process evidence unreadable (no process table "
            "read on this platform and none supplied) — hold"
        )
    if ev.process_pids:
        pids = ", ".join(str(p) for p in ev.process_pids)
        return DISQUALIFIED, f"live process reference (pids {pids})"
    if ev.consumer_config_refs:
        return DISQUALIFIED, (
            f"consumer reference in {ev.consumer_config_refs[0]}"
        )
    if ev.kind == "git":
        return _git_disposition(ev)
    if ev.nested_git:
        return DISQUALIFIED, (
            f"contains nested git repo ({ev.nested_git[0]}) — "
            "nested content requires its own verification"
        )
    if ev.file_count == 0:
        return DISQUALIFIED, (
            "empty directory — possible runtime marker; "
            "nothing to gain by removal"
        )
    return DISQUALIFIED, (
        "non-git directory; content not mechanically "
        "verifiable — hold, never guessed"
    )


def _git_disposition(ev: Evidence) -> tuple[str, str]:
    if ev.main_worktree and ev.worktrees_registered > 1:
        others = ev.worktrees_registered - 1
        return DISQUALIFIED, (
            f"main worktree with {others} linked worktree(s) "
            "registered on it"
        )
    if ev.open_prs is None:
        return DISQUALIFIED, (
            f"open-PR check could not be completed "
            f"({ev.open_pr_note}) — hold"
        )
    if ev.open_prs:
        return DISQUALIFIED, (
            f"open PR #{ev.open_prs[0]} on branch {ev.branch}"
        )
    if ev.modified or ev.untracked:
        return UNMERGED, (
            f"dirty tree: {ev.modified} modified, "
            f"{ev.untracked} untracked"
        )
    if ev.head_in_main is False:
        return UNMERGED, (
            f"{ev.commits_not_in_main} commit(s) not in "
            f"{ev.main_ref}"
        )
    if ev.unpushed:
        return UNMERGED, (
            f"{ev.unpushed} unpushed commit(s) vs "
            f"origin/{ev.branch}"
        )
    return SAFE, (
        f"clean tree; HEAD in {ev.main_ref}; no unpushed "
        "commits; no open PR; no live-process or consumer "
        "reference"
    )


def evidence_lines(ev: Evidence) -> list[str]:
    """The evidence set as printed lines — the whole set,
    whatever the disposition, so a verdict can be judged
    against the facts it was rendered from."""
    lines = [f"  kind: {ev.kind}"]
    if ev.kind == "unreadable":
        lines.append(f"  unreadable: {ev.unreadable}")
    if ev.kind == "git":
        branch = ev.branch if ev.branch else "(detached)"
        home = "main worktree" if ev.main_worktree else "linked worktree"
        lines.append(f"  branch: {branch}  head: {ev.head[:12]}  ({home})")
        lines.append(
            f"  worktrees registered on this repo: "
            f"{ev.worktrees_registered}"
        )
        lines.append(
            f"  dirty: {ev.modified} modified, {ev.untracked} untracked"
        )
        fetched = "fetched" if ev.refs_fetched else "as found (not fetched)"
        lines.append(f"  main ref: {ev.main_ref} (refs {fetched})")
        lines.append(
            f"  head in main: {ev.head_in_main}; commits not in "
            f"main: {ev.commits_not_in_main}; unpushed: {ev.unpushed}"
        )
    if ev.kind == "non-git":
        count = ev.file_count
        capped = " (count capped)" if ev.count_capped else ""
        lines.append(f"  files: {count}{capped}; venv: {ev.venv}")
        if ev.nested_git:
            lines.append(f"  nested git: {', '.join(ev.nested_git)}")
    if ev.open_prs is None:
        lines.append(f"  open PRs: not read ({ev.open_pr_note})")
    else:
        prs = ", ".join(f"#{n}" for n in ev.open_prs) or "none"
        note = f" ({ev.open_pr_note})" if ev.open_pr_note else ""
        lines.append(f"  open PRs: {prs}{note}")
    if ev.process_pids is None:
        lines.append("  live processes: not read (no process table)")
    else:
        pids = ", ".join(str(p) for p in ev.process_pids) or "none"
        lines.append(f"  live processes: {pids}")
    if ev.consumer_surfaces:
        cfg = ", ".join(ev.consumer_config_refs) or "none"
        rec = ", ".join(ev.consumer_record_refs) or "none"
        lines.append(f"  consumer refs (config): {cfg}")
        lines.append(f"  consumer refs (records): {rec}")
    else:
        lines.append("  consumer refs: not gathered (no surfaces named)")
    return lines
