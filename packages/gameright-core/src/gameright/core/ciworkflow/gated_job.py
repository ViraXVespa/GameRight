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
from .showcase_workflow_comment import _gate_off_comment


def _gated_job(
    job: str,
    step_name: str,
    command: str,
    form: CiForm,
    *,
    board_read: bool = False,
    full_history: bool = False,
    platform: str | None = None,
    gate_off: bool = False,
) -> list[str]:
    """A plain job under the tree's guard gate (issue #806).

    The job carries no event guard (issue #1010: the
    trigger admits only pull requests, default-branch
    pushes and dispatch, and every admitted event stands
    the job up); inside it the gate decides: the checkout
    stands at depth 2 for the gate's diff, the gate step
    reads the guard tool's verdict, the not-touched step
    reports the skip, and every later step (the setup
    prefix, the check) carries the gate's condition. A job
    whose check reads the board through `gh` (via its board-reading flag)
    also carries issues: read and hands its verdict and
    check steps the run's token.
    """
    from .carry_step import _carry_step
    from .prove_job import _carry_step_id, _prove_subcommand
    from .prove_gate_off_comment import _gate_script, _skip_script
    guard = guard_name(job)
    display = step_name.removeprefix("Check the ").removeprefix("Check ")
    lines = []
    if gate_off:
        lines += _gate_off_comment(job)
    lines += [
        f"  {job}:",
        *_runner_lines(platform),
    ]
    if board_read:
        lines += [
            "    # The check reads the board through `gh` — the",
            "    # cited issues' live states — so this job carries",
            "    # issues: read and hands its steps the run's token.",
            "    # checks: write is for the skip verdict's companion",
            "    # check run; a job-level block replaces the",
            "    # workflow's permissions, so contents: read is",
            "    # restated.",
            "    permissions:",
            "      contents: read",
            "      issues: read",
            "      checks: write",
        ]
    else:
        lines += [
            "    # checks: write is for the skip verdict's companion",
            "    # check run; a job-level block replaces the workflow's",
            "    # permissions, so contents: read is restated.",
            "    permissions:",
            "      contents: read",
            "      checks: write",
        ]
    lines += [
        "    steps:",
        *(
            [
                "      # Full history on purpose: this job's check",
                "      # judges its standing baseline against a declared",
                "      # baseline base (issue #828), so the ref must",
                "      # resolve in this checkout (the gate's three-dot",
                "      # diff stands on it as well).",
            ]
            if full_history
            else [
                "      # Depth 2 on purpose: the checks read the tree; the",
                "      # gate's three-dot diff needs the merge commit and",
                "      # its first parent, which depth 2 carries.",
            ]
        ),
        *_checkout_step(0 if full_history else 2),
        "      - id: gate",
        "        name: Is this surface touched by this change?",
        *_run_lines(_gate_script(guard)),
        "      - name: Surface not touched by this change",
        "        if: steps.gate.outputs.run == 'false'",
        "        env:",
        "          GH_TOKEN: ${{ github.token }}",
        *_run_lines(_skip_script(job, guard, display)),
        *_post_gate_steps(form),
    ]
    # The published form's carry probe (issue #902), under
    # the gate like every post-gate step: a job whose command
    # is a prove subcommand asks the installed build whether
    # it carries that subcommand, and the check below stands
    # only when the gate and the probe both release it. The
    # coupled form's install is the tree itself, which
    # carries the command by construction — no probe.
    subcommand = _prove_subcommand(command) if form is None else None
    if subcommand is not None:
        probe = _carry_step(job, subcommand)
        lines += [probe[0], GATE_IF, *probe[1:]]
    lines.append(f"      - name: {step_name}")
    if subcommand is not None:
        lines.append(
            "        if: steps.gate.outputs.run == 'true' && "
            f"steps.{_carry_step_id(subcommand)}.outputs.carried == 'true'"
        )
    else:
        lines.append(GATE_IF)
    if gate_off:
        lines.append("        continue-on-error: true")
    if board_read:
        lines += [
            "        env:",
            "          GH_TOKEN: ${{ github.token }}",
        ]
    lines += _run_lines(command)
    return lines


def _merge_base_loop(ref: str, spec_var: str) -> list[str]:
    # The deepen loop (issue #337): deepen the ref's fetch
    # and the head together, doubling, until the merge base
    # between the ref and HEAD is present and unchanged —
    # the loop, not a number, is the guarantee. `ref` is the
    # shell word naming the ref ($base for the PR's base
    # branch, a literal origin/<branch> for an extra branch
    # the fetch carries); `spec_var` names the shell variable
    # holding its refspec.
    #
    # The doubling is bounded (issue #2017): past the
    # standing cap the loop unshallows both sides instead —
    # the terminal changelog-audit's fetch already uses —
    # and the loop's own exits decide on the full history.
    # Unbounded, the doubling reaches 2^31 on a stacked
    # branch whose deepens never move the shallow boundary,
    # and git dies on the value itself ("fatal: negative
    # depth in --deepen is not supported"). An unshallowed
    # repository cannot re-enter the deepen branch, so no
    # deepen value above the cap's double is ever issued.
    return [
        "depth=32",
        'prev=""',
        "while true; do",
        f'  mb="$(git merge-base "{ref}" HEAD || true)"',
        '  if [ -n "$mb" ] && [ "$mb" = "$prev" ]; then',
        "    break",
        "  fi",
        '  if [ -z "$mb" ] && [ "$(git rev-parse --is-shallow-repository)" != "true" ]; then',
        f'    echo "No merge base between {ref} and HEAD even with full history." >&2',
        "    exit 1",
        "  fi",
        '  prev="$mb"',
        '  if [ "$(git rev-parse --is-shallow-repository)" = "true" ]; then',
        '    if [ "$depth" -gt 4096 ]; then',
        f'      git fetch --no-tags --unshallow origin "${spec_var}"',
        '      git fetch --no-tags --unshallow origin "+$HEAD_REF:refs/remotes/origin/pr-head"',
        "    else",
        "      depth=$((depth * 2))",
        f'      git fetch --no-tags --deepen=$depth origin "${spec_var}"',
        '      git fetch --no-tags --deepen=$depth origin "+$HEAD_REF:refs/remotes/origin/pr-head"',
        "    fi",
        "  fi",
        "done",
        f'echo "merge-base {ref}...HEAD = $prev"',
    ]


def _named_ref_branches(*refs: str | None) -> list[str]:
    """The branches a job's own ref arguments name, in
    argument order, deduplicated: a ref of the form
    origin/<branch> names a branch the job's fetch must
    carry alongside the base branch (issue #977). A ref of
    any other form names nothing a branch refspec can
    carry, and stands as it is."""
    branches: list[str] = []
    for ref in refs:
        if ref and ref.startswith("origin/"):
            branch = ref[len("origin/"):]
            if branch and branch not in branches:
                branches.append(branch)
    return branches
