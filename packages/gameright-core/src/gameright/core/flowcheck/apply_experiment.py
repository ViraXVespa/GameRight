from __future__ import annotations
from pathlib import Path
from ..doclayout import tree_path
from .doc_1 import GATHER_ARMS, GATHER_LANGUAGES, _ARM_LANGUAGES


def _apply_experiment(
    steps: list[dict], overrides: dict
) -> tuple[list[str], list[str]]:
    """(problems, applied lines) for an experiment descriptor's
    variant selections applied over a parsed declaration: the
    descriptor wins over a step's declared variant (selection
    without editing the declaration is its whole purpose), and
    each applied selection is recorded as a line for the
    read's face."""
    problems: list[str] = []
    lines: list[str] = []
    by_name = {step["name"]: step for step in steps}
    for name, variant in overrides.items():
        step = by_name.get(name)
        if step is None:
            problems.append(
                f"the experiment selects variant {variant!r} "
                f"for step {name!r}, which the declaration "
                "does not declare — an experiment re-words "
                "the steps a declaration names; declare the "
                "step, or drop the selection"
            )
            continue
        if not step["language"]:
            problems.append(
                f"the experiment selects variant {variant!r} "
                f"for step {name!r}, which carries no "
                "language — a variant selects among a "
                "language's files; give the step a language, "
                "or drop the selection"
            )
            continue
        declared = step["variant"]
        step["variant"] = variant
        lines.append(
            f"  {name}: variant {variant!r} (the declaration "
            f"named {declared!r})" if declared else
            f"  {name}: variant {variant!r} (the declaration "
            "named none)"
        )
    return problems, lines


def _step_form(step: dict) -> str:
    """One step's driver in words, for the arm read: what the
    declaration itself made of the step."""
    if step["kind"] == "harness":
        return f"harness step, impl {step['impl']}"
    if step["kind"] == "agent":
        return "agent step"
    return "command step"


def _apply_arms(
    steps: list[dict], arms: dict
) -> tuple[list[str], list[str]]:
    """(problems, applied lines) for an experiment
    descriptor's arm selections: the gather step's
    implementation flipped to the selected core arm. The
    flip rewrites the step's driver (kind, impl, and the
    shipped language where the step carried a shipped gather
    language or none) and nothing else — the contract the
    declaration wrote stands, which is what makes an arm
    delta a measurement rather than a rewiring."""
    problems: list[str] = []
    lines: list[str] = []
    by_name = {step["name"]: step for step in steps}
    for name, arm in arms.items():
        if name != "gather":
            problems.append(
                f"the experiment selects arm {arm!r} for "
                f"step {name!r} — arms belong to the gather "
                "step alone: the G step's implementations "
                "are the experiment's arm dimension, and no "
                "other step has arms to select"
            )
            continue
        step = by_name.get("gather")
        if step is None:
            problems.append(
                f"the experiment selects arm {arm!r} for "
                "step 'gather', which the declaration does "
                "not declare — an experiment re-implements "
                "the steps a declaration names; declare the "
                "gather step, or drop the selection"
            )
            continue
        if arm == "pick":
            problems.append(
                "the experiment selects arm 'pick' for step "
                "'gather' — the local gather-pick arm is a "
                "stretch item, designed for but not built "
                "in the core; the core ships two G arms "
                "(assembly, agent), and a descriptor cannot "
                "select what the core does not ship"
            )
            continue
        if arm not in GATHER_ARMS:
            problems.append(
                f"the experiment selects arm {arm!r} for "
                "step 'gather', which is not a G arm (the "
                "core's G arms are assembly and agent)"
            )
            continue
        form = _step_form(step)
        if arm == "assembly":
            step["kind"] = "harness"
            step["impl"] = "assembly"
        else:
            step["kind"] = "agent"
            step["impl"] = None
        if step["language"] and step["language"] not in GATHER_LANGUAGES:
            lines.append(
                f"  gather: arm {arm!r} (the declaration's "
                f"form: {form}; the step's own language "
                f"{step['language']!r} stands)"
            )
        else:
            step["language"] = _ARM_LANGUAGES[arm]
            lines.append(
                f"  gather: arm {arm!r} (the declaration's "
                f"form: {form})"
            )
    return problems, lines


def _language_homes(root: Path, ref: str) -> list[Path]:
    """The files a language reference resolves against, in
    order: the tree's own design home, then core's bundled
    skills store (the #543 store, once it lands)."""
    return [
        tree_path(root, 'design') / f"{ref}.md",
        Path(__file__).parent.parent / "data" / "skills" / f"{ref}.md",
    ]


def language_ref(step: dict) -> str | None:
    """The file reference a step's language + variant names,
    or None when the step carries no language. The shipped
    variant is the un-suffixed file; any other variant is the
    suffixed sibling (design §2)."""
    language = step["language"]
    if not language:
        return None
    variant = step["variant"]
    if variant and variant != "shipped":
        return f"{language}-{variant}"
    return language


def _language_problems(root: Path, steps: list[dict]) -> list[str]:
    problems: list[str] = []
    for step in steps:
        ref = language_ref(step)
        if ref is None:
            continue
        homes = _language_homes(root, ref)
        if not any(home.is_file() for home in homes):
            variant_note = (
                f" (variant {step['variant']!r})" if step["variant"] else ""
            )
            problems.append(
                f"step {step['name']!r} names language "
                f"{step['language']!r}{variant_note}, which "
                f"resolves in neither home: no design/{ref}.md "
                "in this tree and no "
                f"{ref}.md in the bundled skills store — write "
                "the language file, or name the language the "
                "step actually carries"
            )
    return problems
