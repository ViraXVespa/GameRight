from __future__ import annotations
from ..ciform import GUARD_TOOL_REL, CiForm, CoupledForm, HomeForm, guard_name
from ..ciprove import _prove_fallback_step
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
from .fetch_base_step import _fetch_base_step
from .gated_job import _named_ref_branches


def _prove_job(
    form: CiForm = None,
    baseline_base: str | None = None,
    change_base: str | None = None,
    platform: str | None = None,
) -> list[str]:
    # The changelog job's shape: the umbrella is diff-driven,
    # so it reads the range against the fetched base ref. The
    # published prove step is continue-on-error with its
    # outcome named, so the registry-divergence fallback
    # (ciprove, issue #502) can sit as second judge when the
    # published build cannot judge the change set — the
    # failure itself stands on the run either way.
    #
    # The coupled form (issue #806) takes the consumer's
    # standing shape, like the changelog job's — and carries
    # no fallback: the fallback's premise is a published
    # judge that cannot judge the change set, and the
    # coupled form's judge is the coupled tree itself, with
    # no published-copy route for a second judge to take.
    # The home form (issue #902) keeps the published shape's
    # plumbing — the fetch, dispatch beside pull requests —
    # and carries no fallback either, for the same reason:
    # its judge is the checkout's own build, so there is no
    # published judge to fall back from, and its prove step
    # stands on its own verdict.
    if isinstance(form, CoupledForm):
        return [
            "  prove:",
            "    if: github.event_name == 'pull_request'",
            "    # Full history on purpose: the umbrella reads the",
            "    # change set as a three-dot range against",
            "    # origin/<base ref> — a genuine read of git",
            "    # history, so this job keeps the full checkout.",
            "    # No guard gate: the umbrella is itself the",
            "    # selection.",
            *_job_setup_steps(form, full_history=True, platform=platform),
            "      - name: Prove the change set under the tree's ruleset",
            "        env:",
            "          BASE_REF: origin/${{ github.base_ref }}",
            *_run_lines(
                "gameright prove prove --root . "
                '--range "$BASE_REF...HEAD"'
                + (
                    f" --baseline-base {baseline_base}"
                    if baseline_base
                    else ""
                )
                + (f" --change-base {change_base}" if change_base else "")
            ),
        ]
    command = (
        "gameright prove prove --root . "
        '--range "$BASE_REF...HEAD"'
        + (f" --baseline-base {baseline_base}" if baseline_base else "")
        + (f" --change-base {change_base}" if change_base else "")
    )
    # The fetch carries the branches the prove command's own
    # ref arguments name (issue #977): the change base, and
    # the baseline base where one stands, are read by the
    # run, so the fetch makes them present beside the base
    # branch — on a stacked PR the base fetch alone leaves
    # them unfetched and the run fails on the missing ref.
    fetch = _fetch_base_step(
        with_tags=False,
        extra_branches=tuple(
            _named_ref_branches(change_base, baseline_base)
        ),
    )
    if isinstance(form, HomeForm):
        return [
            "  prove:",
            "    if: github.event_name == 'pull_request' || github.event_name == 'workflow_dispatch'",
            *_job_setup_steps(form, platform=platform),
            *fetch,
            "      - name: Prove the change set under the tree's ruleset",
            "        env:",
            "          BASE_REF: origin/${{ github.base_ref || github.event.repository.default_branch }}",
            *_run_lines(command),
        ]
    return [
        "  prove:",
        "    if: github.event_name == 'pull_request' || github.event_name == 'workflow_dispatch'",
        *_job_setup_steps(platform=platform),
        *fetch,
        "      - name: Prove the change set under the tree's ruleset",
        "        id: published_prove",
        "        continue-on-error: true",
        "        env:",
        "          BASE_REF: origin/${{ github.base_ref || github.event.repository.default_branch }}",
        *_run_lines(command),
        *_prove_fallback_step(platform),
    ]


def _prove_subcommand(command: str) -> str | None:
    """The prove subcommand a job's command invokes, or
    None: the generator derives a published-form job's
    carry probe from the job's own command (issue #902),
    so the probe a job carries is a function of the command
    it runs, never a per-job wiring. Only the command's
    head matters — its tree arguments (and a declared
    baseline base appended to them) ride after the
    subcommand.
    """
    words = command.split()
    if len(words) >= 3 and words[0] == "gameright" and words[1] == "prove":
        return words[2]
    return None


def _carry_step_id(subcommand: str) -> str:
    """The carry probe step's id for a subcommand: the
    output the job's later steps stand down on."""
    return f"{subcommand.replace('-', '_')}_carry"


def _carried_if(subcommand: str) -> str:
    """The condition a step carries when it stands only
    when the carry probe found the job's subcommand in the
    installed build."""
    return (
        f"        if: steps.{_carry_step_id(subcommand)}"
        ".outputs.carried == 'true'"
    )
