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
from .conflicts import _settle_conflicts
from .settle import _settle_merged
from .union import _union_baseline, _union_ledger_text, _union_map_text, _union_rows_text
from .plan import plan_label_corrections


def _push_and_report(
    git, head_ref: str, record, state, entry, sha: str, repo: str, pr: int, now,
    events: list[dict], trigger, value, base_ref: str, landing_base,
    course_mode: bool, course_failing, verified_mode: bool, generated_mode: bool, waiting_mode: bool,
    registry_conflicted: bool, regenerated_surfaces, derived, skipped,
    map_unioned: bool, map_standing, shot_conflicted: bool, shot_reemitted,
    rows_unioned: list, workflows_conflicted: bool, workflows_regenerated,
    ledger_unioned: bool, ledger_appended, renames: list, corrections: dict, applied: set,
) -> tuple[list[dict], dict]:
    """Push the reconciled head, record the act, and report its events."""
    new_head = git.rev_parse("HEAD")
    ok, err = git.push(head_ref)
    if not ok:
        watchverdict.note_reconcile_failure(state, repo, pr, "act-failed", now)
        return events, {"acted": False, "reason": "push-failed", "detail": err.splitlines()[-1] if err else ""}

    watchverdict.note_reconciled(state, repo, pr, new_head)
    if course_mode:
        lines = [
            "Reconciliation act — the watcher system, on the stale-course transition.",
            "",
            f"- merged {base_ref} ({git.rev_parse(base_ref)}) into {head_ref} at {sha}",
            "- the speciation the course stood on, read from the "
            "failing checks' own lines: "
            + "; ".join(
                f"{row.get('name') or 'unnamed check'} "
                f"({row.get('species') or 'staleness'})"
                for row in course_failing
            ),
        ]
    elif generated_mode:
        lines = [
            "Reconciliation act — the watcher system, on the generated-stale transition.",
            "",
            f"- merged {base_ref} ({git.rev_parse(base_ref)}) into {head_ref} at {sha}",
            "- the landing that caused it: the base moved under this head — "
            f"its merge-base stood at {landing_base}, the base now stands "
            f"at {git.rev_parse(base_ref)}",
        ]
    elif waiting_mode:
        lines = [
            "Reconciliation act — the watcher system, on the waiting-conflicted transition.",
            "",
            f"- merged {base_ref} ({git.rev_parse(base_ref)}) into {head_ref} at {sha}",
            "- the PR stood waiting on its checks when the base moved "
            "under this head — its merge-base stood at "
            f"{landing_base}, the base now stands "
            f"at {git.rev_parse(base_ref)}",
        ]
    else:
        lines = [
            "Reconciliation act — the watcher system, on the green-unmergeable transition.",
            "",
            f"- merged {base_ref} ({git.rev_parse(base_ref)}) into {head_ref} at {sha}",
        ]
    if derived:
        lines.append(
            "- baselines re-derived at landing (the checks' own saves over "
            "the merged tree): " + ", ".join(derived)
        )
    if regenerated_surfaces:
        lines.append(
            "- registry surfaces regenerated at landing (the merged "
            "tree's own generator"
            + (", the conflict resolved by "
               "regeneration): " if registry_conflicted else
               ", regenerated over the merged tree): ")
            + ", ".join(regenerated_surfaces)
        )
    if verified_mode:
        lines.append(
            "- the composed tree read clean by the verify read "
            "(setup verify) before the push"
        )
    if course_mode:
        lines.append(
            "- the composed tree re-proved clean before the push: "
            "the prove triage over the landing range and every "
            "board-named failing test, re-run on the composed tree"
        )
    if map_unioned:
        lines.append(
            "- code map reconciled at landing: the conflicting map's "
            "rows were unioned and its ticks re-synced over the merged "
            f"tree ({map_standing} item(s) left standing for a decision)"
        )
    if shot_reemitted:
        lines.append(
            "- shot protocol artifact re-emitted at landing: "
            f"{SHOT_ARTIFACT_REL} was re-rendered by the merged "
            "tree's own generator and verified idempotent"
            + (" (the merge conflicted on it; neither side was taken)"
               if shot_conflicted else "")
        )
    if rows_unioned:
        lines.append(
            "- benchmark rows unioned at landing (the append-only "
            "union: the base's rows, then each side's appended "
            "rows, a row both sides recorded standing once): "
            + ", ".join(rows_unioned)
        )
    if workflows_regenerated:
        lines.append(
            "- CI workflows regenerated at landing: the "
            "generated workflow (.github/workflows/gameright.yml) "
            "was regenerated by the merged tree's own setup ci "
            "generator from its check surfaces and verified clean"
            + (" (the merge conflicted on a workflow; neither side was taken)"
               if workflows_conflicted else "")
        )
    if ledger_unioned:
        lines.append(
            "- growth ledger reconciled at landing: the "
            "conflicting ledger's records were unioned — both "
            "landings' records stand, the history untouched "
            "(the append-only union)"
        )
    if ledger_appended:
        lines.append(
            "- growth ledger assembled at landing: the records "
            "appended to design/baseline-growth.json, each "
            "derived from the move it verifies — "
            + "; ".join(ledger_appended)
        )
    for old, new in renames + [(o, corrections[o]) for o in sorted(applied)]:
        lines.append(f"- changelog label corrected: {old} → {new} (the chain moved)")
    lines.append(f"- new head: {new_head} — CI re-settles on the reconciled head.")
    recorded = record(repo, pr, "\n".join(lines))
    events.append({
        "kind": watchverdict.EVENT_KIND,
        "version": watchverdict.EVENT_VERSION,
        "repo": repo,
        "pr": pr,
        "head_sha": new_head,
        "verdict": "",
        "mergeable": value,
        "transition": RECONCILED,
        "trigger": trigger,
        "title": RECONCILED_TITLE,
        "remedy": "CI re-settles on the reconciled head",
        "from_head": sha,
        "merged_base": base_ref,
        "rederived": derived,
        "regenerated": regenerated_surfaces,
        "renames": [{"from": o, "to": n} for o, n in renames] +
                   [{"from": o, "to": corrections[o]} for o in sorted(applied)],
        "destination": entry["destination"],
        "source": "reconcile-act",
        "fired_at": watchverdict._iso(now),
    })
    if map_unioned:
        events[-1]["codemap_standing"] = map_standing
    if course_mode:
        events[-1]["reproved"] = True
        events[-1]["speciated"] = course_failing
    if shot_reemitted:
        events[-1]["shot_reemitted"] = True
    if rows_unioned:
        events[-1]["rows_unioned"] = rows_unioned
    if workflows_regenerated:
        events[-1]["workflows_regenerated"] = True
    if ledger_appended:
        events[-1]["ledger_appended"] = ledger_appended
    outcome = {"acted": True, "head": new_head, "recorded": recorded}
    return events, outcome
