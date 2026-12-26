from __future__ import annotations
from pathlib import Path
from ..flowrun import (
    _RUN_ID_RE,
    _attempt_artefact_name,
    _attempt_of,
    _diff_change_set,
    _language_text,
    _record_path,
    _set_entry,
    _standing_entry,
    _step_entry,
    _task,
    _write_record,
    new_run_id,
    read_record,
    run_dir,
)


APPROACH_NAME = "approach.md"


DIFF_NAME = "diff.patch"


# Each runnable step's shape: the context artefact it
# consumes (its upstream neighbour's product), the artefact
# it produces, the file that artefact stands in, and the
# CLI's deposit argument for it.
STEP_SHAPES: dict[str, dict[str, str]] = {
    "understand": {
        "context": "packet",
        "produces": "approach",
        "file": APPROACH_NAME,
        "deposit": "approach",
        "past": "understood",
    },
    "implement": {
        "context": "approach",
        "produces": "diff",
        "file": DIFF_NAME,
        "deposit": "diff",
        "past": "implemented",
    },
}


def _step_entry_in(record: dict, name: str) -> dict | None:
    """A step's standing entry in the record — its
    highest-attempt entry (flowrun's selection, shared
    with the prove binding)."""
    return _standing_entry(record, name)


def _producer_name(steps: list[dict], artefact: str) -> str | None:
    """The declared step that produces an artefact, or
    None: the brief resolution for an artefact the step
    does not itself need (implement's packet, when the
    approach stands as a recorded none)."""
    for step in steps:
        if artefact in step["produces"]:
            return step["name"]
    return None


def _resolve_input(
    root: Path,
    record: dict | None,
    artefact: str,
    source: str | None,
) -> tuple[str, dict, str]:
    """(state, info, block) for one input artefact, where
    ``source`` is the plan's word for where the artefact
    comes from (a seed, a producing step's name, a recorded
    none, or None when the step does not need it):

    - ``stands``: the producing step stands done in the
      record and its artefact stands in the tree — info
      carries its path and text;
    - ``none``: the recorded absence (the producer is off,
      by declaration or by its recorded skip);
    - ``seed``: the run is seeded with it — no artefact
      stands in the record for a seed;
    - ``not-owed``: the step does not need the artefact;
    - ``missing``: the record seals the artefact but the
      tree no longer holds it (info carries the path);
    - ``blocked``: the input does not stand and cannot be
      resolved — block is the plain-words reason (the
      producer awaits, failed, or has not run).
    """
    if source is None:
        return "not-owed", {}, ""
    if source == "seed":
        return "seed", {}, ""
    if source.startswith("none ("):
        return "none", {"note": source}, ""
    producer = source
    if record is None:
        return "blocked", {}, (
            f"the {artefact} the step needs comes from step "
            f"{producer!r}, which has not run in this run — "
            f"run that step first (gameright flow "
            f"{producer} --run <this run's id>), then this one"
        )
    entry = _step_entry_in(record, producer)
    if entry is None:
        return "blocked", {}, (
            f"the {artefact} the step needs comes from step "
            f"{producer!r}, which has not run in run "
            f"{record['run']} — run it first (gameright flow "
            f"{producer} --run {record['run']}), then this one"
        )
    state = entry.get("state")
    if state == "skipped":
        return "none", {"note": f"none ({producer} off)"}, ""
    if state == "awaiting":
        return "blocked", {}, (
            f"step {producer!r} stands awaiting in run "
            f"{record['run']} — its {artefact} is not "
            "deposited yet: complete that step first, then "
            "this one"
        )
    if state == "failed":
        return "blocked", {}, (
            f"step {producer!r} stands failed in run "
            f"{record['run']} — its {artefact} does not "
            "stand, and this step does not run on a failed "
            "step's missing product: the failure stands in "
            "the record; start a new run to run the pipeline "
            "again"
        )
    sealed = (entry.get("artefacts") or {}).get(artefact)
    if not sealed:
        return "blocked", {}, (
            f"step {producer!r} stands {state} in run "
            f"{record['run']} but seals no {artefact} "
            "artefact — the record does not carry the input "
            "this step needs"
        )
    path = root / sealed["path"]
    if not path.is_file():
        return "missing", {"path": sealed["path"]}, ""
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return "missing", {"path": sealed["path"]}, ""
    return "stands", {"path": sealed["path"], "text": text}, ""


def _resolve_inputs(
    root: Path,
    record: dict | None,
    steps: list[dict],
    plan_entry: dict,
    step: dict,
) -> tuple[dict, str, str]:
    """(inputs, missing, block): the step's context input
    resolved by the plan, plus — for implement with the
    approach standing as a recorded none — the packet
    resolved as the brief's other half, per the implement
    language. ``inputs`` maps artefact -> (state, info);
    ``missing`` names an artefact the record seals but the
    tree lost (a failed step); ``block`` is a refusal's
    reason (nothing is written)."""
    shape = STEP_SHAPES[step["name"]]
    context = shape["context"]
    sources = plan_entry["sources"]
    inputs: dict[str, tuple[str, dict]] = {}
    if context not in step["needs"]:
        inputs[context] = ("not-owed", {})
        state = "not-owed"
    else:
        state, info, block = _resolve_input(
            root, record, context, sources.get(context)
        )
        if block:
            return {}, "", block
        if state == "missing":
            return {}, context, ""
        inputs[context] = (state, info)
    if step["name"] == "implement" and state == "none":
        producer = _producer_name(steps, "packet")
        if producer is None:
            inputs["packet"] = ("not-owed", {})
        else:
            producer_step = next(
                item for item in steps if item["name"] == producer
            )
            source = (
                producer if producer_step["enabled"]
                else f"none ({producer} off)"
            )
            p_state, p_info, p_block = _resolve_input(
                root, record, "packet", source
            )
            if p_block:
                return {}, "", p_block
            if p_state == "missing":
                return {}, "packet", ""
            inputs["packet"] = (p_state, p_info)
    return inputs, "", ""


def _inputs_summary(inputs: dict) -> dict:
    """The record's form of the resolved inputs: each
    artefact's state and, where it stands, its path — the
    texts themselves stand in their files."""
    summary: dict[str, dict] = {}
    for artefact, (state, info) in inputs.items():
        entry: dict = {"state": state}
        if info.get("path"):
            entry["path"] = info["path"]
        if info.get("note"):
            entry["note"] = info["note"]
        summary[artefact] = entry
    return summary
