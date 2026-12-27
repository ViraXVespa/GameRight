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
from .union import _union_baseline, _union_ledger_text, _union_map_text, _union_rows_text
from .plan import plan_label_corrections


def _settle_merged(
    git, rederive, assemble_ledger, reemit_shot, regenerate_workflows, regenerate,
    verify, reprove, verified_mode: bool, course_mode: bool, registry_conflicted: bool,
    course_failing, corrections: dict, applied: set, base_ref: str,
    state, entry, sha: str, repo: str, pr: int, now, events: list[dict],
) -> tuple[tuple[list[dict], dict] | None, tuple]:
    """After the merge stands: re-derive, assemble, re-emit, regenerate and verify."""
    regenerated_surfaces = []
    derived, skipped, refusal = rederive(git.root)
    if refusal is not None:
        outcome = _flag_failure(
            state, entry, sha, watchverdict.FLAG_BASELINE_BEYOND_GROWTH,
            refusal, events, now,
        )
        return (events, outcome), None

    # The growth ledger's assembly runs on every act,
    # after the re-derivation: the moves it reads are the
    # re-derived baselines' moves, judged against the
    # merge base the landing was taken at, and the
    # records it appends ride the corrections commit
    # below, like the re-derivation's writes. A refusal
    # is the pawl's verdict — a move with no record the
    # machinery can assemble, or a record it refuses —
    # and flags baseline-beyond-growth, pushing nothing.
    ledger_appended, refusal = assemble_ledger(git.root)
    if refusal is not None:
        outcome = _flag_failure(
            state, entry, sha, watchverdict.FLAG_BASELINE_BEYOND_GROWTH,
            refusal, events, now,
        )
        return (events, outcome), None

    # The shot artifact re-emission runs on every act, not
    # only when the artifact conflicted: the branch's carried
    # copy may stand behind the merged tree's generator
    # without ever conflicting, and its freshness is the
    # landing's office either way. Its write rides the
    # corrections commit below, like the re-derivation's.
    shot_reemitted, refusal = reemit_shot(git.root)
    if refusal is not None:
        outcome = _flag_failure(
            state, entry, sha, watchverdict.FLAG_CONTENT_CONFLICT,
            refusal, events, now,
        )
        return (events, outcome), None

    # The CI workflows regeneration runs on every act, on
    # the same terms as the shot re-emission: a branch
    # may carry workflows behind the merged tree's check
    # surfaces without ever conflicting on them, and their
    # freshness is the landing's office either way. Its
    # writes ride the corrections commit below, like the
    # re-emission's.
    workflows_regenerated, refusal = regenerate_workflows(git.root)
    if refusal is not None:
        outcome = _flag_failure(
            state, entry, sha, watchverdict.FLAG_CONTENT_CONFLICT,
            refusal, events, now,
        )
        return (events, outcome), None

    if verified_mode and not registry_conflicted:
        # The registry regeneration runs on every
        # generated-stale act, not only when the merge
        # conflicted on a surface (issue #1846): a clean
        # merge can compose a catalog that stands stale
        # against the merged sources, and its freshness
        # is the act's office either way. The
        # waiting-conflicted act (issue #1576) runs the
        # same course: its conflict classes are the same
        # family. Under the publish form (GR #2027) the
        # regeneration materializes the instances in
        # this checkout for the verify read below; the
        # instances stand unversioned, so the corrections
        # commit below carries the versioned state only.
        regenerated_surfaces, refusal = regenerate(git.root)
        if refusal is not None:
            outcome = _flag_failure(
                state, entry, sha, watchverdict.FLAG_CONTENT_CONFLICT,
                refusal, events, now,
            )
            return (events, outcome), None

    renames: list[tuple[str, str]] = []
    for old, new in sorted(corrections.items()):
        if old in applied or old == new:
            continue
        source = git.root / old
        if source.is_file():
            git.write(new, source.read_text(encoding="utf-8"))
            git.remove_file(old)
            renames.append((old, new))
    if git.dirty():
        git.add_all()
        if not git.commit(CORRECTION_COMMIT):
            watchverdict.note_reconcile_failure(state, repo, pr, "act-failed", now)
            return (events, {"acted": False, "reason": "commit-failed"}), None

    if verified_mode:
        # The composed tree is read by the verify read
        # itself before anything pushes (issue #1846):
        # the act's cure is proved by the same read the
        # generated-surfaces check runs, or the act
        # pushes nothing and flags what the read names —
        # a surface the regeneration cannot cure is a
        # valid issue, named to a seat with its reason.
        clean, stale, refusal = verify(git.root)
        if refusal is not None:
            outcome = _flag_failure(
                state, entry, sha, watchverdict.FLAG_CONTENT_CONFLICT,
                refusal, events, now,
            )
            return (events, outcome), None
        if not clean:
            named = ", ".join(stale) if stale else "unnamed surfaces"
            outcome = _flag_failure(
                state, entry, sha, watchverdict.FLAG_GENERATED_STILL_STALE,
                "the generated surfaces still stand stale after the "
                f"merge-in and regeneration: {named}",
                events, now,
            )
            return (events, outcome), None

    if course_mode:
        # The course's re-proof (issue #1929): the
        # board's speciation read lines, and a defect
        # can stand under a staleness tell — so the
        # composed tree re-proves the failing checks'
        # local forms before anything pushes, and a
        # speciation the re-proof overturns flags
        # course-defect with nothing pushed. The local
        # commits the course made stand unpushed in
        # the checkout; the branch on the host is
        # untouched.
        reproved, problems = reprove(git.root, base_ref, course_failing)
        if not reproved:
            outcome = _flag_failure(
                state, entry, sha, watchverdict.FLAG_COURSE_DEFECT,
                "the re-proof over the composed tree speciated "
                "against the course: " + "; ".join(problems),
                events, now,
            )
            return (events, outcome), None
    return None, (derived, skipped, ledger_appended, shot_reemitted, workflows_regenerated, renames,)
