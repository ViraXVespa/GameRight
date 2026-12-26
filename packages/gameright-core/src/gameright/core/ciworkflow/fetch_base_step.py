from __future__ import annotations
from ..ciform import GUARD_TOOL_REL, CiForm, CoupledForm, HomeForm, guard_name
from ..cisteps import (
    CLASSIFY_DOWN_IF,
    CLASSIFY_IF,
    GATE_IF,
    _checkout_step,
    _classified_setup_steps,
    _job_setup_steps,
    _post_gate_steps,
    _run_lines,
    _runner_lines,
)
from .gated_job import _merge_base_loop


def _fetch_base_step(
    with_tags: bool, extra_branches: tuple[str, ...] = ()
) -> list[str]:
    # The diff-driven jobs' fetch (issue #337): the checkout is
    # shallow, so the step fetches the PR base branch at depth
    # 32 and deepens both sides, doubling, until the merge base
    # is present and unchanged — the loop, not a number, is the
    # guarantee. The changelog job also fetches the v* tags.
    #
    # The extra branches (issue #977): a job whose own command
    # names a further ref — the prove job's --change-base
    # origin/main is the standing case — fetches that branch
    # the same way, under its own deepen loop, so the ref the
    # command names resolves on every PR the job runs on.
    # Before this cure the fetch honoured only the base
    # branch, so on a stacked PR (a base that is not main)
    # origin/main was never fetched and the prove job failed
    # on the missing ref, not on the change it judged. The
    # extra fetch stands down when the PR's base is that
    # branch: the base fetch already carries it.
    script = [
        'base="origin/$BASE_BRANCH"',
        'spec="+refs/heads/$BASE_BRANCH:refs/remotes/origin/$BASE_BRANCH"',
        'git fetch --no-tags --depth=32 origin "$spec"',
    ]
    if with_tags:
        script.append(
            'git fetch --no-tags --depth=1 origin "+refs/tags/v*:refs/tags/v*"'
        )
    script += _merge_base_loop("$base", "spec")
    for branch in extra_branches:
        ref = f"origin/{branch}"
        script += [
            f'if [ "$base" != "{ref}" ]; then',
            f'  cspec="+refs/heads/{branch}:refs/remotes/origin/{branch}"',
            '  git fetch --no-tags --depth=32 origin "$cspec"',
            *("  " + line for line in _merge_base_loop(ref, "cspec")),
            "fi",
        ]
    return [
        "      - name: Fetch the base ref for the diff",
        "        env:",
        "          BASE_BRANCH: ${{ github.base_ref || github.event.repository.default_branch }}",
        "          HEAD_REF: ${{ github.ref }}",
        *_run_lines("\n".join(script)),
    ]


def _changelog_job(
    form: CiForm = None, platform: str | None = None
) -> list[str]:
    # The changelog-pr pattern, generalized: the check reads
    # the change set's diff against the fetched base ref.
    # The gate admits workflow_dispatch beside pull_request:
    # the watcher's re-trigger (issue #689) dispatches this
    # workflow against a reconciled head, and a job that
    # skips under dispatch leaves its required context
    # without a success the head can merge on. Under a
    # dispatch there is no base_ref; the base falls back to
    # the default branch, the base a reconciled head is
    # reconciled against.
    #
    # The coupled form (issue #806) takes the consumer's
    # standing shape instead: the full checkout (the check
    # is a genuine read of git history), the base ref read
    # directly from the PR, pull requests only — the coupled
    # consumer's carry judges correspondence on its own
    # terms, and no dispatch re-trigger stands in its form.
    if isinstance(form, CoupledForm):
        return [
            "  changelog:",
            "    if: github.event_name == 'pull_request'",
            "    # Full history on purpose: the check below is a",
            "    # three-dot diff against origin/<base ref> — a",
            "    # genuine read of git history, so this job keeps",
            "    # the full checkout.",
            *_job_setup_steps(form, full_history=True, platform=platform),
            "      - name: Check the change set's changelog entry",
            "        env:",
            "          BASE_REF: origin/${{ github.base_ref }}",
            *_run_lines(
                'git diff --name-status "$BASE_REF...HEAD" > "$RUNNER_TEMP/change.diff"\n'
                'gameright doc changelog check --root . --diff "$RUNNER_TEMP/change.diff" '
                '--base-ref "$BASE_REF"'
            ),
        ]
    return [
        "  changelog:",
        "    if: github.event_name == 'pull_request' || github.event_name == 'workflow_dispatch'",
        *_job_setup_steps(form, platform=platform),
        *_fetch_base_step(with_tags=True),
        "      - name: Check the change set's changelog entry",
        "        env:",
        "          BASE_REF: origin/${{ github.base_ref || github.event.repository.default_branch }}",
        *_run_lines(
            'git diff --name-status "$BASE_REF...HEAD" > "$RUNNER_TEMP/change.diff"\n'
            'gameright doc changelog check --root . --diff "$RUNNER_TEMP/change.diff" '
            '--base-ref "$BASE_REF"'
        ),
    ]
