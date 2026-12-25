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
from .plan import plan_label_corrections


def _read_modes(
    state, entry, pr_read, now,
) -> tuple[tuple[list[dict], dict] | None, tuple]:
    """Read the PR and which fired transition the act answers."""
    repo, pr = entry["repo"], int(entry["pr"])
    pr_obj = pr_read.get("pull_request") if isinstance(pr_read, dict) else None
    if not isinstance(pr_obj, dict):
        pr_obj = pr_read if isinstance(pr_read, dict) else {}
    value = watchverdict.mergeable_from_pr(pr_obj)
    head = pr_obj.get("head") or {}
    sha = head.get("sha") or ""
    events: list[dict] = []
    if value == "conflicting":
        watchverdict.note_mergeable(state, repo, pr, value, sha)
        events.extend(watchverdict._unmergeable_transition(state, entry, sha, "reconcile-act", now))
        # The waiting-conflicted transition is not fired
        # here: the act serves a transition that stands
        # fired by a door (a mergeable delivery or the
        # reconcile read, which judge the head's waiting
        # from its check activity) — a bare PR read in
        # the act's hand is not that judgement, and an
        # act that created its own trigger would act on
        # PRs no door ever named.
    unmergeable = f"{repo}|{pr}|{sha}|{watchverdict.UNMERGEABLE}" in state["fired"]
    generated = f"{repo}|{pr}|{sha}|{watchverdict.GENERATED_STALE}" in state["fired"]
    waiting = f"{repo}|{pr}|{sha}|{watchverdict.WAITING_CONFLICTED}" in state["fired"]
    course = f"{repo}|{pr}|{sha}|{watchverdict.STALE_COURSE}" in state["fired"]
    if not unmergeable and not generated and not waiting and not course:
        if value != "conflicting":
            return (events, {"acted": False, "reason": "not-conflicting", "mergeable": value}), None
        return (events, {"acted": False, "reason": "not-triggered"}), None
    if waiting and not unmergeable and value == "unknown":
        # The waiting form's fact was conflicting when
        # it fired; an unreadable re-read judges nothing.
        # The act stands down without counting a failure
        # — the fact is transient by the host's own
        # computation, and the next evaluation reads it
        # again.
        return (events, {"acted": False, "reason": "mergeable-unknown", "mergeable": value}), None
    if (unmergeable or waiting) and value != "conflicting":
        # The conflict-keyed roads keep their live gate:
        # the act re-reads the mergeable fact, and a PR
        # no longer conflicting — reconciled already, by
        # this system or another hand — is a plain no-op.
        return (events, {"acted": False, "reason": "not-conflicting", "mergeable": value}), None
    if not unmergeable and not waiting and value == "unknown":
        # The generated form serves a clean or a
        # conflicting PR, and the course form (issue
        # #1929) serves the same two standings; an
        # unreadable mergeable fact judges neither. The
        # act stands down without counting a failure —
        # the fact is transient by the host's own
        # computation, and the next evaluation reads it
        # again.
        return (events, {"acted": False, "reason": "mergeable-unknown", "mergeable": value}), None
    generated_mode = generated and not unmergeable
    waiting_mode = waiting and not unmergeable and not generated
    course_mode = course and not unmergeable and not generated and not waiting
    verified_mode = generated_mode or waiting_mode or course_mode
    trigger = (
        watchverdict.UNMERGEABLE if unmergeable
        else watchverdict.GENERATED_STALE if generated
        else watchverdict.WAITING_CONFLICTED if waiting
        else watchverdict.STALE_COURSE
    )
    failures = watchverdict.reconcile_failure_count(state, repo, pr)
    if failures >= watchverdict.MAX_RECONCILE_FAILURES:
        last = (state.get("reconcile_failures") or {}).get(f"{repo}|{pr}", {})
        record = watchverdict.flag_event(
            state, entry, sha, watchverdict.FLAG_REPEATED_FAILURE,
            f"the reconciliation has failed {failures} times on this PR "
            f"(last: {last.get('last_flag') or 'the act itself'}); "
            "it is not retried automatically",
            "reconcile-act", now,
        )
        if record is not None:
            events.append(record)
        return (events, {"acted": False, "reason": "flagged", "flag": watchverdict.FLAG_REPEATED_FAILURE}), None
    return None, (repo, pr, pr_obj, value, head, sha, events, generated_mode, waiting_mode, course_mode, verified_mode, trigger,)
