from __future__ import annotations
from pathlib import Path
from .doc_1 import NONE_TOLERANCES
from .apply_experiment import _language_homes, language_ref


def _coherence(
    steps: list[dict], seeds: tuple[str, ...]
) -> tuple[list[str], list[dict]]:
    """(problems, plan) for a parsed declaration: every
    coherence problem in plain words, and the assembled plan —
    one entry per step, in order: {step, sources} for enabled
    steps (each need beside its source: a seed, an earlier
    step, or a recorded none), {step, skipped} for disabled
    ones. Ownership plays no part here: harness and project
    steps are judged by the one contract."""
    problems: list[str] = []
    producers: dict[str, str] = {}
    for step in steps:
        for artefact in step["produces"]:
            if artefact in producers:
                problems.append(
                    f"artefact {artefact!r} has two producers: "
                    f"steps {producers[artefact]!r} and "
                    f"{step['name']!r} both produce it — every "
                    "artefact has at most one producer; give "
                    "one step the artefact, or rename what the "
                    "other produces"
                )
            else:
                producers[artefact] = step["name"]
    available: dict[str, str] = {seed: "seed" for seed in seeds}
    plan: list[dict] = []
    positions = {step["name"]: i for i, step in enumerate(steps)}
    for i, step in enumerate(steps):
        if not step["enabled"]:
            plan.append({"step": step, "skipped": True, "sources": {}})
            continue
        sources: dict[str, str] = {}
        for artefact in step["needs"]:
            if artefact in available:
                sources[artefact] = available[artefact]
                continue
            producer = producers.get(artefact)
            if producer is not None and positions[producer] < i:
                # The producer is declared earlier but disabled.
                if artefact in NONE_TOLERANCES.get(step["name"], ()):
                    sources[artefact] = f"none ({producer} off)"
                    continue
                problems.append(
                    f"step {step['name']!r} needs artefact "
                    f"{artefact!r}, which only the disabled "
                    f"step {producer!r} produces — enable "
                    f"{producer!r}, seed {artefact!r} under "
                    "inputs:, or drop the need"
                )
                continue
            if producer is not None:
                problems.append(
                    f"step {step['name']!r} needs artefact "
                    f"{artefact!r}, which step {producer!r} "
                    "produces only later in the declaration — "
                    "declaration order is run order: declare "
                    f"{producer!r} above {step['name']!r}, seed "
                    f"{artefact!r} under inputs:, or drop the need"
                )
                continue
            problems.append(
                f"step {step['name']!r} needs artefact "
                f"{artefact!r}, which no step produces and "
                "the run is not seeded with — declare a step "
                "that produces it, seed it under inputs:, "
                "or drop the need"
            )
        plan.append({"step": step, "skipped": False, "sources": sources})
        for artefact in step["produces"]:
            available[artefact] = step["name"]
    return problems, plan


def _step_word(step: dict) -> str:
    """One step's identity phrase: its owner and its driver —
    ownership on every line, so a pipeline's provenance (which
    steps are the harness's, which the project's) is legible
    at a glance."""
    if step["kind"] == "harness":
        driver = f"impl {step['impl']}"
    elif step["kind"] == "agent":
        driver = "agent"
    else:
        driver = f"run: {step['run']}"
    word = f"{step['owner']} step, {driver}"
    if step["language"]:
        word += f", language {language_ref(step)}"
    return word


def _text_form(
    root: Path, step: dict, toggle_values: dict, binding_values: dict
) -> str | None:
    """The served-text form a step's plan line names, or
    None: for a step whose language resolves to the
    bundled store and carries flow toggle passages
    (issue #1442), the form this declaration's toggle
    combination serves — its ``gather-off form``, in
    words — so the served set is read from the
    declaration, not inferred from the texts. A text
    the prove binding governs (issue #1443) names its
    binding's form the same way — its
    ``prove-umbrella form``. A language the tree's own
    design home carries is the tree's own text, served
    as written, and names no form; a text no flow
    setting governs names none either. A text whose
    setting blocks cannot be read names none here:
    the store's load judges that law, and the check's
    business is the declaration."""
    ref = language_ref(step)
    if ref is None:
        return None
    homes = _language_homes(root, ref)
    if homes[0].is_file() or not homes[1].is_file():
        return None
    try:
        text = homes[1].read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError):
        return None
    if "gameright-setting:" not in text:
        return None
    from .. import skillsettings

    try:
        blocks = skillsettings.setting_blocks(text, ref)
    except skillsettings.SettingError:
        return None
    forms: list[str] = []
    for block in blocks:
        if block.name in skillsettings.FLOW_TOGGLES:
            form = (
                f"{skillsettings.FLOW_TOGGLES[block.name]}"
                f"-{toggle_values[block.name]}"
            )
        elif block.name in skillsettings.FLOW_BINDINGS:
            form = binding_values[block.name].replace("_", "-")
        else:
            continue
        if form not in forms:
            forms.append(form)
    if not forms:
        return None
    return f"its {', '.join(forms)} form"
