from __future__ import annotations

from .conflictpaths import _resolve_conflict_paths
import json
from pathlib import Path
from .. import (
    changelog,
    changelogland,
    changelogpool,
    generate,
    platformfact,
    watch,
    watchverdict,
)
from ..found import git_stand_down, github_stand_down, read_only_stand_down
from .paths import CORRECTION_COMMIT, MAP_COMMIT, RECONCILED, RECONCILED_TITLE, REGISTRY_SURFACES, SHOT_ARTIFACT_REL, _is_baseline, _is_benchmark_rows, _is_ci_workflow, _is_code_map, _is_entry, _is_growth_ledger, _is_registry_surface, _is_shot_artifact
from .git import Git
from .defaults import _flag_failure, default_regenerate, default_regenerate_workflows, default_sync_map, default_verify
from . import defaults
from .reprove import default_reprove, default_reemit_shot
from .ledger import default_assemble_ledger
from . import ledger
from .union import _union_baseline, _union_ledger_text, _union_map_text, _union_rows_text
from .plan import plan_label_corrections


def _settle_conflicts(
    git, merged: bool, conflicts, corrections: dict, applied: set, rows_unioned: list,
    regenerate, sync_map, state, entry, sha: str, repo: str, pr: int, now,
    events: list[dict], pre: str,
) -> tuple[tuple[list[dict], dict] | None, tuple]:
    """Settle a merge of the base that stopped on conflicts: resolve or
    union each conflicted path, regenerate the registry surfaces, and
    commit the merge. Returns ``(early, flags)``: ``early`` is the
    ``(events, outcome)`` the act returns when it stops here, else None;
    ``flags`` carries what the rest of the act reports."""
    registry_conflicted = False
    regenerated_surfaces = []
    map_unioned = False
    map_standing = 0
    shot_conflicted = False
    workflows_conflicted = False
    ledger_unioned = False
    if not merged:
        stages = git.conflicted()
        content = [
            path for path in conflicts
            if not _is_baseline(path)
            and not _is_registry_surface(path)
            and not (_is_entry(path) and stages.get(path) == {2, 3})
            # The map is taken by union whenever both sides'
            # versions stand (stages 2 and 3 — a modify/modify
            # carries stage 1 beside them, an add/add does not);
            # a delete against a modify leaves one side absent,
            # and that is a content conflict like any other.
            and not (_is_code_map(path) and stages.get(path, set()) >= {2, 3})
            # The shot artifact is taken by neither side when
            # both stand: it is derived content, and the
            # re-emission after the merge overwrites whichever
            # side clears the conflict with the merged tree's
            # fresh render. A delete against a modify is a
            # content conflict like any other.
            and not (_is_shot_artifact(path) and stages.get(path, set()) >= {2, 3})
            # The benchmark rows (issue #739) are taken
            # mechanically when both sides stand, by the
            # append-only union. A delete against a modify
            # leaves one side absent, and that is a content
            # conflict like any other.
            and not (_is_benchmark_rows(path) and stages.get(path, set()) >= {2, 3})
            # The generated CI workflows (issue #738) are
            # taken by neither side when both stand: they
            # are derived content, and the regeneration
            # after the merge overwrites whichever side
            # clears the conflict with the merged tree's
            # fresh generation. A delete against a modify
            # leaves one side absent, and that is a
            # content conflict like any other.
            and not (_is_ci_workflow(path) and stages.get(path, set()) >= {2, 3})
            # The growth ledger (issue #760) is taken by the
            # union of its records when both sides stand: it
            # is append-only, so the two landings' records
            # accumulate rather than disagree. A delete
            # against a modify leaves one side absent, and
            # that is a content conflict like any other.
            and not (_is_growth_ledger(path) and stages.get(path, set()) >= {2, 3})
        ]
        if content:
            git.abort_merge()
            outcome = _flag_failure(
                state, entry, sha, watchverdict.FLAG_CONTENT_CONFLICT,
                "a content conflict the merge cannot take cleanly: " + ", ".join(content),
                events, now,
            )
            return (events, outcome), None
        registry_conflicts = [p for p in conflicts if _is_registry_surface(p)]
        early, map_unioned, shot_conflicted, workflows_conflicted, ledger_unioned = _resolve_conflict_paths(
            git, conflicts, corrections, applied, rows_unioned,
            state, entry, sha, repo, pr, now, events,
        )
        if early is not None:
            return early, None
        if registry_conflicts:
            registry_conflicted = True
            regenerated_surfaces, refusal = regenerate(git.root)
            if refusal is not None:
                git.abort_merge()
                outcome = _flag_failure(
                    state, entry, sha, watchverdict.FLAG_CONTENT_CONFLICT,
                    refusal,
                    events, now,
                )
                return (events, outcome), None
            git.add(*sorted(REGISTRY_SURFACES))
        if not git.commit_no_edit():
            watchverdict.note_reconcile_failure(state, repo, pr, "act-failed", now)
            return (events, {"acted": False, "reason": "commit-failed"}), None
        if map_unioned:
            # The union settled the rows' authored text; the
            # sync now re-derives the ticks over the merged
            # tree — under the split (GR #2027) its write is
            # the render's materialization, and the unioned
            # source is the correction the commit carries —
            # before the push.
            map_standing, refusal = sync_map(git.root)
            if refusal is not None:
                outcome = _flag_failure(
                    state, entry, sha, watchverdict.FLAG_CONTENT_CONFLICT,
                    refusal, events, now,
                )
                return (events, outcome), None
            if git.dirty():
                git.add_all()
                if not git.commit(MAP_COMMIT):
                    watchverdict.note_reconcile_failure(state, repo, pr, "act-failed", now)
                    return (events, {"acted": False, "reason": "commit-failed"}), None
    elif git.rev_parse("HEAD") == pre:
        return (events, {"acted": False, "reason": "already-up-to-date"}), None
    return None, (registry_conflicted, regenerated_surfaces, map_unioned, map_standing, shot_conflicted, workflows_conflicted, ledger_unioned,)
