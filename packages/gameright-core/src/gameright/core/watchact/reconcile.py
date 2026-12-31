from .. import watchverdict
from .paths import _is_entry
from .git import Git
from .defaults import default_regenerate, default_regenerate_workflows, default_sync_map, default_verify
from . import defaults
from .reprove import default_reprove, default_reemit_shot
from .ledger import default_assemble_ledger
from . import ledger
from .conflicts import _settle_conflicts
from .settle import _settle_merged
from .report import _push_and_report
from .modes import _read_modes
from .plan import plan_label_corrections


def reconcile_act(state, entry, *, pr_read, checkout, git=None, rederive=None,
                  regenerate=None, correct_label=None, record=None,
                  now=None, sync_map=None,
                  reemit_shot=None,
                  regenerate_workflows=None,
                  assemble_ledger=None,
                  verify=None, reprove=None) -> tuple[list[dict], dict]:
    """Perform the reconciliation for one registered
    PR a named transition stands fired for: the
    green-unmergeable transition (a settled-green head
    standing conflicting), the generated-stale
    transition (a settled-red head failing only the
    generated-surfaces check, the base moved under it —
    served on a clean or a conflicting PR, with the
    registry regeneration on every act and the verify
    read over the composed tree before the push), the
    waiting-conflicted transition (issue #1576: a
    head no verdict stands fired for, standing
    conflicting — served in the generated form's course,
    regeneration on every act and the verify read
    before the push, since its conflict classes are
    the same family), or the stale-course transition
    (issue #1929: a settled-red head whose failing
    checks a speciation read named as the staleness
    class alone — served in the generated form's
    course, with the re-proof of the failing checks'
    local forms over the composed tree before the
    push). Returns (events, outcome): the events the
    act fires (the transition it completes, its own
    reconciled record, or a flag), and the outcome the
    command reports. The verdict core is never
    consulted and never touched — the act reads the
    mergeable fact and the fired ledger, nothing else."""
    early, modes = _read_modes(state, entry, pr_read, now)
    if early is not None:
        return early
    (repo, pr, pr_obj, value, head, sha, events, generated_mode, waiting_mode, course_mode, verified_mode, trigger,) = modes
    git = git if git is not None else Git(checkout)
    regenerate = regenerate if regenerate is not None else default_regenerate
    correct_label = correct_label if correct_label is not None else plan_label_corrections
    record = record if record is not None else ledger.default_record
    head_ref = head.get("ref") or entry.get("branch") or ""
    base_name = (pr_obj.get("base") or {}).get("ref") or "main"
    base_ref = f"origin/{base_name}"
    if rederive is None:
        # The default re-derivation is #661's landing
        # derivation, judged against the incoming side
        # the act is merging in — this base ref. It
        # carries the act's raise pair (GR #2967, the
        # composition's form in GR #2932): the standing
        # reason naming the carry to the weekly
        # consolidation act, the issue this PR itself —
        # beyond-claim growth is recorded as raises
        # under it, never refused.
        carry_pair = (defaults.REDERIVE_CARRY_REASON, f"#{pr}")
        rederive = lambda root: defaults.default_rederive(  # noqa: E731
            root, base_ref, carry_pair)
    if not head_ref or not git.fetch() or not git.checkout(head_ref):
        watchverdict.note_reconcile_failure(state, repo, pr, "act-failed", now)
        return events, {"acted": False, "reason": "checkout-failed"}
    pre = git.rev_parse("HEAD")
    if pre != sha:
        return events, {"acted": False, "reason": "head-moved", "head": pre}
    # The merge base the landing is taken at, read before
    # the merge moves anything: the growth ledger's
    # assembly reads its moves off this base and the
    # landed tree (issue #760).
    landing_base = git.merge_base(pre, base_ref) or pre

    if sync_map is None:
        sync_map = default_sync_map
    if reemit_shot is None:
        reemit_shot = default_reemit_shot
    if regenerate_workflows is None:
        regenerate_workflows = default_regenerate_workflows
    if assemble_ledger is None:
        assemble_ledger = lambda root: default_assemble_ledger(root, landing_base)  # noqa: E731
    if verify is None:
        verify = default_verify
    if reprove is None:
        reprove = default_reprove
    course_failing = (
        watchverdict.stale_course_for(state, repo, pr, sha) or []
        if course_mode else []
    )
    branch_entries = [p for p in git.diff_names(base_ref, "HEAD") if _is_entry(p)]
    corrections = correct_label(git, base_ref, branch_entries)
    applied: set[str] = set()
    regenerated_surfaces: list[str] = []
    registry_conflicted = False
    map_unioned = False
    map_standing = 0
    shot_conflicted = False
    rows_unioned: list[str] = []
    workflows_conflicted = False
    ledger_unioned = False
    merged, conflicts = git.merge(base_ref)
    early, flags = _settle_conflicts(
        git, merged, conflicts, corrections, applied, rows_unioned,
        regenerate, sync_map, state, entry, sha, repo, pr, now, events, pre,
    )
    if early is not None:
        return early
    (registry_conflicted, regenerated_surfaces, map_unioned, map_standing, shot_conflicted, workflows_conflicted, ledger_unioned,) = flags

    early, values = _settle_merged(
        git, rederive, assemble_ledger, reemit_shot, regenerate_workflows, regenerate,
        verify, reprove, verified_mode, course_mode, registry_conflicted,
        course_failing, corrections, applied, base_ref,
        state, entry, sha, repo, pr, now, events,
    )
    if early is not None:
        return early
    (derived, skipped, ledger_appended, shot_reemitted, workflows_regenerated, renames,) = values
    return _push_and_report(
        git, head_ref, record, state, entry, sha, repo, pr, now, events, trigger, value,
        base_ref, landing_base, course_mode, course_failing, verified_mode, generated_mode,
        waiting_mode, registry_conflicted, regenerated_surfaces, derived, skipped,
        map_unioned, map_standing, shot_conflicted, shot_reemitted, rows_unioned,
        workflows_conflicted, workflows_regenerated, ledger_unioned, ledger_appended,
        renames, corrections, applied,
    )


