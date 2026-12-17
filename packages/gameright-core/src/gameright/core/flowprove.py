"""The runnable Prove step (issue #552, S5): the P binding.

S1 declared the step, S2 bound its language, S3–S4 made the
steps before it run. This slice makes the last step run:
``gameright flow prove`` executes the declared prove step
behind its contract, binding directly to #545's prove-cases
machinery — the interim binding the design named is
unnecessary, because #545's runner, verdict ledger and
derivation have all landed.

The design (§3) names P a **harness** step: its verdicts
come from the judging harness, so they stay comparable and
stamped — the agent's judgement inside P is limited to the
corrective edit its language names. That re-entry is built
(issue #611, in flowsteps and the run record): a prove
step completed with a FAIL verdict opens the run's one
corrective edit — an implement re-entry — and this binding
then runs its second attempt over the re-entered diff,
under the same binding and the same selection rule; a
second FAIL is terminal for the run. The binding itself
does not change for the loop. Two registered
implementations stand behind the contract, and the record
names which one ran (the flow-prove language's first
point):

- **prove-cases** — the cases binding. Selection is by the
  change, and the change is the run's own ``diff``
  artefact: the changed paths (and the deletion/rename
  statuses a path pattern cannot see) are read out of the
  patch the implement step sealed, the case universe
  (declared ∪ derived, #545 S4) is routed over them by the
  shipped ``plan_cases``, the selected cases run through
  the shipped ``execute_cases``, and every verdict lands
  in the tree's verdict ledger under the judging install's
  name. With the diff standing as a recorded none
  (implement off) — or with a declaration that names no
  diff among the step's needs — there is no change to
  select over, and the run is the design's baseline
  capture: every live case in the universe runs, the
  skipped and disabled recorded with their standing.
- **prove-umbrella** — the interim binding, kept because
  the declaration still admits it: the ``prove prove``
  umbrella over the tree's ruleset and cases, selected
  over the working tree the way the umbrella itself
  selects, its case verdicts landing in the same ledger
  — plus the landing check at the finish, the interim
  binding's second half (#552 §3; the half S5 carried as
  a named remainder, bound by issue #658): when the tree
  carries a landing declaration — resolved exactly as
  ``status landing-check`` resolves its own — the step
  runs that gate over the tree after the umbrella, and
  the step's verdict composes both halves: each half's
  RESULT stands on the record, and a FAIL in either
  fails the step with the failing half named. A tree
  with no landing declaration runs the umbrella alone,
  and the record names the absence plainly — no landing
  verdict is fabricated over a tree that declares
  nothing, and a declaration that cannot be read or
  cannot run stands as the landing half's FAIL, never
  its pass.

**The verdicts artefact is read back from the ledger.**
The step's product (``flow-runs/<run-id>/verdicts.md``)
does not transcribe the runner's in-memory outcomes: after
the run, the step reads the ledger and takes each run
case's latest row — the verdict, its failure classes, its
judge kind and the judging install's stamp — so the
record's outcome and the ledger's standing verdict are the
same fact read twice, never two copies that can drift.
Verdicts the runner could not record (no judging install
can be named, the ledger cannot be written) are not
verdicts: the step records a *failed* step naming the
problem, and no artefact is fabricated over them. The
artefact also carries the coverage read's four zeros
(uncovered areas, unrouted cases, unproved cases,
unreached shot states) taken after the run — the state
the run leaves the tree in — or the coverage read's own
plain statement when it cannot be read.

A tree with no prove setup is a completed step with an
honest outcome: the machinery reports no case universe,
the artefact records exactly that, and the outcome reads
**UNPROVED** — unproved is a verdict, not a crash, and a
run that selected nothing to judge reads UNPROVED the
same way. Cases failing or unrunnable read **FAIL** with
their failure classes; a run whose judged cases all stand
PASS (skips recorded beside them) reads **PASS**.

The step runs in one invocation — a harness step has no
session to await — and a prove attempt in a run's record
is terminal, as its neighbours' are: the one second
attempt is the corrective edit's rerun (#611), admitted
only when the sealed re-entered implement stands in the
record, and denominated attempt 2 with its own verdicts
artefact (`verdicts.2.md`) beside attempt 1's. A disabled prove is
recorded as skipped with its why, and the finish reads
unproved on its face: a pipeline that ends at implement
never reads as proved.

The prove toolset is an optional install beside core (the
caseexec Godot rule): the binding imports it lazily, and
an install without it records a failed step in plain
words, never a traceback.

MCP classification: ``flow prove`` is **write** — it
executes a step, runs the tree's cases and writes the
record; MCP refuses it.
"""
from __future__ import annotations

import hashlib
import importlib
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
from .flowsteps import _input_lines, _inputs_summary, _resolve_input
from .found import _clip, _git, _rel, git_stand_down
from .statuslanding import LANDING_REL, run_landing_check
from .statuspacket import (
    DEFAULT_REQUESTER,
    _iso,
    load_config,
    resolve_watch,
)
from .statusreport import _resolve

VERDICTS_NAME = "verdicts.md"
PROVE_IMPLS = ("prove-cases", "prove-umbrella")


def _prove_toolset() -> tuple[dict | None, str]:
    """(modules, problem): #545's machinery, lazily — the
    prove toolset is an optional install beside core, never
    a hard dependency. The mapping names the pieces the
    binding consumes; an install without the toolset gives
    the plain-words problem the failed step records."""
    try:
        caserunner = importlib.import_module("gameright.prove.caserunner")
        caseledger = importlib.import_module("gameright.prove.caseledger")
        casederive = importlib.import_module("gameright.prove.casederive")
        casecoverage = importlib.import_module("gameright.prove.casecoverage")
        ruleset = importlib.import_module("gameright.prove.ruleset")
        diffprove = importlib.import_module("gameright.prove.diffprove")
    except ImportError:
        return None, (
            "the prove step binds to the gameright-prove "
            "toolset (its case runner, verdict ledger and "
            "coverage read), which is not installed for "
            "this Python — the step did not run"
        )
    return {
        "plan_cases": caserunner.plan_cases,
        "execute_cases": caserunner.execute_cases,
        "read_ledger": caseledger.read_ledger,
        "latest_by_case": caseledger.latest_by_case,
        "ledger_file": caseledger.PROVE_LEDGER_FILE,
        "case_universe": casederive.case_universe,
        "prove_coverage": casecoverage.prove_coverage,
        "prove_ruleset": ruleset.prove_ruleset,
        "prove_diff": diffprove.prove_diff,
    }, ""


def _step_entry_in(record: dict, name: str) -> dict | None:
    """A step's standing entry in the record — its
    highest-attempt entry (flowrun's selection, shared
    with the step runners)."""
    return _standing_entry(record, name)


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
    """Record a failed prove step and render it: a step
    that cannot complete is a failed step in the record —
    never a fabricated verdicts artefact, never a silent
    pass."""
    extra = {"inputs": _inputs_summary(inputs)} if inputs else None
    _set_entry(
        record,
        _step_entry(
            step, step["impl"], "failed", moment, problem, None,
            extra, attempt=attempt,
        ),
    )
    write_problem = _write_record(root, record)
    lines = [
        "flow prove: FAIL — the prove step could not "
        f"complete (run {record['run']}, tree {root})",
        f"  prove — FAILED: {problem}",
        f"record: {_rel(root, _record_path(root, record['run']))} "
        "— the failure stands in the record as a failed "
        "step; no verdicts were fabricated.",
    ]
    if write_problem:
        lines.append(f"  and the record itself: {write_problem}")
    return "FAIL", lines, {
        "state": "failed", "run": record["run"], "step": "prove",
        "error": "step-incomplete",
    }, record


def _coverage_state(tools: dict, root: Path) -> tuple[str, dict]:
    """(line, zeros): the coverage read's four zeros after
    the run, in one line — or the read's own plain
    statement when the coverage cannot be read (its fields
    name the unverified reason, and the artefact carries
    that instead of invented zeros)."""
    found = tools["prove_coverage"](root)
    fields = found.fields
    if "unverified" in fields or "uncovered" not in fields:
        reason = fields.get("unverified") or found.status.lower()
        return f"coverage: unverified ({reason})", {}
    zeros = {
        "uncovered": fields["uncovered"],
        "unrouted": fields["unrouted"],
        "unproved": fields["unproved"],
        "unreached": fields["shot_unreached"],
    }
    line = (
        "coverage (four zeros): "
        f"uncovered areas {zeros['uncovered']}, "
        f"unrouted cases {zeros['unrouted']}, "
        f"unproved cases {zeros['unproved']}, "
        f"unreached shot states {zeros['unreached']}"
    )
    return line, zeros


def _verdicts_text(
    record: dict,
    binding: str,
    change_line: str,
    case_lines: list[str],
    coverage_line: str,
    outcome: str,
    attempt: int = 1,
) -> str:
    """The verdicts artefact's text: the run's facts — the
    binding that ran, the change selected over, every
    case's verdict as read back from the ledger, the
    coverage state, and the outcome word. No instant and
    no digest stand in the text; those are the record's
    facts. A rerun's artefact names its attempt and what
    it answers, on its face."""
    lines = [
        "# Prove verdicts",
        f"task: {record['task'].strip()}",
        f"binding: {binding}",
    ]
    if attempt >= 2:
        lines.append(
            f"attempt: {attempt} — the corrective edit's "
            "rerun, answering attempt 1's FAIL verdict"
        )
    lines += [
        change_line,
        "",
        *case_lines,
        "",
        coverage_line,
        f"outcome: {outcome}",
    ]
    return "\n".join(lines) + "\n"


def execute_prove(
    root: Path,
    declaration: Path,
    *,
    task: str,
    run_id: str | None = None,
    moment: datetime | None = None,
    experiment: tuple | None = None,
    registry=None,
    judge=None,
    timeout: int = 120,
    toolset: dict | None = None,
) -> tuple[str, list[str], dict, dict | None]:
    """(status, lines, fields, record): run the declared
    prove step once, writing the run record. ``judge`` and
    ``toolset`` are the test seams: the judging install the
    case runner stamps its rows with (derived from the
    install at run time when not given), and #545's
    machinery itself (imported lazily when not given)."""
    moment = moment or datetime.now(timezone.utc)
    root = Path(root)
    shown = _clip(str(declaration), 160)
    found, detail = read_flow(declaration, root, moment, experiment)
    if found.status == "FAIL":
        return "FAIL", list(found.lines), dict(found.fields), None
    steps = detail["steps"]
    by_name = {step["name"]: step for step in steps}
    step = by_name.get("prove")
    if step is None:
        return _refusal(
            [
                "flow prove refused — the declaration at "
                f"{shown} declares no step named 'prove', "
                "so there is no P step to run. Declare it "
                "in the shipped form (kind: harness, impl: "
                "prove-cases — or the interim prove-umbrella "
                "— with its language, flow-prove in the "
                "bundled store), or run the pipeline's "
                "steps by their own programmes."
            ],
            {"state": "unverified", "error": "no-prove-step",
             "step": "prove", "declaration": shown},
        )
    plan_entry = next(
        entry for entry in detail["plan"] if entry["step"]["name"] == "prove"
    )
    if run_id is not None and not _RUN_ID_RE.match(run_id):
        return _refusal(
            [
                f"flow prove refused — run id {run_id!r} "
                "is not a plain name (letters, digits, "
                "dashes, dots, underscores, opening with a "
                "letter or digit): a run id names a "
                "directory under flow-runs/, and nothing else."
            ],
            {"state": "unverified", "error": "bad-run-id",
             "step": "prove"},
        )
    record: dict | None = None
    if run_id is not None:
        record, problem = read_record(root, run_id)
        if problem:
            return _refusal(
                [f"flow prove refused — {problem}"],
                {"state": "unverified", "error": "record-unreadable",
                 "step": "prove", "run": run_id},
            )
    attempt = 1
    if record is not None:
        if record.get("task") != task:
            return _refusal(
                [
                    f"flow prove refused — run {run_id} "
                    "stands for a different task than the "
                    "one named: a run is one task's run. "
                    "Name the run's task, or start a new "
                    "run for this one."
                ],
                {"state": "unverified", "error": "task-mismatch",
                 "step": "prove", "run": run_id},
            )
        existing = _step_entry_in(record, "prove")
        if existing is not None:
            implement = _step_entry_in(record, "implement")
            reentered = (
                implement is not None and _attempt_of(implement) >= 2
            )
            if (
                _attempt_of(existing) == 1
                and existing["state"] == "done"
                and reentered
                and implement["state"] == "done"
                and not plan_entry["skipped"]
            ):
                # The corrective edit's rerun (issue #611):
                # attempt 1 stands closed, the re-entered
                # implement stands sealed — prove runs its
                # second attempt over the new diff.
                attempt = 2
            elif reentered and implement["state"] == "awaiting":
                return _refusal(
                    [
                        f"flow prove refused — run {run_id} "
                        "stands inside its corrective edit: "
                        "the re-entered implement (attempt "
                        "2) is still awaiting its diff, so "
                        "the rerun has no change to judge. "
                        "Complete the re-entered implement "
                        "first (gameright flow implement "
                        f"--run {run_id} --diff <file>), "
                        "then prove."
                    ],
                    {"state": "unverified",
                     "error": "input-not-standing",
                     "step": "prove", "run": run_id},
                )
            elif reentered and implement["state"] == "failed":
                return _refusal(
                    [
                        f"flow prove refused — run {run_id} "
                        "already records its prove as "
                        f"{existing['state']}, and the "
                        "re-entered implement (attempt 2) "
                        "stands failed: the run's one "
                        "corrective edit produced no edit "
                        "to judge, and the loop is over. "
                        "Start a new run to prove again."
                    ],
                    {"state": "unverified", "error": "already-recorded",
                     "step": "prove", "run": run_id},
                )
            else:
                return _refusal(
                    [
                        f"flow prove refused — run {run_id} "
                        "already records its prove as "
                        f"{existing['state']}: the prove step "
                        "runs in one invocation and its entry "
                        "is terminal under the run, as its "
                        "neighbours' are. Start a new run to "
                        "prove again."
                    ],
                    {"state": "unverified", "error": "already-recorded",
                     "step": "prove", "run": run_id},
                )
    if not plan_entry["skipped"] and (
        step["kind"] != "harness" or step["impl"] not in PROVE_IMPLS
    ):
        form = (
            f"a harness step with impl {step['impl']!r}"
            if step["kind"] == "harness"
            else f"a {step['kind']} step"
        )
        return _refusal(
            [
                "flow prove refused — the prove step at "
                f"{shown} is declared as {form}, which is "
                "not a form the binding runs (kind: "
                "harness, impl: prove-cases — the cases "
                "binding — or impl: prove-umbrella, its "
                "interim). The declaration is coherent — "
                "flow check passes it — but P's verdicts "
                "must come from the judging harness, and a "
                "prove the harness cannot run is not run "
                "by invention."
            ],
            {"state": "unverified", "error": "no-runner-for-form",
             "step": "prove", "declaration": shown},
        )
    inputs: dict = {}
    missing = ""
    if not plan_entry["skipped"]:
        sources = plan_entry["sources"]
        if "diff" not in step["needs"]:
            inputs["diff"] = ("not-owed", {})
        else:
            state, info, block = _resolve_input(
                root, record, "diff", sources.get("diff")
            )
            if block:
                return _refusal(
                    [f"flow prove refused — {block}"],
                    {"state": "unverified", "error": "input-not-standing",
                     "step": "prove", "run": run_id},
                )
            if state == "missing":
                missing = "diff"
            inputs["diff"] = (state, info)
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
    if missing:
        return _fail_step(
            root, record, step, moment,
            "the diff artefact the record seals for this "
            "step's input does not stand in the tree any "
            "more — the record and the tree disagree, and "
            "the step does not run on a vanished input",
            inputs, attempt=attempt,
        )
    if plan_entry["skipped"]:
        detail_text = "the declaration disables the prove step"
        if step["why"]:
            detail_text += f" — why: {step['why']}"
        detail_text += (
            "; the run ends unproved — a pipeline that ends "
            "at implement never reads as proved"
        )
        _set_entry(
            record,
            _step_entry(
                step, step["impl"], "skipped", moment, detail_text,
                attempt=attempt,
            ),
        )
        problem = _write_record(root, record)
        if problem:
            return _refusal(
                [f"flow prove: FAIL — {problem}"],
                {"state": "failed", "error": "record-unwritable",
                 "step": "prove", "run": run_id},
            )
        lines = [
            "flow prove: the prove step is SKIPPED in the "
            f"declaration at {shown} — it does not run, "
            "and the skip stands in the run record "
            f"(run {run_id}, tree {root})",
            "  prove — SKIPPED (enabled: false)"
            + (f" — why: {step['why']}" if step["why"] else ""),
            f"record: {_rel(root, _record_path(root, run_id))} "
            "— the run ends unproved: its verdicts stand "
            "as a recorded absence, and nothing in the run "
            "reads as proved.",
        ]
        return "PASS", lines, {
            "state": "skipped", "run": run_id, "step": "prove",
            "declaration": shown,
        }, record
    return _run_prove(
        root, record, step, moment, inputs,
        registry=registry, judge=judge, timeout=timeout,
        toolset=toolset, attempt=attempt,
    )


def _run_prove(
    root: Path,
    record: dict,
    step: dict,
    moment: datetime,
    inputs: dict,
    *,
    registry,
    judge,
    timeout: int,
    toolset: dict | None,
    attempt: int = 1,
) -> tuple[str, list[str], dict, dict]:
    binding = step["impl"]
    tools = toolset
    if tools is None:
        tools, problem = _prove_toolset()
        if tools is None:
            return _fail_step(
                root, record, step, moment, problem, inputs,
                attempt=attempt,
            )
    if binding == "prove-umbrella":
        return _run_umbrella(
            root, record, step, moment, inputs, tools,
            registry=registry, timeout=timeout, attempt=attempt,
        )
    return _run_cases(
        root, record, step, moment, inputs, tools,
        registry=registry, judge=judge, timeout=timeout,
        attempt=attempt,
    )


def _finish(
    root: Path,
    record: dict,
    step: dict,
    moment: datetime,
    inputs: dict,
    *,
    binding: str,
    change_line: str,
    case_lines: list[str],
    coverage_line: str,
    zeros: dict,
    outcome: str,
    counts: dict,
    failed_classes: list[str],
    extra_lines: list[str] | None = None,
    attempt: int = 1,
    detail_suffix: str = "",
    extra_fields: dict | None = None,
) -> tuple[str, list[str], dict, dict]:
    """Seal the verdicts artefact and the record entry:
    the step ran its binding, and the outcome word is the
    run's prove verdict — PASS, FAIL (with its classes),
    or UNPROVED. A rerun (attempt 2, the corrective
    edit's) seals its own artefact beside attempt 1's and
    carries the reentry denomination: the attempt-1
    verdicts artefact it answers. ``detail_suffix`` and
    ``extra_fields`` are the composition seams: a binding
    whose verdict composes halves (the interim binding's
    landing finish) appends its halves' standing to the
    entry's detail and record beside the outcome, in its
    own words."""
    run_id = record["run"]
    text = _verdicts_text(
        record, binding, change_line, case_lines, coverage_line,
        outcome, attempt=attempt,
    )
    data = text.encode("utf-8")
    artefact_path = run_dir(root, run_id) / _attempt_artefact_name(
        VERDICTS_NAME, attempt
    )
    try:
        artefact_path.parent.mkdir(parents=True, exist_ok=True)
        artefact_path.write_bytes(data)
    except OSError as exc:
        return _fail_step(
            root, record, step, moment,
            f"the verdicts artefact ({_rel(root, artefact_path)}) "
            f"cannot be written: {exc.strerror or exc}",
            inputs, attempt=attempt,
        )
    digest = hashlib.sha256(data).hexdigest()
    artefact_rel = _rel(root, artefact_path)
    artefacts = {
        "verdicts": {
            "path": artefact_rel,
            "sha256": digest,
            "bytes": len(data),
        }
    }
    detail = (
        f"binding {binding}: {counts['run']} case(s) run, "
        f"{counts['skipped']} recorded skipped — outcome "
        f"{outcome}"
    )
    if detail_suffix:
        detail += detail_suffix
    if failed_classes:
        detail += f" (failed classes: {', '.join(failed_classes)})"
    if attempt >= 2 and outcome == "FAIL":
        detail += (
            "; the run's one corrective edit is spent — "
            "this failure is terminal for the run"
        )
    extra = {
        "inputs": _inputs_summary(inputs),
        "binding": binding,
        "outcome": outcome,
        "cases": counts,
    }
    if extra_fields:
        extra.update(extra_fields)
    if zeros:
        extra["coverage"] = zeros
    if failed_classes:
        extra["failed_classes"] = failed_classes
    if attempt >= 2:
        first = next(
            (
                item for item in record["steps"]
                if item.get("step") == "prove" and _attempt_of(item) == 1
            ),
            None,
        )
        first_verdicts = (
            (first.get("artefacts") or {}).get("verdicts")
            if first else None
        )
        if first_verdicts:
            extra["reentry"] = {
                "answers": {
                    "path": first_verdicts["path"],
                    "sha256": first_verdicts["sha256"],
                }
            }
    _set_entry(
        record,
        _step_entry(
            step, binding, "done", moment, detail, artefacts, extra,
            attempt=attempt,
        ),
    )
    write_problem = _write_record(root, record)
    if write_problem:
        return _refusal(
            [f"flow prove: FAIL — {write_problem}"],
            {"state": "failed", "error": "record-unwritable",
             "step": "prove", "run": run_id},
        )
    status = (
        "PASS" if outcome == "PASS"
        else "FAIL" if outcome == "FAIL"
        else "INFO"
    )
    headline = {
        "PASS": "the prove step ran and its cases stand proved",
        "FAIL": "the prove step ran and its verdict is FAIL",
        "UNPROVED": "the prove step ran and the run stands unproved",
    }[outcome]
    if attempt >= 2:
        headline += " on its second attempt (the corrective edit's rerun)"
    lines = [
        f"flow prove: {status} — {headline} "
        f"(run {run_id}, tree {root})",
        f"  binding: {binding}"
        + (f" (language {language_ref(step)})"
           if language_ref(step) else ""),
        *_input_lines(inputs),
        f"  {change_line}",
        *[f"  {line}" if line else line for line in case_lines],
        f"  {coverage_line}",
        *(extra_lines or []),
        f"  verdicts: {artefact_rel} ({len(data)} bytes, "
        f"sha256 {digest})",
    ]
    if attempt >= 2 and outcome == "FAIL":
        lines.append(
            "  the run's one corrective edit is spent: still "
            "red, the run stops here and reports — a second "
            "failure is terminal for the run, and a new run "
            "is the next move."
        )
    lines.append(
        f"record: {_rel(root, _record_path(root, run_id))} "
        "— the verdicts stand as the run's verdicts "
        "artefact for the steps that need them."
    )
    fields = {
        "state": "done", "run": run_id, "step": "prove",
        "binding": binding, "outcome": outcome,
        "verdicts": artefact_rel, "sha256": digest,
        "bytes": len(data),
        "cases_run": counts["run"],
        "cases_skipped": counts["skipped"],
        "cases": counts["cases"],
    }
    if failed_classes:
        fields["failed_classes"] = failed_classes
    if attempt >= 2:
        fields["attempt"] = attempt
    return status, lines, fields, record


def _run_cases(
    root: Path,
    record: dict,
    step: dict,
    moment: datetime,
    inputs: dict,
    tools: dict,
    *,
    registry,
    judge,
    timeout: int,
    attempt: int = 1,
) -> tuple[str, list[str], dict, dict]:
    universe, _declared, problem = tools["case_universe"](root)
    if problem:
        return _fail_step(
            root, record, step, moment,
            f"the tree's prove cases could not be used: "
            f"{problem} — no case was run",
            inputs, attempt=attempt,
        )
    rules, rules_problem = tools["prove_ruleset"](root)
    if rules_problem:
        return _fail_step(
            root, record, step, moment,
            f"the tree's prove ruleset could not be used: "
            f"{rules_problem} — no case was run",
            inputs, attempt=attempt,
        )
    diff_state = inputs["diff"][0]
    if universe is None:
        coverage_line, zeros = _coverage_state(tools, root)
        return _finish(
            root, record, step, moment, inputs,
            binding="prove-cases",
            change_line=(
                "change: the tree declares no prove cases "
                "and derives none — there was nothing to run"
            ),
            case_lines=[
                "cases: none — the tree declares no prove "
                "cases (design/prove_cases.yaml) and derives "
                "none from the shot flows on disk; the "
                "machinery reports no case universe, and "
                "the step records exactly that"
            ],
            coverage_line=coverage_line, zeros=zeros,
            outcome="UNPROVED",
            counts={"run": 0, "skipped": 0, "cases": 0},
            failed_classes=[],
            attempt=attempt,
        )
    if diff_state == "stands":
        changed, statuses = _diff_change_set(inputs["diff"][1]["text"])
        to_run, to_record = tools["plan_cases"](universe, changed, statuses)
        change_line = (
            f"change: {len(changed)} path(s) read out of "
            "the run's diff artefact — selection by the "
            "change over them"
        )
    else:
        live = [case for case in universe if case.state == "live"]
        to_run = [c for c in live if not c.exclusive] + [
            c for c in live if c.exclusive
        ]
        to_record = [case for case in universe if case.state != "live"]
        why = {
            "none": "the diff stands as a recorded absence "
            "(implement off)",
            "seed": "the diff is seeded by the declaration "
            "— no artefact stands in the record for a seed",
        }.get(
            diff_state,
            "the step's declaration names no diff among "
            "its needs",
        )
        change_line = (
            f"change: none — {why}; the run is a baseline "
            "capture over the unchanged tree: every live "
            "case in the universe runs"
        )
    outcomes, run_problem = tools["execute_cases"](
        root, to_run, to_record,
        registry=registry, rules=rules, timeout=timeout, judge=judge,
    )
    if run_problem:
        return _fail_step(
            root, record, step, moment,
            f"the case run's verdicts stand unrecorded: "
            f"{run_problem} — verdicts that cannot be "
            "recorded are not verdicts, and the step does "
            "not dress them as an outcome",
            inputs, attempt=attempt,
        )
    rows, ledger_problem = tools["read_ledger"](root)
    if outcomes and (ledger_problem or rows is None):
        return _fail_step(
            root, record, step, moment,
            "the verdict ledger could not be read back "
            f"after the run ({ledger_problem or 'no ledger stands'}) "
            "— the step's outcome is read from the ledger, "
            "and an outcome it cannot read back does not stand",
            inputs, attempt=attempt,
        )
    latest = tools["latest_by_case"](rows or [])
    case_lines: list[str] = []
    failed_classes: list[str] = []
    ran = 0
    skipped = 0
    failed = 0
    for outcome in outcomes:
        row = latest.get(outcome.case.id)
        if row is None:
            return _fail_step(
                root, record, step, moment,
                f"case {outcome.case.id!r} ran but stands "
                "with no row in the verdict ledger — the "
                "read-back found no verdict for it, and the "
                "step does not report a verdict the ledger "
                "does not carry",
                inputs, attempt=attempt,
            )
        line = f"case {row.case}: {row.verdict}"
        if row.verdict == "FAIL" and row.classes:
            line += f" ({row.classes})"
            for name in row.classes.split(","):
                if name.strip() and name.strip() not in failed_classes:
                    failed_classes.append(name.strip())
        line += (
            f" — judged by {row.judged_by} "
            f"{row.judge_version} (judge: {row.judge})"
        )
        if row.detail:
            line += f"; {row.detail}"
        case_lines.append(line)
        if row.verdict == "SKIPPED":
            skipped += 1
        else:
            ran += 1
            if row.verdict in ("FAIL", "UNRUNNABLE"):
                failed += 1
    if not case_lines:
        case_lines = [
            "cases: none selected — no case's route fires "
            "over this change, and no skipped case's route "
            "fires either; nothing was judged"
        ]
    coverage_line, zeros = _coverage_state(tools, root)
    outcome = (
        "FAIL" if failed
        else "PASS" if ran
        else "UNPROVED"
    )
    return _finish(
        root, record, step, moment, inputs,
        binding="prove-cases",
        change_line=change_line,
        case_lines=case_lines,
        coverage_line=coverage_line, zeros=zeros,
        outcome=outcome,
        counts={"run": ran, "skipped": skipped, "cases": len(universe)},
        failed_classes=failed_classes,
        attempt=attempt,
    )


def _landing_declaration(root: Path) -> tuple[Path | None, list[str]]:
    """(declaration, problems): the tree's landing
    declaration, resolved exactly as ``status
    landing-check`` resolves its own — the status
    config's ``landing:`` path (the default requester's
    profile layered over the top level), else
    design/landing.yaml standing in the tree. A status
    config that cannot be read gives its problems back:
    the declaration such a config might name cannot be
    ruled out, so the half stands unreadable on the
    caller's record, never absent by default."""
    config, problems = load_config(root)
    if problems:
        return None, problems
    watch = resolve_watch(config, DEFAULT_REQUESTER, None, "", "")
    if watch.landing:
        return _resolve(root, watch.landing), []
    if (root / LANDING_REL).is_file():
        return root / LANDING_REL, []
    return None, []


def _landing_half(root: Path, moment: datetime) -> dict:
    """The interim binding's landing half over this tree:
    {state, result, lines, record} — the gate's own run,
    whole, when a declaration stands; the named absence
    when none does. ``result`` is the gate's RESULT word
    (PASS / FAIL) or None when no gate ran; ``record`` is
    what stands in the step's record entry under
    ``landing``. The halves compose in _run_umbrella,
    never in here. A declaration the gate cannot read or
    run (a malformed declaration, an unrunnable entry, a
    configured path that does not stand) comes back in
    the gate's own states with its FAIL: the half that
    did not pass is never dressed as one."""
    declared, problems = _landing_declaration(root)
    if problems:
        return {
            "state": "unreadable",
            "result": "FAIL",
            "lines": [
                "the landing check at the finish: NOT "
                "RUN — design/status.yaml could not be "
                "read, so no landing declaration could "
                "be resolved:",
                *(f"  {problem}" for problem in problems),
                "the landing half stands unreadable — "
                "not passed, and not absent: the config "
                "a declaration's path may live in did "
                "not read.",
            ],
            "record": {"state": "unreadable", "result": "FAIL"},
        }
    if declared is None:
        return {
            "state": "absent",
            "result": None,
            "lines": [
                "the landing check at the finish: none — "
                "the tree declares no landing checks (no "
                "landing: path in design/status.yaml, and "
                f"{LANDING_REL} does not stand in the "
                "tree), so the interim binding's finish "
                "is the umbrella alone; no landing "
                "verdict stands, and none is dressed as "
                "a pass"
            ],
            "record": {"state": "absent"},
        }
    found, _detail = run_landing_check(declared, root, now=moment)
    fields = found.fields
    return {
        "state": fields["state"],
        "result": found.status,
        "lines": [
            "the landing check at the finish (the gate's "
            "own face, over the tree's declared checks):",
            *found.lines,
        ],
        "record": {
            "state": fields["state"],
            "result": found.status,
            "checks": fields["checks"],
            "passed": fields["passed"],
            "missed": fields["missed"],
            "unrunnable": fields["unrunnable"],
            "config": fields["config"],
        },
    }


def _run_umbrella(
    root: Path,
    record: dict,
    step: dict,
    moment: datetime,
    inputs: dict,
    tools: dict,
    *,
    registry,
    timeout: int,
    attempt: int = 1,
) -> tuple[str, list[str], dict, dict]:
    code, _out, _err = _git(root, "rev-parse", "--git-dir")
    if code != 0:
        return _fail_step(
            root, record, step, moment,
            "the interim binding's umbrella reads its "
            "change set from git, and this tree is not a "
            "git working tree — no checks were run and no "
            "verdicts stand",
            inputs, attempt=attempt,
        )
    found = tools["prove_diff"](root, registry=registry, timeout=timeout)
    fields = found.fields
    if fields.get("error"):
        return _fail_step(
            root, record, step, moment,
            "the interim binding's umbrella refused: "
            + "; ".join(found.lines[:2])
            + " — no checks were run and no verdicts stand",
            inputs, attempt=attempt,
        )
    outcome = (
        "PASS" if found.status == "PASS"
        else "FAIL" if found.status == "FAIL"
        else "UNPROVED"
    )
    umbrella_outcome = outcome
    landing = _landing_half(root, moment)
    if landing["result"] == "FAIL":
        outcome = "FAIL"
    case_lines = [
        "the umbrella's own face (its checks and its "
        "cases, over the working tree):",
        *found.lines,
        "",
        *landing["lines"],
    ]
    coverage_line, zeros = _coverage_state(tools, root)
    failed_classes = list(fields.get("failed_classes") or [])
    extra_lines = [
        "  binding note: prove-umbrella is the interim "
        "binding — #545's runner has landed, and a "
        "declaration naming prove-cases binds to it "
        "directly"
    ]
    if landing["state"] == "absent":
        detail_suffix = (
            "; the landing check at the finish: none "
            "declared — the finish ran the umbrella alone"
        )
    else:
        detail_suffix = (
            f"; the landing check at the finish: "
            f"{landing['result']} (state {landing['state']})"
        )
        if landing["result"] == "FAIL":
            if umbrella_outcome == "FAIL":
                named = (
                    "both halves failed the step: the "
                    "umbrella's verdict and the landing "
                    "check's verdict each stand FAIL above"
                )
            else:
                named = (
                    "the landing half failed the step: "
                    f"the umbrella stands {umbrella_outcome}, "
                    "and the step's verdict composes both "
                    "halves"
                )
            extra_lines.append(f"  {named}")
            detail_suffix += f" — {named.split(':')[0]}"
    status, lines, out_fields, record = _finish(
        root, record, step, moment, inputs,
        binding="prove-umbrella",
        change_line=(
            "change: the working tree's change set, as "
            "the umbrella itself selects over it (the "
            "interim binding reads no diff artefact)"
        ),
        case_lines=case_lines,
        coverage_line=coverage_line, zeros=zeros,
        outcome=outcome,
        counts={
            "run": int(fields.get("cases_run", 0)),
            "skipped": int(fields.get("cases_skipped", 0)),
            "cases": int(fields.get("cases", 0)),
        },
        failed_classes=failed_classes,
        extra_lines=extra_lines,
        extra_fields={"landing": landing["record"]},
        detail_suffix=detail_suffix,
        attempt=attempt,
    )
    out_fields["landing_state"] = landing["state"]
    if landing["result"]:
        out_fields["landing_result"] = landing["result"]
    return status, lines, out_fields, record


# ---------------------------------------------------------------------------
# the handler.
# ---------------------------------------------------------------------------


def flow_prove(ctx) -> tuple[str, dict]:
    """Handler for ``gameright flow prove``."""
    declaration, root = _declaration_path(ctx)
    if declaration is None:
        ctx.out.line(
            "flow prove: no flow is declared for this "
            "tree — no --config named a declaration, and "
            f"design/flow.yaml does not stand in {root}. "
            "There is no prove step to run. Declare the "
            "tree's pipeline in design/flow.yaml first "
            "(flow check reads it), then run its steps."
        )
        return "FAIL", {"error": "no-declaration", "state": "unverified"}
    down = git_stand_down(
        root, "The flow prove",
        "the case runner's read of the tree's revisions — "
        "there is no git history to derive the affected "
        "cases from",
    )
    if down is not None:
        ctx.out.extend(down.lines)
        return down.status, dict(down.fields)
    exp_shown, overrides, arms, exp_problems = _experiment(ctx)
    if exp_problems:
        return _refuse_experiment(ctx, "flow prove", exp_shown, exp_problems)
    experiment = (
        (exp_shown, overrides, arms) if exp_shown is not None else None
    )
    run_arg = str(getattr(ctx.args, "run", "") or "")
    task, problem = _task(ctx, root, run_arg)
    if problem:
        ctx.out.line(f"flow prove refused — {problem}")
        return "FAIL", {"error": "no-task", "state": "unverified"}
    timeout = int(getattr(ctx.args, "timeout", 120) or 120)
    status, lines, fields, _record = execute_prove(
        root,
        declaration,
        task=task,
        run_id=run_arg or None,
        experiment=experiment,
        registry=ctx.registry,
        timeout=timeout,
    )
    ctx.out.extend(lines)
    return status, fields
