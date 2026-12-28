"""The merge act for the split test files (GR #2424).

In ``changelogland``'s merge-act form: the act runs on a clean
checkout of the merged tree, reads the standing families from
the tree itself, and assigns every working file its family's
next number in landing order, as one mechanical commit — no
landing can slip between the assignment and the merge, because
the merge has already happened. The plan is verified before
anything is written (its problems are refusals, named), and
each re-key's substitution count is verified again as it is
applied: the act certifies the names it assigns and the
references that follow them, nothing else.

The branch-side form does not exist. A number read off a base
that can move before the merge is the coupling this stage
retires, so the command surface refuses without ``--merged``,
naming this act.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from ..found import _git
from .plan import Plan, _stem_pattern, plan_assignments


class TestsLandError(Exception):
    """A refusal the act states in its own words."""


@dataclass
class LandingOutcome:
    plan: Plan
    committed: bool = False
    dry_run: bool = False


def land_merged(root: Path, *, dry_run: bool = False) -> LandingOutcome:
    """Run the merge act on the merged tree at ``root``.

    Every working file standing takes its family's next number;
    the renames and their re-keys are performed and committed
    as one mechanical commit, unless ``dry_run`` — which plans
    and verifies, and writes nothing. No working files standing
    is a stated absence, not a failure: the outcome carries an
    empty plan and no commit."""
    plan = plan_assignments(root)
    if plan.problems:
        raise TestsLandError("; ".join(plan.problems))
    if not plan.steps:
        return LandingOutcome(plan, committed=False, dry_run=dry_run)
    if dry_run:
        return LandingOutcome(plan, committed=False, dry_run=True)
    _commit_steps(root, plan)
    return LandingOutcome(plan, committed=True, dry_run=False)


def _commit_steps(root: Path, plan: Plan) -> None:
    """Perform a plan as one mechanical commit: the tree must
    be clean, each rename moves the file whole, each re-key
    substitutes exactly the count the plan computed, and the
    commit message names every assignment it carries."""
    code, out, _err = _git(root, "status", "--porcelain")
    if code != 0 or out.strip():
        raise TestsLandError(
            "the merge act renames and re-keys test files; it runs "
            "on a clean checkout of the merged tree, and this tree "
            "has uncommitted changes"
        )
    for step in plan.steps:
        step.old_path.rename(step.new_path)
    touched: list[str] = []
    for step in plan.steps:
        touched += [
            step.old_path.relative_to(root).as_posix(),
            step.new_path.relative_to(root).as_posix(),
        ]
        pattern = _stem_pattern(step.old_path.name[:-3])
        new_stem = step.new_path.name[:-3]
        for path, expected in step.rekeys.items():
            target = step.new_path if path == step.old_path else path
            text = target.read_text(encoding="utf-8")
            replaced, count = pattern.subn(new_stem, text)
            if count != expected:
                raise TestsLandError(
                    f"the re-key of {target.relative_to(root).as_posix()} "
                    f"substituted {count} references to "
                    f"{step.old_path.name[:-3]}, not the planned {expected}; "
                    "the tree moved under the act"
                )
            target.write_text(replaced, encoding="utf-8")
            touched.append(target.relative_to(root).as_posix())
    code, _out, err = _git(root, "add", "-A", "--", *sorted(set(touched)))
    if code != 0:
        raise TestsLandError(
            f"git could not stage the assignments: {err.strip()}"
        )
    message = "tests: " + "; ".join(
        f"assign {step.family} {step.number} "
        f"({step.old_path.name} -> {step.new_path.name})"
        for step in plan.steps
    )
    code, _out, err = _git(root, "commit", "-m", message)
    if code != 0:
        raise TestsLandError(
            f"git could not commit the assignments: {err.strip()}"
        )
