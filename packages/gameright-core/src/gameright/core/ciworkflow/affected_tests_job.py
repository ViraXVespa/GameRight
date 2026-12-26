from __future__ import annotations
from ..ciform import GUARD_TOOL_REL, CiForm, CoupledForm, HomeForm, guard_name
from ..ciprovision import Provisioning, provisioning_head, provisioning_steps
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
from .carry_step import _CLASSIFY_CARRIED_IF, _carry_step, _classified_down_step
from .prove_job import _carried_if
from .fetch_base_step import _fetch_base_step


def _affected_tests_job(
    form: CiForm = None,
    provisioning: Provisioning | None = None,
    platform: str | None = None,
) -> list[str]:
    # The prove job's shape, for the selection command
    # (issues #844, #868): the selection is diff-driven, so
    # the job reads the change set against the base ref and
    # runs the tests the selection names. The command takes
    # the base as a single ref — its own read diffs
    # {base}...HEAD — so the step names the fetched base
    # the prove job's shape already stands on. No second
    # step past the run: the registry-divergence fallback's
    # premise is the umbrella's published judge, and this
    # job's verdict is the test run itself.
    #
    # The provisioning (issue #907, ciprovision): the
    # caller derives it from the tree's deps aggregate and
    # hands it in; the steps stand between the version
    # report and the run — the head (the apt cache's key
    # step) ahead of the fetch, the installs between the
    # fetch and the run, in the step-ordering discipline's
    # duration order. No provisioning derived — a tree
    # whose declarations name nothing a stock runner lacks
    # — and the job stands exactly as it stood before.
    #
    # The coupled form (issue #806) takes the consumer's
    # standing shape, like the prove job's: the full
    # checkout (the selection's diff is a genuine read of
    # git history), the base ref read directly, pull
    # requests only.
    provision = provisioning is not None and provisioning.steps_stand
    if isinstance(form, CoupledForm):
        return [
            "  affected-tests:",
            "    if: github.event_name == 'pull_request'",
            "    # Full history on purpose: the selection reads",
            "    # the change set as a three-dot diff against",
            "    # origin/<base ref> — a genuine read of git",
            "    # history, so this job keeps the full checkout.",
            "    # No guard gate: the selection is itself the",
            "    # selection. The classify gate (issue #1734)",
            "    # stands on the job's steps instead: the job",
            "    # always runs, and its steps stand down inside",
            "    # it when the changes job's class is false.",
            "    needs: changes",
            *_classified_setup_steps(
                form, full_history=True, platform=platform
            ),
            *(provisioning_head(provisioning, CLASSIFY_IF) if provision else []),
            *(provisioning_steps(provisioning, CLASSIFY_IF) if provision else []),
            "      - name: Run the affected tests",
            CLASSIFY_IF,
            "        env:",
            "          BASE_REF: origin/${{ github.base_ref }}",
            *_run_lines(
                "gameright prove affected-tests --root . "
                '--base "$BASE_REF" --pr --run'
            ),
            *_classified_down_step(),
        ]
    if isinstance(form, HomeForm):
        # The home form (issue #902): the published shape's
        # plumbing, and no carry probe — the checkout's own
        # build carries the selection command by
        # construction. The classify gate (issue #1734) is
        # the one condition its steps carry: the job always
        # runs, and the fetch and the run stand down inside
        # it on the changes job's verdict.
        fetch = _fetch_base_step(with_tags=False)
        fetch = [fetch[0], CLASSIFY_IF, *fetch[1:]]
        return [
            "  affected-tests:",
            "    if: github.event_name == 'pull_request' || github.event_name == 'workflow_dispatch'",
            "    needs: changes",
            *_classified_setup_steps(form, platform=platform),
            *(provisioning_head(provisioning, CLASSIFY_IF) if provision else []),
            *fetch,
            *(provisioning_steps(provisioning, CLASSIFY_IF) if provision else []),
            "      - name: Run the affected tests",
            CLASSIFY_IF,
            "        env:",
            "          BASE_REF: origin/${{ github.base_ref || github.event.repository.default_branch }}",
            *_run_lines(
                "gameright prove affected-tests --root . "
                '--base "$BASE_REF" --pr --run'
            ),
            *_classified_down_step(),
        ]
    # The published form carries the generated carry probe
    # (issue #902, _carry_step): the fetch and the run stand
    # down on its verdict, so a build without the command
    # ends the job at the probe's named stand-down instead
    # of at the run's argument parsing. The coupled form
    # above needs no probe: its install is the tree itself,
    # which carries the command by construction. The
    # provisioning steps stand down on the probe with the
    # fetch: no provisioning for a run that will not happen.
    # The classify gate (issue #1734) stands over the whole
    # job beside the probe: every step after the header
    # carries the class condition, the post-probe steps
    # carry both, and the closing step reports the
    # classification's stand-down when the class is false —
    # on a stood-down class the probe never runs, so the
    # report is the class's alone.
    carried = _carried_if("affected-tests")
    fetch = _fetch_base_step(with_tags=False)
    fetch = [fetch[0], _CLASSIFY_CARRIED_IF, *fetch[1:]]
    setup = _classified_setup_steps(platform=platform)
    probe = _carry_step("affected-tests", "affected-tests")
    probe = [probe[0], CLASSIFY_IF, *probe[1:]]
    return [
        "  affected-tests:",
        "    if: github.event_name == 'pull_request' || github.event_name == 'workflow_dispatch'",
        "    needs: changes",
        *setup,
        *probe,
        *(provisioning_head(provisioning, _CLASSIFY_CARRIED_IF) if provision else []),
        *fetch,
        *(provisioning_steps(provisioning, _CLASSIFY_CARRIED_IF) if provision else []),
        "      - name: Run the affected tests",
        _CLASSIFY_CARRIED_IF,
        "        env:",
        "          BASE_REF: origin/${{ github.base_ref || github.event.repository.default_branch }}",
        *_run_lines(
            "gameright prove affected-tests --root . "
            '--base "$BASE_REF" --pr --run'
        ),
        *_classified_down_step(),
    ]
