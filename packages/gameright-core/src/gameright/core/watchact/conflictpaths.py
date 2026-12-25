from __future__ import annotations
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


def _resolve_conflict_paths(
    git, conflicts, corrections: dict, applied: set, rows_unioned: list,
    state, entry, sha: str, repo: str, pr: int, now, events: list[dict],
) -> tuple[tuple | None, bool, bool, bool, bool]:
    """Resolve or union each conflicted path of the merge."""
    map_unioned = False
    shot_conflicted = False
    workflows_conflicted = False
    ledger_unioned = False
    for path in conflicts:
        if _is_registry_surface(path):
            # Resolved by the regeneration below, once the
            # rest of the merge stands: the regenerated
            # content replaces both sides wholesale.
            continue
        if _is_baseline(path):
            union = _union_baseline(
                git.stage_text(path, 2) or "", git.stage_text(path, 3) or ""
            )
            if union is None:
                git.abort_merge()
                outcome = _flag_failure(
                    state, entry, sha, watchverdict.FLAG_CONTENT_CONFLICT,
                    f"the baseline at {path} conflicted in a shape the "
                    "landing re-derivation cannot recompute",
                    events, now,
                )
                return (events, outcome), map_unioned, shot_conflicted, workflows_conflicted, ledger_unioned
            git.write(path, union)
            git.add(path)
        elif _is_code_map(path):
            # Both stage texts are read before the write
            # clears the stages, as with the entries below.
            ours_text = git.stage_text(path, 2)
            theirs_text = git.stage_text(path, 3)
            union = (
                _union_map_text(ours_text, theirs_text)
                if ours_text is not None and theirs_text is not None
                else None
            )
            if union is None:
                git.abort_merge()
                outcome = _flag_failure(
                    state, entry, sha, watchverdict.FLAG_CONTENT_CONFLICT,
                    f"the code map at {path} conflicted in a shape the "
                    "landing sync cannot reconcile (the rows' text "
                    "outside the ticks differs between the two sides)",
                    events, now,
                )
                return (events, outcome), map_unioned, shot_conflicted, workflows_conflicted, ledger_unioned
            git.write(path, union)
            git.add(path)
            map_unioned = True
        elif _is_shot_artifact(path):
            # Either side clears the conflict — the
            # re-emission after the merge replaces the
            # bytes with the merged tree's fresh render,
            # so the side taken is never the artifact
            # that lands. Both stage texts are read
            # before the write clears the stages.
            ours_text = git.stage_text(path, 2)
            if ours_text is None:
                git.abort_merge()
                outcome = _flag_failure(
                    state, entry, sha, watchverdict.FLAG_CONTENT_CONFLICT,
                    f"the shot protocol artifact at {path} conflicted "
                    "in a shape the landing re-emission cannot take "
                    "(one side of the conflict is absent)",
                    events, now,
                )
                return (events, outcome), map_unioned, shot_conflicted, workflows_conflicted, ledger_unioned
            git.write(path, ours_text)
            git.add(path)
            shot_conflicted = True
        elif _is_benchmark_rows(path):
            # The append-only union (issue #739): every
            # stage text is read before the write clears
            # the stages. A side that rewrote a standing
            # row is not an append, and the union refuses
            # it — the conflict then flags as content,
            # like any other authored dispute.
            base_text = git.stage_text(path, 1)
            ours_text = git.stage_text(path, 2)
            theirs_text = git.stage_text(path, 3)
            union = (
                _union_rows_text(base_text, ours_text, theirs_text)
                if ours_text is not None and theirs_text is not None
                else None
            )
            if union is None:
                git.abort_merge()
                outcome = _flag_failure(
                    state, entry, sha, watchverdict.FLAG_CONTENT_CONFLICT,
                    f"the benchmark rows at {path} conflicted in a shape "
                    "the append-only union cannot take (a standing row "
                    "was rewritten on one side)",
                    events, now,
                )
                return (events, outcome), map_unioned, shot_conflicted, workflows_conflicted, ledger_unioned
            git.write(path, union)
            git.add(path)
            rows_unioned.append(path)
        elif _is_ci_workflow(path):
            # Either side clears the conflict — the
            # regeneration after the merge replaces
            # the bytes with the merged tree's fresh
            # generation from its check surfaces, so
            # the side taken is never the workflow
            # that lands.
            ours_text = git.stage_text(path, 2)
            if ours_text is None:
                git.abort_merge()
                outcome = _flag_failure(
                    state, entry, sha, watchverdict.FLAG_CONTENT_CONFLICT,
                    f"the generated CI workflow at {path} conflicted "
                    "in a shape the landing regeneration cannot take "
                    "(one side of the conflict is absent)",
                    events, now,
                )
                return (events, outcome), map_unioned, shot_conflicted, workflows_conflicted, ledger_unioned
            git.write(path, ours_text)
            git.add(path)
            workflows_conflicted = True
        elif _is_growth_ledger(path):
            # The append-only union (issue #760): both
            # stage texts are read before the write
            # clears the stages. A side that is not a
            # list of records is not a ledger shape the
            # union can take, and the conflict then
            # flags as content, like any other authored
            # dispute.
            ours_text = git.stage_text(path, 2)
            theirs_text = git.stage_text(path, 3)
            union = (
                _union_ledger_text(ours_text, theirs_text)
                if ours_text is not None and theirs_text is not None
                else None
            )
            if union is None:
                git.abort_merge()
                outcome = _flag_failure(
                    state, entry, sha, watchverdict.FLAG_CONTENT_CONFLICT,
                    f"the growth ledger at {path} conflicted in a shape "
                    "the append-only union cannot take (a side is not "
                    "a list of records)",
                    events, now,
                )
                return (events, outcome), map_unioned, shot_conflicted, workflows_conflicted, ledger_unioned
            git.write(path, union)
            git.add(path)
            ledger_unioned = True
        else:  # an entry add/add: the landed entry keeps the name;
            # the branch's entry takes its corrected label. Both
            # stage texts are read before the add clears the stages.
            ours_text = git.stage_text(path, 2) or ""
            theirs_text = git.stage_text(path, 3) or ""
            git.write(path, theirs_text)
            git.add(path)
            target = corrections.get(path)
            if target and target != path:
                git.write(target, ours_text)
                git.add(target)
                applied.add(path)
    return None, map_unioned, shot_conflicted, workflows_conflicted, ledger_unioned
