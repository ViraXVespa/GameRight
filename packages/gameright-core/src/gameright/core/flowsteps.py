"""The runnable Understand and Implement steps (issue #552, S4).

S3 made the first step run: ``gameright flow gather``
executes the gather under its two core arms and writes the
run record — the seam this slice stands on. The design
(§3) names Understand and Implement **agent steps**: U
consumes the task and the gather's packet and produces the
``approach`` artefact; I consumes the task and the approach
and produces the ``diff`` artefact. This slice makes both
run, under the same harness-side contract the gather's
agent arm proved:

- the step's language (resolved from the store, variant
  selection by declaration or experiment descriptor
  standing) is its execution surface;
- a first invocation writes the run record with the step
  *awaiting* — the assignment standing in the record: the
  task, the step's language text, its inputs (each input
  artefact's state and, where it stands, its path) and the
  produced artefact's contracted path;
- a completing invocation (``--approach FILE`` /
  ``--diff FILE``, or an injected executor in the tests)
  deposits the session's artefact, which the runner
  validates against the contract — a produced artefact
  stands at the path, non-empty — and seals into the
  record with its digest;
- a session that deposits nothing records a *failed* step
  — never a fabricated artefact, never a silent pass.

**Inputs are resolved from the record, by the plan.** The
check's plan names each need's source — a seed, an earlier
step, or a recorded none — and the runner honours exactly
that: a context artefact whose producer stands *done* in
the record is consumed from its sealed path; a producer
the declaration disables gives the recorded absence the
design's none-tolerances name (understand takes ``packet``
as none with gather off; implement takes ``approach`` as
none with understand off — and then, per the implement
language, the task and the packet are the whole brief, so
the packet is resolved as the brief's other half under the
same rules). A producer still *awaiting*, a producer
*failed*, or a producer that has not run in this run at
all refuses the invocation in plain words, naming the
remedy: the step's input does not stand, and the runner
does not invent it. An input artefact the record seals but
the tree no longer holds is a failed step, named — the
record and the tree disagree, and the run cannot proceed
on a vanished input.

A disabled step is recorded as skipped, with its why —
the recorded absence the steps that need it consume. A
step in a terminal state is not re-run under the same run;
an awaiting step is the one continuable state, and it
completes under the language it was assigned — a variant
changed since the assignment refuses, naming both.

Only agent steps run here: U and I are agent steps by the
design, and a declaration giving either another kind is
coherent for the check but has no runner in the core — the
refusal names the form, as the gather's does for its
unarmed forms. The Prove binding is S5; the benchmark
matrix is S6.

The one exception to the terminal-state rule is the
corrective re-entry (issue #611): when the run's prove
step stands done with a FAIL verdict over a diff that
stood, ``flow implement`` admits exactly one re-entry
— the implement step's attempt 2, under the same run —
with the correction its own act in the record, the
failed verdicts among the re-entered step's inputs,
and the bound structural (the record's corrections
list holds at most one entry). The first attempt's
entry is never rewritten; a second failure is terminal.

MCP classification: ``flow understand`` and
``flow implement`` are **write** — each executes a step
and writes the record; MCP refuses both.
"""
from __future__ import annotations

import hashlib
from datetime import datetime, timezone
from pathlib import Path

from .flowcheck import (
    _declaration_path,
    _experiment,
    _refuse_experiment,
    language_ref,
    read_flow,
)
from .flowrun import (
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
from .found import _clip, _rel
from .statuspacket import _iso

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


# ---------------------------------------------------------------------------
# input resolution — what the plan promises, read against the record.
# ---------------------------------------------------------------------------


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


def _input_lines(inputs: dict) -> list[str]:
    """The resolved inputs rendered for the assignment and
    the verdict: each artefact beside its state."""
    lines: list[str] = []
    for artefact, (state, info) in inputs.items():
        if state == "stands":
            lines.append(f"  input {artefact}: stands at {info['path']}")
        elif state == "none":
            lines.append(
                f"  input {artefact}: {info.get('note', 'none')}"
                " — the recorded absence"
            )
        elif state == "seed":
            lines.append(
                f"  input {artefact}: seeded by the declaration "
                "(no artefact stands in the record for a seed)"
            )
        else:
            lines.append(
                f"  input {artefact}: not owed — the step's "
                "declaration does not name it among its needs"
            )
    return lines


# ---------------------------------------------------------------------------
# the corrective edit — the run's one re-entry (issue #611).
# ---------------------------------------------------------------------------


def _correction_of(record: dict) -> dict | None:
    """The run's correction entry, if one stands: the
    record's corrections list holds at most one — the
    bound is structural."""
    corrections = record.get("corrections") or []
    return corrections[0] if corrections else None


def _open_correction(record: dict, prove_entry: dict, moment: datetime) -> dict:
    """Open the run's corrective edit: its own act in the
    record, written when the re-entry opens — what it
    answers named from the sealed prove attempt-1 entry
    (the verdict, its classes, its verdicts artefact)."""
    verdicts = (prove_entry.get("artefacts") or {}).get("verdicts") or {}
    entry = {
        "act": "corrective-edit",
        "at": _iso(moment),
        "implement_attempt": 2,
        "state": "open",
        "answers": {
            "step": "prove",
            "prove_attempt": _attempt_of(prove_entry),
            "outcome": prove_entry.get("outcome"),
            "failed_classes": list(
                prove_entry.get("failed_classes") or []
            ),
            "verdicts": {
                "path": verdicts.get("path"),
                "sha256": verdicts.get("sha256"),
                "bytes": verdicts.get("bytes"),
            },
        },
    }
    record.setdefault("corrections", []).append(entry)
    return entry


def _seal_correction(root: Path, record: dict, new_diff_text: str) -> None:
    """Complete the open correction when the re-entered
    implement seals: what was edited, read out of the two
    diffs by the change-set reader — the paths the
    corrected diff adds, drops, and keeps against the
    failed attempt's diff."""
    entry = _correction_of(record)
    if entry is None or entry.get("state") != "open":
        return
    first = next(
        (
            item for item in record["steps"]
            if item.get("step") == "implement" and _attempt_of(item) == 1
        ),
        None,
    )
    old_text: str | None = None
    if first is not None:
        sealed = (first.get("artefacts") or {}).get("diff") or {}
        path = sealed.get("path")
        if path and (root / path).is_file():
            old_text = (root / path).read_text(
                encoding="utf-8", errors="replace"
            )
    new_paths, _statuses = _diff_change_set(new_diff_text)
    if old_text is None:
        entry["edited"] = {
            "added": new_paths, "dropped": [], "kept": [],
        }
        entry["edited_note"] = (
            "the first attempt's diff could not be read "
            "back, so the footprint names the corrected "
            "diff's paths as added"
        )
    else:
        old_paths, _statuses = _diff_change_set(old_text)
        entry["edited"] = {
            "added": [p for p in new_paths if p not in old_paths],
            "dropped": [p for p in old_paths if p not in new_paths],
            "kept": [p for p in new_paths if p in old_paths],
        }
    entry["state"] = "sealed"


def _unseal_correction(record: dict, problem: str) -> None:
    """Complete the open correction as unsealed: the
    re-entered implement recorded failed, so no edit
    stands — the record says so, and the bound is spent
    either way."""
    entry = _correction_of(record)
    if entry is not None and entry.get("state") == "open":
        entry["state"] = "unsealed"
        entry["detail"] = problem


def _admit_reentry(
    record: dict, existing: dict, step_name: str, run_id: str | None
) -> tuple[bool, tuple | None]:
    """(admitted, refusal): whether a terminal implement
    entry opens the run's one corrective re-entry. The
    trigger is a verdict — the standing prove entry done
    with outcome FAIL over a diff that stood — and the
    bound is one. Every other state refuses, its words
    naming why no re-entry stands open."""
    def refuse(text: str) -> tuple[bool, tuple]:
        return False, _refusal(
            [f"flow {step_name} refused — {text}"],
            {"state": "unverified", "error": "already-recorded",
             "step": step_name, "run": run_id},
        )

    correction = _correction_of(record)
    if correction is not None:
        return refuse(
            f"run {run_id}'s one corrective edit already "
            f"stands in the record (state: "
            f"{correction.get('state')}): the bound is "
            "one — a run gets one corrective edit, and no "
            "second re-entry opens. Start a new run to "
            "implement again."
        )
    if existing["state"] != "done" or _attempt_of(existing) != 1:
        return refuse(
            f"run {run_id} already records its "
            f"{step_name} as {existing['state']}: a step "
            "in a terminal state is not re-run under the "
            "same run, and the corrective edit answers a "
            "prove verdict on a completed implement — this "
            "run's implement never completed. Start a new "
            "run to run it again."
        )
    prove = _step_entry_in(record, "prove")
    if prove is None:
        return refuse(
            f"run {run_id} already records its implement "
            "as done, and no re-entry stands open: the "
            "run's prove step has not run, and the "
            "corrective edit answers a failed prove "
            f"verdict — run prove first (gameright flow "
            f"prove --run {run_id}); if its verdict is "
            "FAIL, this command opens the re-entry."
        )
    if prove["state"] != "done":
        return refuse(
            f"run {run_id} already records its implement "
            f"as done, and the prove step stands "
            f"{prove['state']} in the record: a step's "
            "harness state is not a verdict, and the "
            "corrective edit answers a verdict. Start a "
            "new run to run the pipeline again."
        )
    outcome = prove.get("outcome")
    if outcome == "PASS":
        return refuse(
            f"run {run_id} already records its implement "
            "as done, and the prove verdict stands PASS: "
            "there is no failed verdict to answer, and no "
            "re-entry opens. Start a new run to implement "
            "again."
        )
    if outcome != "FAIL":
        return refuse(
            f"run {run_id} already records its implement "
            f"as done, and the prove verdict stands "
            f"{outcome}: nothing was judged, so there is "
            "no failed verdict to answer, and no re-entry "
            "opens. Start a new run to implement again."
        )
    diff_input = (prove.get("inputs") or {}).get("diff") or {}
    if diff_input.get("state") != "stands":
        return refuse(
            f"run {run_id} already records its implement "
            "as done, and the failed prove verdict judged "
            "no implement diff (its diff input stood as "
            f"{diff_input.get('state', 'not owed')} — a "
            "baseline capture over the unchanged tree): "
            "it answers to no implement attempt, so there "
            "is nothing to re-enter. Start a new run to "
            "implement again."
        )
    return True, None


# ---------------------------------------------------------------------------
# the run — one agent step, under its language.
# ---------------------------------------------------------------------------


def _refusal(lines: list[str], fields: dict) -> tuple[str, list[str], dict, None]:
    return "FAIL", lines, fields, None


def _fail_step(
    root: Path,
    record: dict,
    step: dict,
    moment: datetime,
    problem: str,
    inputs: dict | None = None,
    attempt: int = 1,
) -> tuple[str, list[str], dict, dict]:
    """Record a failed step and render it: a step that
    cannot complete is a failed step in the record — never
    a fabricated artefact, never a silent pass. A failed
    re-entered implement completes the run's correction
    as unsealed: no edit stands."""
    name = step["name"]
    extra = {"inputs": _inputs_summary(inputs)} if inputs else None
    _set_entry(
        record,
        _step_entry(
            step, "agent", "failed", moment, problem, None, extra,
            attempt=attempt,
        ),
    )
    if name == "implement" and attempt >= 2:
        _unseal_correction(record, problem)
    write_problem = _write_record(root, record)
    lines = [
        f"flow {name}: FAIL — the {name} step could not "
        f"complete (run {record['run']}, tree {root})",
        f"  {name} — FAILED: {problem}",
        f"record: {_rel(root, _record_path(root, record['run']))} "
        "— the failure stands in the record as a failed "
        "step; no artefact was fabricated.",
    ]
    if write_problem:
        lines.append(f"  and the record itself: {write_problem}")
    return "FAIL", lines, {
        "state": "failed", "run": record["run"], "step": name,
        "error": "step-incomplete",
    }, record


def _assignment_lines(
    root: Path, record: dict, step: dict, inputs: dict,
    artefact_rel: str, answers: dict | None = None,
) -> list[str]:
    """The awaiting step rendered: the assignment a driver
    agent acts on — its language's reference, the task, its
    inputs beside their states, the contracted artefact
    path, and the completing form. The language text itself
    stands in the record (and, for a bundled language,
    under doc skills)."""
    name = step["name"]
    shape = STEP_SHAPES[name]
    produced = shape["produces"]
    lines = [
        f"flow {name}: the {name} step is assigned — run "
        f"{record['run']} stands awaiting its {produced} "
        f"(tree {root})",
        f"  {name} — agent step, language "
        f"{language_ref(step)}: run the one {name} its "
        "language describes over the task and its inputs, "
        f"and deposit the {produced} at the contracted path.",
        f"  task: {_clip(record['task'], 240)}",
    ]
    if answers is not None:
        classes = ", ".join(answers.get("failed_classes") or [])
        lines.append(
            "  CORRECTIVE RE-ENTRY (attempt 2): this "
            "assignment is the run's one corrective edit, "
            "answering prove attempt 1's FAIL verdict"
            + (f" (failed classes: {classes})" if classes else "")
            + " — the failed verdicts stand among the "
            "inputs. Make the one correction inside the "
            "approach's scope; the task, the approach and "
            "the packet may not be rewritten. There is no "
            "second re-entry: if prove fails again, the "
            "run is done."
        )
    lines.extend([
        *_input_lines(inputs),
        f"  {produced} artefact: {artefact_rel} — the step "
        f"completes when a non-empty {produced} stands there.",
        f"  complete it with: gameright flow {name} --run "
        f"{record['run']} --{shape['deposit']} <the "
        f"{produced} file>",
        f"record: {_rel(root, _record_path(root, record['run']))} "
        "— the assignment and the language text stand in "
        "the record.",
    ])
    return lines


def execute_step(
    root: Path,
    declaration: Path,
    *,
    step_name: str,
    task: str,
    run_id: str | None = None,
    moment: datetime | None = None,
    experiment: tuple | None = None,
    agent_executor=None,
) -> tuple[str, list[str], dict, dict | None]:
    """(status, lines, fields, record): run the declared
    understand or implement step once, writing the run
    record. ``agent_executor`` is the session seam: a
    callable taking the assignment (a dict naming the
    task, the language text, the resolved inputs with
    their texts, and the artefact path) and doing the
    session's half — depositing the artefact at the
    contracted path. The CLI's executor is the
    --approach/--diff deposit; the tests inject stubs."""
    moment = moment or datetime.now(timezone.utc)
    root = Path(root)
    shape = STEP_SHAPES[step_name]
    produced = shape["produces"]
    shown = _clip(str(declaration), 160)
    found, detail = read_flow(declaration, root, moment, experiment)
    if found.status == "FAIL":
        return "FAIL", list(found.lines), dict(found.fields), None
    steps = detail["steps"]
    by_name = {step["name"]: step for step in steps}
    step = by_name.get(step_name)
    if step is None:
        return _refusal(
            [
                f"flow {step_name} refused — the declaration "
                f"at {shown} declares no step named "
                f"{step_name!r}, so there is no "
                f"{step_name[0].upper() + step_name[1:]} step "
                "to run. Declare it in the shipped form "
                "(kind: agent, with its language — "
                "flow-understand / flow-implement in the "
                "bundled store), or run the pipeline's steps "
                "by their own programmes."
            ],
            {"state": "unverified", "error": f"no-{step_name}-step",
             "step": step_name, "declaration": shown},
        )
    plan_entry = next(
        entry for entry in detail["plan"] if entry["step"]["name"] == step_name
    )
    if run_id is not None and not _RUN_ID_RE.match(run_id):
        return _refusal(
            [
                f"flow {step_name} refused — run id "
                f"{run_id!r} is not a plain name (letters, "
                "digits, dashes, dots, underscores, opening "
                "with a letter or digit): a run id names a "
                "directory under flow-runs/, and nothing else."
            ],
            {"state": "unverified", "error": "bad-run-id",
             "step": step_name},
        )
    record: dict | None = None
    existing: dict | None = None
    attempt = 1
    if run_id is not None:
        record, problem = read_record(root, run_id)
        if problem:
            return _refusal(
                [f"flow {step_name} refused — {problem}"],
                {"state": "unverified", "error": "record-unreadable",
                 "step": step_name, "run": run_id},
            )
    if record is not None:
        if record.get("task") != task:
            return _refusal(
                [
                    f"flow {step_name} refused — run {run_id} "
                    "stands for a different task than the one "
                    "named: a run is one task's run. Name the "
                    "run's task, or start a new run for this "
                    "one."
                ],
                {"state": "unverified", "error": "task-mismatch",
                 "step": step_name, "run": run_id},
            )
        existing = _step_entry_in(record, step_name)
        if existing is not None and existing["state"] == "awaiting":
            attempt = _attempt_of(existing)
            if existing.get("language") != language_ref(step):
                return _refusal(
                    [
                        f"flow {step_name} refused — run "
                        f"{run_id} stands awaiting its "
                        f"{step_name} under language "
                        f"{existing.get('language')!r}, and "
                        "the declaration now resolves "
                        f"{language_ref(step)!r}: the run was "
                        "assigned under the language it "
                        "names. Complete it under that "
                        "language, or start a new run."
                    ],
                    {"state": "unverified",
                     "error": "language-changed",
                     "step": step_name, "run": run_id},
                )
        elif (
            existing is not None
            and step_name == "implement"
            and not plan_entry["skipped"]
        ):
            admitted, refusal = _admit_reentry(
                record, existing, step_name, run_id
            )
            if refusal is not None:
                return refusal
            attempt = 2
        elif existing is not None:
            return _refusal(
                [
                    f"flow {step_name} refused — run {run_id} "
                    f"already records its {step_name} as "
                    f"{existing['state']}: a step in a "
                    "terminal state is not re-run under the "
                    "same run. Start a new run to run it again."
                ],
                {"state": "unverified", "error": "already-recorded",
                 "step": step_name, "run": run_id},
            )
    if not plan_entry["skipped"] and step["kind"] != "agent":
        form = (
            f"a harness step with impl {step['impl']!r}"
            if step["kind"] == "harness"
            else f"a {step['kind']} step"
        )
        return _refusal(
            [
                f"flow {step_name} refused — the {step_name} "
                f"step at {shown} is declared as {form}, "
                "which is not the agent form the design "
                "gives this step (kind: agent, driven by "
                "its language). The declaration is coherent "
                "— flow check passes it — but the core "
                "ships its runner for the agent form alone, "
                "and a step the harness cannot run is not "
                "run by invention."
            ],
            {"state": "unverified", "error": "no-runner-for-form",
             "step": step_name, "declaration": shown},
        )
    inputs: dict = {}
    missing = ""
    if not plan_entry["skipped"]:
        inputs, missing, block = _resolve_inputs(
            root, record, steps, plan_entry, step
        )
        if block:
            return _refusal(
                [f"flow {step_name} refused — {block}"],
                {"state": "unverified", "error": "input-not-standing",
                 "step": step_name, "run": run_id},
            )
    if record is None:
        run_id = run_id or new_run_id(root, moment)
        record = {
            "run": run_id,
            "declaration": shown,
            "tree": str(root),
            "task": task,
            "started": _iso(moment),
            "steps": [],
        }
    if attempt >= 2:
        # The corrective re-entry (issue #611): the edit
        # opens as its own act in the record, and the
        # failed verdicts join the step's declared inputs
        # as a named additional input — the session sees
        # exactly what failed.
        prove_entry = _step_entry_in(record, "prove")
        if _correction_of(record) is None and prove_entry is not None:
            _open_correction(record, prove_entry, moment)
        v_state, v_info, v_block = _resolve_input(
            root, record, "verdicts", "prove"
        )
        if v_block:
            return _refusal(
                [f"flow {step_name} refused — {v_block}"],
                {"state": "unverified", "error": "input-not-standing",
                 "step": step_name, "run": run_id},
            )
        if v_state == "missing":
            missing = "verdicts"
        inputs["verdicts"] = (v_state, v_info)
    if missing:
        return _fail_step(
            root, record, step, moment,
            f"the {missing} artefact the record seals for "
            f"this step's input does not stand in the tree "
            "any more — the record and the tree disagree, "
            "and the step does not run on a vanished input",
            inputs, attempt=attempt,
        )
    if plan_entry["skipped"]:
        detail_text = f"the declaration disables the {step_name} step"
        if step["why"]:
            detail_text += f" — why: {step['why']}"
        detail_text += (
            f"; the {produced} stands as a recorded absence "
            "for the steps that need it"
        )
        _set_entry(
            record,
            _step_entry(step, None, "skipped", moment, detail_text),
        )
        problem = _write_record(root, record)
        if problem:
            return _refusal(
                [f"flow {step_name}: FAIL — {problem}"],
                {"state": "failed", "error": "record-unwritable",
                 "step": step_name, "run": run_id},
            )
        lines = [
            f"flow {step_name}: the {step_name} step is "
            f"SKIPPED in the declaration at {shown} — it "
            f"does not run, and the skip stands in the run "
            f"record (run {run_id}, tree {root})",
            f"  {step_name} — SKIPPED (enabled: false)"
            + (f" — why: {step['why']}" if step["why"] else ""),
            f"record: {_rel(root, _record_path(root, run_id))} "
            f"— the {produced} stands as a recorded absence "
            "for the steps that need it.",
        ]
        return "PASS", lines, {
            "state": "skipped", "run": run_id, "step": step_name,
            "declaration": shown,
        }, record
    return _run_agent_step(
        root, record, step, task, moment, existing, inputs,
        agent_executor, attempt=attempt, steps=steps,
    )


def _run_agent_step(
    root: Path,
    record: dict,
    step: dict,
    task: str,
    moment: datetime,
    existing: dict | None,
    inputs: dict,
    agent_executor,
    attempt: int = 1,
    steps: list | None = None,
) -> tuple[str, list[str], dict, dict]:
    name = step["name"]
    shape = STEP_SHAPES[name]
    produced = shape["produces"]
    run_id = record["run"]
    artefact_path = run_dir(root, run_id) / _attempt_artefact_name(
        shape["file"], attempt
    )
    artefact_rel = _rel(root, artefact_path)
    correction = _correction_of(record) if attempt >= 2 else None
    answers = correction.get("answers") if correction else None
    reentry_marker = None
    if answers is not None:
        answered = answers.get("verdicts") or {}
        reentry_marker = {
            "answers": {
                "path": answered.get("path"),
                "sha256": answered.get("sha256"),
            }
        }
    if (
        existing is not None
        and existing["state"] == "awaiting"
        and _attempt_of(existing) == attempt
        and agent_executor is None
    ):
        return "INFO", _assignment_lines(
            root, record, step, inputs, artefact_rel, answers
        ), {
            "state": "awaiting", "run": run_id, "step": name,
            "language": language_ref(step),
        }, record
    language_text, problem = _language_text(root, step, steps)
    if problem:
        return _fail_step(
            root, record, step, moment, problem, inputs,
            attempt=attempt,
        )
    assignment = {
        "task": task,
        "step": name,
        "language": language_ref(step),
        "language_text": language_text,
        "inputs": {
            artefact: {
                "state": state,
                "path": info.get("path"),
                "text": info.get("text"),
            }
            for artefact, (state, info) in inputs.items()
        },
        "artefact": artefact_rel,
        "artefact_path": artefact_path,
        "run": run_id,
        "root": root,
        "attempt": attempt,
    }
    if answers is not None:
        assignment["reentry"] = {"answers": answers}
    if agent_executor is None:
        extra = {
            "assignment": {
                "language": language_ref(step),
                "language_text": language_text,
                "artefact": artefact_rel,
                "inputs": _inputs_summary(inputs),
            },
            "inputs": _inputs_summary(inputs),
        }
        if reentry_marker is not None:
            extra["reentry"] = reentry_marker
        _set_entry(
            record,
            _step_entry(
                step, "agent", "awaiting", moment,
                "the assignment stands: the task, the "
                "step's language and its resolved inputs "
                "are recorded here, and the "
                f"{produced} artefact is owed at "
                f"{artefact_rel}",
                {},
                extra,
                attempt=attempt,
            ),
        )
        write_problem = _write_record(root, record)
        if write_problem:
            return _refusal(
                [f"flow {name}: FAIL — {write_problem}"],
                {"state": "failed", "error": "record-unwritable",
                 "step": name, "run": run_id},
            )
        return "INFO", _assignment_lines(
            root, record, step, inputs, artefact_rel, answers
        ), {
            "state": "awaiting", "run": run_id, "step": name,
            "language": language_ref(step),
        }, record
    failure = ""
    try:
        artefact_path.parent.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        failure = (
            f"the run's home ({_rel(root, artefact_path.parent)}) "
            f"cannot be created: {exc.strerror or exc}"
        )
    if not failure:
        try:
            agent_executor(assignment)
        except Exception as exc:  # the session is another agent's work
            failure = _clip(str(exc), 200) or type(exc).__name__
    data = b""
    if not failure:
        if not artefact_path.is_file():
            failure = (
                f"the agent session produced no {produced} "
                f"artefact at {artefact_rel} — the step's "
                f"contract is a {produced} standing at that "
                f"path; a {name} that deposits nothing has "
                f"not {shape['past']}"
            )
        else:
            data = artefact_path.read_bytes()
            if not data.strip():
                failure = (
                    f"the {produced} artefact at "
                    f"{artefact_rel} is empty — an empty "
                    f"{produced} satisfies the step's "
                    "contract for nothing"
                )
    if failure:
        return _fail_step(
            root, record, step, moment, failure, inputs,
            attempt=attempt,
        )
    digest = hashlib.sha256(data).hexdigest()
    artefacts = {
        produced: {
            "path": artefact_rel,
            "sha256": digest,
            "bytes": len(data),
        }
    }
    done_extra: dict = {"inputs": _inputs_summary(inputs)}
    if reentry_marker is not None:
        done_extra["reentry"] = reentry_marker
    _set_entry(
        record,
        _step_entry(
            step, "agent", "done", moment,
            f"the agent session's {produced} stands at "
            "the contracted path and satisfies the step's "
            "contract (present, non-empty)",
            artefacts,
            done_extra,
            attempt=attempt,
        ),
    )
    if attempt >= 2 and name == "implement":
        _seal_correction(
            root, record, data.decode("utf-8", errors="replace")
        )
    write_problem = _write_record(root, record)
    if write_problem:
        return _refusal(
            [f"flow {name}: FAIL — {write_problem}"],
            {"state": "failed", "error": "record-unwritable",
             "step": name, "run": run_id},
        )
    headline = (
        f"flow {name}: PASS — the {name} step ran its "
        f"agent form (run {run_id}, tree {root})"
    )
    if attempt >= 2:
        headline += (
            " on its second attempt — the corrective "
            "re-entry answering prove attempt 1's FAIL "
            "verdict"
        )
    lines = [
        headline,
        f"  language: {language_ref(step)}",
        *_input_lines(inputs),
        f"  {produced}: {artefact_rel} ({len(data)} bytes, "
        f"sha256 {digest})",
        f"record: {_rel(root, _record_path(root, run_id))} "
        f"— the {produced} stands as the run's {produced} "
        "artefact for the steps that need it.",
    ]
    fields: dict = {
        "state": "done", "run": run_id, "step": name,
        "language": language_ref(step), produced: artefact_rel,
        "sha256": digest, "bytes": len(data),
    }
    if attempt >= 2:
        fields["attempt"] = attempt
    return "PASS", lines, fields, record


# ---------------------------------------------------------------------------
# the handlers.
# ---------------------------------------------------------------------------


class _DepositProblem(Exception):
    """The deposit could not be made; its words are the
    failed step's detail."""


def _deposit_executor(shown_path: str, produced: str):
    """The CLI's agent executor: deposit the artefact file
    the agent session produced at the contracted path."""
    source = Path(shown_path).expanduser()

    def deposit(assignment: dict) -> None:
        try:
            data = source.read_bytes()
        except OSError as exc:
            raise _DepositProblem(
                f"the deposited {produced} at {shown_path} "
                f"could not be read ({exc.strerror or exc}) "
                f"— the {assignment['step']} step completes "
                f"on a {produced} file that stands"
            ) from exc
        target: Path = assignment["artefact_path"]
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)

    return deposit


def _run_step_handler(ctx, step_name: str) -> tuple[str, dict]:
    """The shared handler shape for the two step commands:
    the declaration, the experiment, the task, the deposit
    — then the runner."""
    shape = STEP_SHAPES[step_name]
    declaration, root = _declaration_path(ctx)
    if declaration is None:
        ctx.out.line(
            f"flow {step_name}: no flow is declared for "
            "this tree — no --config named a declaration, "
            f"and design/flow.yaml does not stand in {root}. "
            f"There is no {step_name} step to run. Declare "
            "the tree's pipeline in design/flow.yaml first "
            "(flow check reads it), then run its steps."
        )
        return "FAIL", {"error": "no-declaration", "state": "unverified"}
    exp_shown, overrides, arms, exp_problems = _experiment(ctx)
    if exp_problems:
        return _refuse_experiment(ctx, f"flow {step_name}", exp_shown, exp_problems)
    experiment = (
        (exp_shown, overrides, arms) if exp_shown is not None else None
    )
    run_arg = str(getattr(ctx.args, "run", "") or "")
    task, problem = _task(ctx, root, run_arg)
    if problem:
        ctx.out.line(f"flow {step_name} refused — {problem}")
        return "FAIL", {"error": "no-task", "state": "unverified"}
    deposit_arg = str(getattr(ctx.args, shape["deposit"], "") or "")
    agent_executor = (
        _deposit_executor(deposit_arg, shape["produces"])
        if deposit_arg else None
    )
    status, lines, fields, _record = execute_step(
        root,
        declaration,
        step_name=step_name,
        task=task,
        run_id=run_arg or None,
        experiment=experiment,
        agent_executor=agent_executor,
    )
    ctx.out.extend(lines)
    return status, fields


def flow_understand(ctx) -> tuple[str, dict]:
    """Handler for ``gameright flow understand``."""
    return _run_step_handler(ctx, "understand")


def flow_implement(ctx) -> tuple[str, dict]:
    """Handler for ``gameright flow implement``."""
    return _run_step_handler(ctx, "implement")
