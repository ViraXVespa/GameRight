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


# The push form's zero before: a push that creates its
# branch names no commit it lands on. The default branch's
# creation is not a landing form, but the step's script
# reads the value defensively and judges the whole tree
# where no before stands (issue #2203).
_ZERO_BEFORE = "0" * 40


def _prove_command(
    range_spec: str | None,
    baseline_base: str | None,
    change_base: str | None,
) -> str:
    """The umbrella invocation over one range: the range
    form, or the whole-tree form where no range stands."""
    command = "gameright prove prove --root ."
    if range_spec is not None:
        command += f' --range "{range_spec}"'
    if baseline_base:
        command += f" --baseline-base {baseline_base}"
    if change_base:
        command += f" --change-base {change_base}"
    return command


def _prove_step_script(
    baseline_base: str | None = None,
    change_base: str | None = None,
) -> str:
    """The prove step's script: one invocation per event
    form, the same umbrella over the same change set.

    On a pull request or a dispatch the range stands
    against the base ref, as it always has. On a push the
    range stands against the push's own before — the tree
    the change landed on — with the change-base at the
    before where one is declared, so a landing is judged
    over exactly the change set a pull-request board would
    have judged, from the base it actually landed on
    (issue #2203: main's runs and PR boards select
    differently — the prove job carried no push form, so a
    direct push landed its prove surfaces unjudged). A
    push naming no before (the branch's first push) judges
    the whole tree: no change set stands to scope by, and
    an unjudged landing is the defect this form closes.
    """
    pr_command = _prove_command("$BASE_REF...HEAD", baseline_base, change_base)
    push_command = _prove_command(
        "$PUSH_BEFORE...HEAD",
        baseline_base,
        '"$PUSH_BEFORE"' if change_base else None,
    )
    tree_command = _prove_command(None, baseline_base, change_base)
    return "\n".join(
        [
            'if [ "$EVENT_NAME" = "push" ] && [ -n "$PUSH_BEFORE" ]'
            f' && [ "$PUSH_BEFORE" != "{_ZERO_BEFORE}" ]; then',
            "  # The fetch above guarantees the PR form's merge",
            "  # base, not this range's start: deepen along the",
            "  # pushed branch until the before stands in the",
            "  # checkout — the loop, not a number, is the",
            "  # guarantee (issue #337's doctrine, carried to",
            "  # the push form). A before that cannot be read",
            "  # leaves the range unreadable, and the command",
            "  # below refuses it in plain words — a loud red,",
            "  # never a silent pass.",
            "  depth=32",
            '  while ! git rev-parse --verify "$PUSH_BEFORE^{commit}"'
            " >/dev/null 2>&1; do",
            '    if [ "$(git rev-parse --is-shallow-repository)"'
            ' != "true" ] || [ "$depth" -gt 8192 ]; then',
            "      break",
            "    fi",
            "    depth=$((depth * 2))",
            '    git fetch --no-tags --deepen=$depth origin'
            ' "+refs/heads/$BASE_BRANCH:refs/remotes/origin/$BASE_BRANCH"',
            "  done",
            f"  {push_command}",
            'elif [ "$EVENT_NAME" = "push" ]; then',
            '  echo "This push names no before — the branch\'s first'
            ' push — so the whole tree stands judged."',
            f"  {tree_command}",
            "else",
            f"  {pr_command}",
            "fi",
        ]
    )


def _prove_step_env(coupled: bool = False) -> list[str]:
    """The prove step's env: the base ref the PR form
    reads, and the event pair the push form derives its
    range from (issue #2203). The coupled form's base ref
    stands in its plainer form, as it always has."""
    base_ref = (
        "origin/${{ github.base_ref }}"
        if coupled
        else "origin/${{ github.base_ref || github.event.repository.default_branch }}"
    )
    return [
        "        env:",
        f"          BASE_REF: {base_ref}",
        "          BASE_BRANCH: ${{ github.base_ref || github.event.repository.default_branch }}",
        "          EVENT_NAME: ${{ github.event_name }}",
        "          PUSH_BEFORE: ${{ github.event.before }}",
    ]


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
    #
    # Every form's job runs on a push beside the pull
    # request and the dispatch (issue #2203): the workflow's
    # push trigger names the default branch alone (issue
    # #1010), so the push condition fires only where a
    # landing stands, and the step's script derives the
    # push's own range there — a landing's proof is the
    # merged tree's proof, on whichever event carried it.
    if isinstance(form, CoupledForm):
        return [
            "  prove:",
            "    if: github.event_name == 'pull_request' || github.event_name == 'push'",
            "    # Full history on purpose: the umbrella reads the",
            "    # change set as a three-dot range against",
            "    # origin/<base ref> — a genuine read of git",
            "    # history, so this job keeps the full checkout.",
            "    # No guard gate: the umbrella is itself the",
            "    # selection.",
            *_job_setup_steps(form, full_history=True, platform=platform),
            "      - name: Prove the change set under the tree's ruleset",
            *_prove_step_env(coupled=True),
            *_run_lines(_prove_step_script(baseline_base, change_base)),
        ]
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
            "    if: github.event_name == 'pull_request' || github.event_name == 'workflow_dispatch' || github.event_name == 'push'",
            *_job_setup_steps(form, platform=platform),
            *fetch,
            "      - name: Prove the change set under the tree's ruleset",
            *_prove_step_env(),
            *_run_lines(_prove_step_script(baseline_base, change_base)),
        ]
    return [
        "  prove:",
        "    if: github.event_name == 'pull_request' || github.event_name == 'workflow_dispatch' || github.event_name == 'push'",
        *_job_setup_steps(platform=platform),
        *fetch,
        "      - name: Prove the change set under the tree's ruleset",
        "        id: published_prove",
        "        continue-on-error: true",
        *_prove_step_env(),
        *_run_lines(_prove_step_script(baseline_base, change_base)),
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
