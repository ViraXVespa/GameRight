from __future__ import annotations
from datetime import date

from .. import (
    changelog,
    changelogland,
    changelogpool,
    generate,
    platformfact,
    watch,
    watchverdict,
)
from .git import Git


def _landing_plan(git: Git, base_ref: str, branch_entries: list[str]):
    """The landing step's own plan for the branch's
    entries, read against the live chain at ``base_ref``
    — #655's landed machinery (``changelogland``),
    anchored at the base ref through the changelog
    family's own base-pool read (#564). Returns
    (plan, entries by name), or None when no plan
    stands: a pooled pool (its names cannot collide —
    #655's boundary) or an unreadable base or pool.
    Both the act's
    label corrections and the label-staleness read
    judge from this one plan, so the name the watcher
    reports stale is the name the landing step assigns,
    derived once, by the machinery that owns it. The
    labelled mode (#761) plans here too: its steps are
    assignments, the renames the act performs as the
    landing's own act for that shape."""
    if not branch_entries:
        return None
    mode, problem = changelogpool.read_mode(git.root / "changelog")
    if problem or mode not in ("sequential", "labelled", "weekly"):
        return None
    epoch: date | None = None
    if mode == "weekly":
        # The weekly plan reads the repo's declared epoch, as
        # the landing step does; a declaration it cannot read
        # stands the plan down, as an unreadable mode does.
        epoch, epoch_problem = changelogpool.read_epoch(
            git.root / "changelog"
        )
        if epoch_problem:
            return None
    _names, base_entries, base_text, problems = changelog._base_pool(
        git.root, base_ref
    )
    if problems:
        return None
    added_names = changelogland._added_entry_names(git.root, base_ref)
    if added_names is None:
        return None
    entries, problems = changelogpool.load_entries(
        git.root / changelog.UNRELEASED_REL, mode, require_kind=False
    )
    if problems:
        return None
    carried = {rel.rsplit("/", 1)[-1] for rel in branch_entries}
    by_name = {entry.name: entry for entry in entries}
    added = [
        by_name[name]
        for name in sorted(added_names)
        if name in by_name and name in carried
    ]
    base, _source = changelog.base_from(changelog.git_tags(git.root), base_text)
    plan = changelogland.plan_landing(
        base, base_entries, added, mode=mode,
        epoch=epoch, today=date.today(),
    )
    if plan.problems:
        return None
    return plan, by_name


def plan_label_corrections(git: Git, base_ref: str, branch_entries: list[str]) -> dict[str, str]:
    """#655's seam, re-pointed at the landed landing
    step: the corrections are the landing plan's own
    steps — for each changelog entry the branch
    carries, the name the plan gives it when it lands
    (an assignment for a versionless entry, a
    correction for a claimed label the chain has
    taken), read from ``changelogland.plan_landing``
    against the live chain anchored at the base ref
    (#564). Returns {old path: landing path}.
    Sequential and labelled repos: pooled mode derives
    one version for the whole pool, so no label can go
    stale (#655's boundary); in a labelled repo every
    step is an assignment (#761), the rename the act
    performs as that shape's landing act. The act's
    shape is unchanged; only the seam's composition
    moved, from a transitional per-entry re-derivation
    to the landing step's plan itself."""
    landed = _landing_plan(git, base_ref, branch_entries)
    if landed is None:
        return {}
    plan, _by_name = landed
    return {
        f"{changelog.UNRELEASED_REL}/{step.old_name}": (
            f"{changelog.UNRELEASED_REL}/{step.new_name}"
        )
        for step in plan.steps
    }


def label_staleness(git: Git, base_ref: str, branch_entries: list[str]) -> list[dict] | None:
    """The label-staleness read (issue #669): the
    branch's claimed labels the live chain has taken,
    judged from the same landing plan the act corrects
    by — a plan step of kind "correct" is a stale
    claim, stated as {name, claimed, assigned}.
    Versionless entries plan as assignments, never
    corrections: they claim nothing, so the chain can
    take nothing from them, and they never appear here.
    A labelled repo's entries plan as assignments too
    (#761): a provisional label is never stated
    stale, so the read stands empty there. None when no
    plan stands (a pooled pool, an unreadable chain) —
    the condition has nothing to fire on; an empty list
    when the plan stands and every claimed label still
    stands free."""
    landed = _landing_plan(git, base_ref, branch_entries)
    if landed is None:
        return None
    plan, by_name = landed
    stale = []
    for step in plan.steps:
        if step.kind != "correct":
            continue
        stale.append({
            "name": step.old_name,
            "claimed": str(by_name[step.old_name].label),
            "assigned": str(step.label),
        })
    return stale


def _refusal_tail(stdout: str, stderr: str = "") -> str:
    """A refused seam's reason, read whole (issue #1874):
    the last line of the child's stdout that states
    something — the RESULT line is the verdict, not the
    reason, so it never stands as the tail — else the
    last line of its stderr, which is where a refusal
    escaping as an exception leaves its words (an
    exception's own line is its traceback's last).
    "no output" only when neither stream carries a
    line: a flag that fires carries the refusal's
    reason, never a guess at it — a genuine conflict
    and a curable defect must not arrive wearing the
    same empty reason."""
    for stream in (stdout, stderr):
        lines = [
            line.strip()
            for line in stream.splitlines()
            if line.strip() and not line.startswith("RESULT ")
        ]
        if lines:
            return lines[-1]
    return "no output"
