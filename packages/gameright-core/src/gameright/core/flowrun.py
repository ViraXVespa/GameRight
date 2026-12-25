"""The runnable Gather step (issue #552, S3): the two core G arms.

S1 declared the flow and S2 bound its language store; this
slice makes the first step *run*. ``gameright flow gather``
takes a checked declaration (the S1 read — a defective
declaration runs nothing), the run's task, and executes the
gather step under the arm the declaration — or an experiment
descriptor's ``arms:`` selection — names:

- **assembly** (``kind: harness, impl: assembly``): the
  deterministic packet. The design's named adaptation lives
  here: ``look context`` is keyword-keyed, the demo's packet
  was task-keyed, so the step *derives* its targets from the
  task first — the declared areas and routes the task names,
  in declaration order, capped — and assembles one
  look-context packet per target into the step's one packet
  artefact. The builder is gameright-look's, imported
  lazily: the look toolset is an optional install, never a
  hard dependency of core (the caseexec Godot rule), and an
  install without it records a failed step in plain words.
  Assembly is pure over (tree, task): the same tree and task
  assemble a byte-identical packet — no instant and no run
  id stand in the packet; those are the record's facts.
- **agent** (``kind: agent`` with the gather language): the
  frontier-agent gather. Its execution surface is the
  step's language plus this harness-side contract: the step
  consumes the task and the record, and it produces the
  packet artefact standing at the run's contracted path.
  The harness cannot spawn the session, so the arm runs as
  an assignment and a deposit: a first invocation writes
  the run record with the step *awaiting* — the assignment
  (the task, the step's language text, the artefact's path)
  standing in the record — and a completing invocation
  (``--packet FILE``, or an injected executor in the tests)
  deposits the session's packet, which the runner validates
  against the contract (a packet artefact stands at the
  path, non-empty) and seals into the record. A session
  that deposits nothing records a *failed* step — never a
  fabricated packet, never a silent pass.

The local gather-pick arm is not built (the design's
stretch item); the declaration's contract already admits
it, and an experiment naming it is refused by the read.

**The run record** is the seam S4's Understand/Implement
runners stand on. A run is a directory,
``flow-runs/<run-id>/`` at the tree's root, holding
``record.json``
(machine-written: the run's id, declaration, task, start
instant, and one entry per executed step — its arm, its
state, its artefacts with digests) and the steps' artefact
files (the gather's is ``packet.md``). The root, not
``design/``: the assembly arm's builder sweeps the tree's
design documents into the packet, so a record kept there
would feed the next run's assembly its own prior packet —
successive runs over one tree stay byte-identical because
the record stands outside every sweep the builder makes.
A run is continued
by naming its id: the record's task must match, a step in a
terminal state (done, failed, skipped) is not re-run under
the same run — a re-run is a new run — and an awaiting
agent gather is the one continuable state. A disabled
gather is recorded as skipped, with its why: the recorded
absence S1 designed, now in the run's own record.

**Attempts and the one re-entry (issue #611).** Every step
entry carries its ``attempt`` (1 for a step's first
execution). A step's *standing* entry is its
highest-attempt entry; earlier attempts stay in the record
closed and unmutated. Exactly one loop in the pipeline
spends a second attempt: the flow-prove language's
corrective edit — a prove step completed with a FAIL
verdict over the implement step's diff opens one
re-entry of implement (attempt 2, the failed verdicts as
its named input), and the re-entered implement re-runs
prove (attempt 2). The edit itself is recorded as its own
act in the record's top-level ``corrections`` list (at
most one entry — the bound is structural), and the
discipline's counting is a read over the records
(``count_corrections``), never a counter kept beside them.
The design stands on issue #611.

MCP classification: ``flow gather`` is **write** — it
executes a step and writes the record; MCP refuses it.
"""
from __future__ import annotations

import hashlib
import importlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path

from .flowcheck import (
    _declaration_path,
    _experiment,
    _language_homes,
    _refuse_experiment,
    language_ref,
    read_flow,
)
from .found import _clip, _rel, _subset_scan_problem, parse_routes
from .statuspacket import _iso
from .doclayout import tree_path

FLOW_RUNS_REL = "flow-runs"
RECORD_NAME = "record.json"
PACKET_NAME = "packet.md"
MAX_TARGETS = 5

_RUN_ID_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*$")
_WORD_RE = re.compile(r"[a-z0-9]+")


# ---------------------------------------------------------------------------
# target derivation and the assembly arm — pure over (tree, task).
# ---------------------------------------------------------------------------


def _name_matches(name: str, lowered_task: str, task_words: set[str]) -> bool:
    """Whether the task names a declared area or route: the
    whole name in the task's text, or every word of the name
    (three letters or more) among the task's words."""
    name = name.strip().lower()
    if not name:
        return False
    if name in lowered_task:
        return True
    words = [word for word in _WORD_RE.findall(name) if len(word) >= 3]
    return bool(words) and all(word in task_words for word in words)


def _codemap_areas(root: Path) -> list[str]:
    """The tree's declared areas, in code-map order: the
    first cell of each table row, its text before the —
    gloss, from design/codemap.md or design/code-map.md
    (the candidates look context reads)."""
    path = None
    for candidate in ("design/codemap.md", "design/code-map.md"):
        if (root / candidate).is_file():
            path = root / candidate
            break
    if path is None:
        return []
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return []
    areas: list[str] = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line.startswith("|"):
            continue
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        if not cells:
            continue
        head = cells[0].split(" — ")[0].strip().strip("`").strip()
        if not head or head.lower() in ("system", "area", "name"):
            continue
        if set(head) <= set("-: "):
            continue
        if head not in areas:
            areas.append(head)
    return areas


def _route_names(root: Path) -> list[str]:
    """The tree's declared route names, in routes order:
    the top-level keys of design/routes.yaml."""
    path = tree_path(root, 'design') / "routes.yaml"
    if not path.is_file():
        return []
    try:
        text = path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError):
        return []
    if _subset_scan_problem(text, "routes", lambda line: _clip(line, 80)):
        return []
    data = parse_routes(text)
    if not isinstance(data, dict):
        return []
    return [str(name) for name in data]


def derive_targets(root: Path, task: str) -> list[tuple[str, str]]:
    """(target, source) pairs derived from the task: the
    declared code-map areas and routes the task names, in
    declaration order (areas first), capped at MAX_TARGETS.
    No declared name matched: the one target is the task
    text itself, named as the fallback on its face — the
    keyword-keyed path, used only when the tree's declared
    vocabulary gives the step nothing to derive."""
    root = Path(root)
    lowered = task.lower()
    words = set(_WORD_RE.findall(lowered))
    targets: list[tuple[str, str]] = []
    for name in _codemap_areas(root):
        if _name_matches(name, lowered, words):
            targets.append((name, "code-map area"))
    for name in _route_names(root):
        if name not in {target for target, _source in targets} and (
            _name_matches(name, lowered, words)
        ):
            targets.append((name, "route"))
    targets = targets[:MAX_TARGETS]
    if not targets:
        targets = [(task.strip(), "the task text itself")]
    return targets


def _look_builder():
    """gameright-look's packet builder, lazily: the look
    toolset is an optional install, never a hard dependency
    of core. None when the install does not carry it."""
    try:
        module = importlib.import_module("gameright.look.context")
    except ImportError:
        return None
    return getattr(module, "build_packet", None)


def assemble_packet(
    root: Path, task: str, registry, packet_builder=None
) -> tuple[str, list, list, str]:
    """(packet text, targets, missing sources, problem):
    the assembly arm's gather — one look-context packet per
    derived target, composed under the step's own header
    into the one packet artefact. Pure over (tree, task):
    the header carries the task, the arm and the targets —
    no instant, no run id — so the same tree and task
    assemble byte-identical text."""
    builder = packet_builder if packet_builder is not None else _look_builder()
    if builder is None:
        return "", [], [], (
            "the assembly arm needs the gameright-look "
            "toolset (its look context packet builder), "
            "which is not installed for this Python — the "
            "gather did not run"
        )
    targets = derive_targets(root, task)
    sections: list[str] = []
    missing: list[str] = []
    for name, _source in targets:
        try:
            packet = builder(root, name, registry)
        except Exception as exc:  # the builder is another toolset's code
            return "", targets, missing, (
                f"the packet builder failed on target "
                f"{name!r}: {type(exc).__name__}: "
                f"{_clip(str(exc), 120)}"
            )
        sections.append("\n".join(packet.lines))
        for source in packet.missing:
            if source not in missing:
                missing.append(source)
    header = [
        "# Gather packet",
        f"task: {task.strip()}",
        "arm: assembly",
        "targets: "
        + "; ".join(f"{name} ({source})" for name, source in targets),
        "sources missing: " + (", ".join(missing) if missing else "none"),
    ]
    text = "\n".join(header) + "\n\n" + "\n\n".join(sections) + "\n"
    return text, targets, missing, ""


# ---------------------------------------------------------------------------
# the run record — the seam the later steps stand on.
# ---------------------------------------------------------------------------


def run_dir(root: Path, run_id: str) -> Path:
    return Path(root) / FLOW_RUNS_REL / run_id


def _record_path(root: Path, run_id: str) -> Path:
    return run_dir(root, run_id) / RECORD_NAME


def read_record(root: Path, run_id: str) -> tuple[dict | None, str]:
    """(record, problem): the run's record, or (None, '')
    when no record stands under the id. A record that
    cannot be read as the record it names is a problem —
    continuing a run over a damaged record would fork the
    run's history."""
    path = _record_path(root, run_id)
    if not path.is_file():
        return None, ""
    try:
        record = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None, (
            f"the run record at {_rel(root, path)} cannot be "
            "read as JSON — the record is machine-written; "
            "repair or remove it before the run can continue"
        )
    if not isinstance(record, dict) or record.get("run") != run_id:
        return None, (
            f"the run record at {_rel(root, path)} does not "
            f"name run {run_id!r} — it is not this run's record"
        )
    return record, ""


def _write_record(root: Path, record: dict) -> str:
    """'' or a plain-words problem: write the run's record."""
    path = _record_path(root, record["run"])
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps(record, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
    except OSError as exc:
        return (
            f"the run record ({_rel(root, path)}) cannot be "
            f"written: {exc.strerror or exc}"
        )
    return ""


def new_run_id(root: Path, moment: datetime) -> str:
    """A fresh run id from the instant, suffixed while the
    id is taken: runs are told apart by their records, and
    no run overwrites another's."""
    base = moment.strftime("%Y%m%dT%H%M%SZ")
    candidate, number = base, 2
    while run_dir(root, candidate).exists():
        candidate, number = f"{base}-{number}", number + 1
    return candidate


def _step_entry(
    step: dict,
    arm: str | None,
    state: str,
    moment: datetime,
    detail: str,
    artefacts: dict | None = None,
    extra: dict | None = None,
    attempt: int = 1,
) -> dict:
    entry = {
        "step": step["name"],
        "attempt": attempt,
        "owner": step["owner"],
        "kind": step["kind"],
        "arm": arm,
        "language": language_ref(step),
        "state": state,
        "at": _iso(moment),
        "detail": detail,
        "artefacts": artefacts or {},
    }
    if extra:
        entry.update(extra)
    return entry


def _attempt_of(entry: dict) -> int:
    """An entry's attempt number: entries written before
    attempts were stated carry no field and read as
    attempt 1."""
    try:
        return int(entry.get("attempt") or 1)
    except (TypeError, ValueError):
        return 1


def _standing_entry(record: dict, name: str) -> dict | None:
    """A step's standing entry: its highest-attempt entry
    (the latest written, on a tie). Earlier attempts stand
    closed beside it; readers that resolve a step's state
    or artefacts read the standing entry, never a closed
    attempt."""
    standing: dict | None = None
    for item in record["steps"]:
        if item.get("step") != name:
            continue
        if standing is None or _attempt_of(item) >= _attempt_of(standing):
            standing = item
    return standing


def _set_entry(record: dict, entry: dict) -> None:
    """Stand one step attempt's entry in the record: an
    attempt has one standing entry — its latest state
    replaces the earlier (an awaiting attempt sealed by
    its deposit) — and a different attempt of the same
    step is a different entry, appended, never a rewrite
    of the closed one."""
    record["steps"] = [
        item
        for item in record["steps"]
        if not (
            item.get("step") == entry["step"]
            and _attempt_of(item) == _attempt_of(entry)
        )
    ]
    record["steps"].append(entry)


def _attempt_artefact_name(name: str, attempt: int) -> str:
    """An attempt's artefact file name: attempt 1 keeps
    the contracted plain name (every standing record reads
    unchanged); a later attempt's artefact is stated
    by its attempt — ``diff.2.patch``, ``verdicts.2.md`` —
    so no attempt overwrites a closed attempt's artefact."""
    if attempt <= 1:
        return name
    stem, dot, suffix = name.partition(".")
    if not dot:
        return f"{name}.{attempt}"
    return f"{stem}.{attempt}.{suffix}"


def _gather_entry(record: dict) -> dict | None:
    return _standing_entry(record, "gather")


def _diff_change_set(text: str) -> tuple[list[str], set[str]]:
    """(changed paths, status letters) read out of a
    unified diff — the change a diff carries. Paths come
    from the file headers (``--- a/…`` / ``+++ b/…`` and
    the rename lines); a file whose new side is /dev/null
    is a deletion (status D), a rename carries its old
    path under R — the triggers a path pattern cannot
    see, in the letters the case router reads. The prove
    step's selection reads a diff through this, and the
    corrective edit's footprint is read out of two diffs
    through it."""
    changed: list[str] = []
    statuses: set[str] = set()

    def note(path: str) -> None:
        if path and path != "/dev/null" and path not in changed:
            changed.append(path)

    pending_old: str | None = None
    for raw in text.splitlines():
        if raw.startswith("--- "):
            pending_old = raw[4:].strip()
        elif raw.startswith("+++ "):
            new = raw[4:].strip()
            if new == "/dev/null":
                if pending_old and pending_old != "/dev/null":
                    old = pending_old[2:] if pending_old.startswith(
                        ("a/", "b/")
                    ) else pending_old
                    note(old)
                    statuses.add("D")
            else:
                note(new[2:] if new.startswith(("a/", "b/")) else new)
            pending_old = None
        elif raw.startswith("rename from "):
            note(raw[len("rename from "):].strip())
            statuses.add("R")
        elif raw.startswith("rename to "):
            note(raw[len("rename to "):].strip())
    return changed, statuses


# ---------------------------------------------------------------------------
# the discipline's counting — a read over the run records.
# ---------------------------------------------------------------------------


def count_corrections(root: Path) -> tuple[dict, list[str]]:
    """(counts, unreadable run ids): the flow-prove
    discipline's counting, read from the run records
    alone — how many runs stand under the tree's
    ``flow-runs/``, how many used their one corrective
    edit (a corrections entry stands in the record), how
    the re-entered runs' reruns ended (the standing prove
    entry is attempt 2: its outcome), and how many
    corrections stand unsealed (the re-entered implement
    never sealed an edit). No counter is kept beside the
    records; a record that cannot be read is named in
    the second return, never silently skipped."""
    counts = {
        "runs": 0,
        "corrections": 0,
        "unsealed": 0,
        "rerun_passed": 0,
        "rerun_failed": 0,
        "rerun_not_run": 0,
    }
    unreadable: list[str] = []
    runs_root = Path(root) / FLOW_RUNS_REL
    if not runs_root.is_dir():
        return counts, unreadable
    for record_path in sorted(runs_root.glob(f"*/{RECORD_NAME}")):
        run_id = record_path.parent.name
        record, problem = read_record(root, run_id)
        if record is None:
            if problem:
                unreadable.append(run_id)
            continue
        counts["runs"] += 1
        corrections = record.get("corrections") or []
        if not corrections:
            continue
        counts["corrections"] += 1
        if corrections[0].get("state") != "sealed":
            counts["unsealed"] += 1
        prove = _standing_entry(record, "prove")
        if (
            prove is not None
            and _attempt_of(prove) >= 2
            and prove.get("state") == "done"
        ):
            if prove.get("outcome") == "PASS":
                counts["rerun_passed"] += 1
            elif prove.get("outcome") == "FAIL":
                counts["rerun_failed"] += 1
            else:
                counts["rerun_not_run"] += 1
        else:
            counts["rerun_not_run"] += 1
    return counts, unreadable


def _language_text(
    root: Path, step: dict, steps: list | None = None
) -> tuple[str, str]:
    """(text, problem): the step's language file's text,
    from the first home that carries it (the read proved it
    resolves; a file vanished since the read is a failed
    step, named). A language resolving to the bundled store
    home is served in its settings render (issue #1439):
    the assignment carries the one unconditional form the
    tree's recorded settings shape. The tree's own design
    home is the tree's own text and is served as written.

    ``steps`` is the run's own parsed declaration, when
    the caller runs one: the flow toggle settings
    (issue #1442) and the prove binding setting
    (issue #1443) take their values from it, over the
    tree's standing declaration, so a run serves the
    combination it was itself declared under — a
    declaration named for the run shapes its steps'
    languages, not the tree's standing one."""
    ref = language_ref(step)
    if ref is None:
        return "", "the step carries no language to assign"
    homes = _language_homes(root, ref)
    for index, home in enumerate(homes):
        if home.is_file():
            try:
                text = home.read_text(encoding="utf-8-sig")
            except (OSError, UnicodeDecodeError):
                return "", (
                    f"the step's language at {home} could "
                    "not be read as UTF-8 text — the "
                    "assignment cannot be written without it"
                )
            if index == 1 and "gameright-setting:" in text:
                from . import skillsettings

                values, problem = skillsettings.setting_values(root)
                if problem is not None:
                    return "", problem
                if steps is not None:
                    values.update(
                        skillsettings.flow_toggle_values(steps))
                    values.update(
                        skillsettings.flow_binding_values(steps))
                text, _applied = skillsettings.render_text(text, values)
            return text, ""
    return "", (
        f"the step's language {ref!r} resolves in neither "
        "home — it stood resolved at the check and does not "
        "now; the assignment cannot be written"
    )


# ---------------------------------------------------------------------------
# the run — one gather, under its selected arm.
# ---------------------------------------------------------------------------


def _refusal(lines: list[str], fields: dict) -> tuple[str, list[str], dict, None]:
    return "FAIL", lines, fields, None


def execute_gather(
    root: Path,
    declaration: Path,
    *,
    task: str,
    run_id: str | None = None,
    moment: datetime | None = None,
    experiment: tuple | None = None,
    registry=None,
    packet_builder=None,
    agent_executor=None,
) -> tuple[str, list[str], dict, dict | None]:
    """(status, lines, fields, record): run the declared
    gather step once, under its selected arm, writing the
    run record. ``agent_executor`` is the agent arm's
    session seam: a callable taking the assignment (a dict
    naming the task, the language text and the artefact
    path) and doing the session's half — depositing the
    packet at the contracted path. The CLI's executor is
    the --packet deposit; the tests inject stubs."""
    moment = moment or datetime.now(timezone.utc)
    root = Path(root)
    shown = _clip(str(declaration), 160)
    found, detail = read_flow(declaration, root, moment, experiment)
    if found.status == "FAIL":
        return "FAIL", list(found.lines), dict(found.fields), None
    steps = {step["name"]: step for step in detail["steps"]}
    step = steps.get("gather")
    if step is None:
        return _refusal(
            [
                "flow gather refused — the declaration at "
                f"{shown} declares no step named 'gather', "
                "so there is no G step to run. The gather "
                "is the step that produces the packet: "
                "declare it in the shipped form (kind: "
                "harness, impl: assembly — or kind: agent "
                "with the gather language), or run the "
                "pipeline's steps by their own programmes."
            ],
            {"state": "unverified", "error": "no-gather-step",
             "declaration": shown},
        )
    plan_entry = next(
        entry for entry in detail["plan"] if entry["step"]["name"] == "gather"
    )
    if step["kind"] == "harness" and step["impl"] == "assembly":
        arm: str | None = "assembly"
    elif step["kind"] == "agent":
        arm = "agent"
    else:
        arm = None
    if arm is None and not plan_entry["skipped"]:
        form = (
            f"a harness step with impl {step['impl']!r}"
            if step["kind"] == "harness"
            else f"a {step['kind']} step"
        )
        return _refusal(
            [
                "flow gather refused — the gather step at "
                f"{shown} is declared as {form}, which is "
                "neither of the two core G implementations "
                "(the assembly arm: kind: harness, impl: "
                "assembly; the agent arm: kind: agent with "
                "the gather language). The declaration is "
                "coherent — flow check passes it — but the "
                "core ships no arm for that form, and a "
                "gather the harness cannot run is not run "
                "by invention."
            ],
            {"state": "unverified", "error": "no-g-arm",
             "declaration": shown},
        )
    if run_id is not None and not _RUN_ID_RE.match(run_id):
        return _refusal(
            [
                f"flow gather refused — run id {run_id!r} is "
                "not a plain name (letters, digits, dashes, "
                "dots, underscores, opening with a letter or "
                "digit): a run id names a directory under "
                f"{FLOW_RUNS_REL}, and nothing else."
            ],
            {"state": "unverified", "error": "bad-run-id"},
        )
    record: dict | None = None
    existing: dict | None = None
    if run_id is not None:
        record, problem = read_record(root, run_id)
        if problem:
            return _refusal(
                [f"flow gather refused — {problem}"],
                {"state": "unverified", "error": "record-unreadable",
                 "run": run_id},
            )
    if record is not None:
        if record.get("task") != task:
            return _refusal(
                [
                    f"flow gather refused — run {run_id} "
                    "stands for a different task than the one "
                    "named: a run is one task's run. Name the "
                    "run's task, or start a new run for this "
                    "one."
                ],
                {"state": "unverified", "error": "task-mismatch",
                 "run": run_id},
            )
        existing = _gather_entry(record)
        if existing is not None and existing["state"] != "awaiting":
            return _refusal(
                [
                    f"flow gather refused — run {run_id} "
                    f"already records its gather as "
                    f"{existing['state']}: a step in a "
                    "terminal state is not re-run under the "
                    "same run. Start a new run to gather again."
                ],
                {"state": "unverified", "error": "already-recorded",
                 "run": run_id},
            )
        if existing is not None and (
            arm != "agent" or existing.get("arm") != "agent"
        ):
            return _refusal(
                [
                    f"flow gather refused — run {run_id} "
                    "stands awaiting an agent gather, and "
                    "the declaration now selects arm "
                    f"{arm!r}: the run was prepared under "
                    "the arm it names. Complete it under "
                    "that arm, or start a new run."
                ],
                {"state": "unverified", "error": "arm-changed",
                 "run": run_id},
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
    if plan_entry["skipped"]:
        detail_text = "the declaration disables the gather step"
        if step["why"]:
            detail_text += f" — why: {step['why']}"
        detail_text += (
            "; the packet stands as a recorded absence for "
            "the steps that need it"
        )
        _set_entry(record, _step_entry(step, arm, "skipped", moment, detail_text))
        problem = _write_record(root, record)
        if problem:
            return _refusal(
                [f"flow gather: FAIL — {problem}"],
                {"state": "failed", "error": "record-unwritable",
                 "run": run_id},
            )
        lines = [
            "flow gather: the gather step is SKIPPED in "
            f"the declaration at {shown} — it does not "
            f"run, and the skip stands in the run record "
            f"(run {run_id}, tree {root})",
            "  gather — SKIPPED (enabled: false)"
            + (f" — why: {step['why']}" if step["why"] else ""),
            f"record: {_rel(root, _record_path(root, run_id))} "
            "— the packet stands as a recorded absence for "
            "the steps that need it.",
        ]
        return "PASS", lines, {
            "state": "skipped", "run": run_id, "arm": arm,
            "declaration": shown,
        }, record
    if arm == "assembly":
        return _run_assembly(
            root, record, step, task, moment, registry, packet_builder
        )
    return _run_agent(
        root, record, step, task, moment, existing, agent_executor,
        list(steps.values()),
    )


def _fail_step(
    root: Path,
    record: dict,
    step: dict,
    arm: str,
    moment: datetime,
    problem: str,
) -> tuple[str, list[str], dict, dict]:
    """Record a failed step and render it: an arm that
    cannot complete is a failed step in the record — never
    a fabricated packet, never a silent pass."""
    _set_entry(record, _step_entry(step, arm, "failed", moment, problem))
    write_problem = _write_record(root, record)
    lines = [
        f"flow gather: FAIL — the gather step's {arm} arm "
        f"could not complete (run {record['run']}, tree {root})",
        f"  gather — FAILED: {problem}",
        f"record: {_rel(root, _record_path(root, record['run']))} "
        "— the failure stands in the record as a failed "
        "step; no packet was fabricated.",
    ]
    if write_problem:
        lines.append(f"  and the record itself: {write_problem}")
    return "FAIL", lines, {
        "state": "failed", "run": record["run"], "arm": arm,
        "error": "arm-incomplete",
    }, record


def _run_assembly(
    root: Path,
    record: dict,
    step: dict,
    task: str,
    moment: datetime,
    registry,
    packet_builder,
) -> tuple[str, list[str], dict, dict]:
    text, targets, missing, problem = assemble_packet(
        root, task, registry, packet_builder
    )
    if problem:
        return _fail_step(root, record, step, "assembly", moment, problem)
    data = text.encode("utf-8")
    packet_path = run_dir(root, record["run"]) / PACKET_NAME
    try:
        packet_path.parent.mkdir(parents=True, exist_ok=True)
        packet_path.write_bytes(data)
    except OSError as exc:
        return _fail_step(
            root, record, step, "assembly", moment,
            f"the packet artefact ({_rel(root, packet_path)}) "
            f"cannot be written: {exc.strerror or exc}",
        )
    digest = hashlib.sha256(data).hexdigest()
    artefacts = {
        "packet": {
            "path": _rel(root, packet_path),
            "sha256": digest,
            "bytes": len(data),
        }
    }
    names = [name for name, _source in targets]
    _set_entry(
        record,
        _step_entry(
            step, "assembly", "done", moment,
            "assembled over "
            f"{len(targets)} target(s): {'; '.join(names)}",
            artefacts, {"targets": names},
        ),
    )
    write_problem = _write_record(root, record)
    if write_problem:
        return _refusal(
            [f"flow gather: FAIL — {write_problem}"],
            {"state": "failed", "error": "record-unwritable",
             "run": record["run"]},
        )
    lines = [
        "flow gather: PASS — the gather step ran its "
        f"assembly arm over {len(targets)} target(s) "
        f"(run {record['run']}, tree {root})",
        "  targets: "
        + "; ".join(f"{name} ({source})" for name, source in targets),
        f"  packet: {_rel(root, packet_path)} ({len(data)} "
        f"bytes, sha256 {digest})",
        "  sources missing: "
        + (", ".join(missing) if missing else "none"),
        f"record: {_rel(root, _record_path(root, record['run']))} "
        "— the packet stands as the run's packet artefact "
        "for the steps that need it.",
    ]
    return "PASS", lines, {
        "state": "done", "run": record["run"], "arm": "assembly",
        "packet": _rel(root, packet_path), "sha256": digest,
        "bytes": len(data), "targets": len(targets),
    }, record


def _assignment_lines(
    root: Path, record: dict, step: dict, artefact_rel: str
) -> list[str]:
    """The awaiting step rendered: the assignment a driver
    agent acts on — its language's reference, the task, the
    contracted artefact path, and the completing form. The
    language text itself stands in the record (and, for a
    bundled language, under doc skills)."""
    return [
        "flow gather: the gather step's agent arm is "
        f"assigned — run {record['run']} stands awaiting "
        f"its packet (tree {root})",
        f"  gather — agent step, language "
        f"{language_ref(step)}: run the one gather its "
        "language describes over the task, and deposit the "
        "packet at the contracted path.",
        f"  task: {_clip(record['task'], 240)}",
        f"  packet artefact: {artefact_rel} — the step "
        "completes when a non-empty packet stands there.",
        "  complete it with: gameright flow gather --run "
        f"{record['run']} --packet <the packet file>",
        f"record: {_rel(root, _record_path(root, record['run']))} "
        "— the assignment and the language text stand in "
        "the record.",
    ]


def _run_agent(
    root: Path,
    record: dict,
    step: dict,
    task: str,
    moment: datetime,
    existing: dict | None,
    agent_executor,
    steps: list | None = None,
) -> tuple[str, list[str], dict, dict]:
    run_id = record["run"]
    packet_path = run_dir(root, run_id) / PACKET_NAME
    artefact_rel = _rel(root, packet_path)
    if existing is not None and agent_executor is None:
        return "INFO", _assignment_lines(root, record, step, artefact_rel), {
            "state": "awaiting", "run": run_id, "arm": "agent",
            "language": language_ref(step),
        }, record
    language_text, problem = _language_text(root, step, steps)
    if problem:
        return _fail_step(root, record, step, "agent", moment, problem)
    assignment = {
        "task": task,
        "language": language_ref(step),
        "language_text": language_text,
        "artefact": artefact_rel,
        "artefact_path": packet_path,
        "run": run_id,
        "root": root,
    }
    if agent_executor is None:
        _set_entry(
            record,
            _step_entry(
                step, "agent", "awaiting", moment,
                "the assignment stands: the task and the "
                "step's language are recorded here, and the "
                f"packet artefact is owed at {artefact_rel}",
                {},
                {"assignment": {
                    "language": language_ref(step),
                    "language_text": language_text,
                    "artefact": artefact_rel,
                }},
            ),
        )
        write_problem = _write_record(root, record)
        if write_problem:
            return _refusal(
                [f"flow gather: FAIL — {write_problem}"],
                {"state": "failed", "error": "record-unwritable",
                 "run": run_id},
            )
        return "INFO", _assignment_lines(root, record, step, artefact_rel), {
            "state": "awaiting", "run": run_id, "arm": "agent",
            "language": language_ref(step),
        }, record
    failure = ""
    try:
        packet_path.parent.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        failure = (
            f"the run's home ({_rel(root, packet_path.parent)}) "
            f"cannot be created: {exc.strerror or exc}"
        )
    if not failure:
        try:
            agent_executor(assignment)
        except Exception as exc:  # the session is another agent's work
            failure = _clip(str(exc), 200) or type(exc).__name__
    data = b""
    if not failure:
        if not packet_path.is_file():
            failure = (
                "the agent session produced no packet "
                f"artefact at {artefact_rel} — the step's "
                "contract is a packet standing at that "
                "path; a gather that deposits nothing has "
                "not gathered"
            )
        else:
            data = packet_path.read_bytes()
            if not data.strip():
                failure = (
                    f"the packet artefact at {artefact_rel} "
                    "is empty — an empty packet satisfies "
                    "the step's contract for nothing"
                )
    if failure:
        return _fail_step(root, record, step, "agent", moment, failure)
    digest = hashlib.sha256(data).hexdigest()
    artefacts = {
        "packet": {
            "path": artefact_rel,
            "sha256": digest,
            "bytes": len(data),
        }
    }
    _set_entry(
        record,
        _step_entry(
            step, "agent", "done", moment,
            "the agent session's packet stands at the "
            "contracted path and satisfies the step's "
            "contract (present, non-empty)",
            artefacts,
        ),
    )
    write_problem = _write_record(root, record)
    if write_problem:
        return _refusal(
            [f"flow gather: FAIL — {write_problem}"],
            {"state": "failed", "error": "record-unwritable",
             "run": run_id},
        )
    lines = [
        "flow gather: PASS — the gather step ran its agent "
        f"arm (run {run_id}, tree {root})",
        f"  language: {language_ref(step)}",
        f"  packet: {artefact_rel} ({len(data)} bytes, "
        f"sha256 {digest})",
        f"record: {_rel(root, _record_path(root, run_id))} "
        "— the packet stands as the run's packet artefact "
        "for the steps that need it.",
    ]
    return "PASS", lines, {
        "state": "done", "run": run_id, "arm": "agent",
        "language": language_ref(step), "packet": artefact_rel,
        "sha256": digest, "bytes": len(data),
    }, record


# ---------------------------------------------------------------------------
# the handler.
# ---------------------------------------------------------------------------


class _DepositProblem(Exception):
    """The --packet deposit could not be made; its words are
    the failed step's detail."""


def _deposit_executor(shown_path: str):
    """The CLI's agent executor: deposit the packet file
    the agent session produced at the contracted path."""
    source = Path(shown_path).expanduser()

    def deposit(assignment: dict) -> None:
        try:
            data = source.read_bytes()
        except OSError as exc:
            raise _DepositProblem(
                f"the deposited packet at {shown_path} "
                f"could not be read ({exc.strerror or exc}) "
                "— the agent arm completes on a packet file "
                "that stands"
            ) from exc
        target: Path = assignment["artefact_path"]
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)

    return deposit


def _task(ctx, root: Path, run_arg: str) -> tuple[str, str]:
    """(task, problem): the run's task, from --task or
    --task-file — or, for a named run's continuation, from
    the run's own record (the completing invocation names
    the run, and the record carries its task)."""
    text = str(getattr(ctx.args, "task", "") or "").strip()
    file_arg = str(getattr(ctx.args, "task_file", "") or "")
    if text and file_arg:
        return "", (
            "the task is named twice — name it once, with "
            "--task or --task-file"
        )
    if file_arg:
        try:
            text = Path(file_arg).expanduser().read_text(
                encoding="utf-8-sig"
            ).strip()
        except (OSError, UnicodeDecodeError):
            return "", (
                f"the task file at {file_arg} could not be "
                "read as UTF-8 text — the task is the run's "
                "seed; name a readable file, or the task "
                "itself with --task"
            )
    if not text and run_arg:
        record, _problem = read_record(root, run_arg)
        if record is not None:
            text = str(record.get("task") or "").strip()
    if not text:
        return "", (
            "no task was named — the gather runs on a task "
            "(the run's seed): name it with --task or "
            "--task-file; a gather with no task gathers "
            "nothing"
        )
    return text, ""


def flow_gather(ctx) -> tuple[str, dict]:
    """Handler for ``gameright flow gather``."""
    declaration, root = _declaration_path(ctx)
    if declaration is None:
        ctx.out.line(
            "flow gather: no flow is declared for this "
            "tree — no --config named a declaration, and "
            f"design/flow.yaml does not stand in {root}. "
            "There is no gather step to run. Declare the "
            "tree's pipeline in design/flow.yaml first "
            "(flow check reads it), then run its gather."
        )
        return "FAIL", {"error": "no-declaration", "state": "unverified"}
    exp_shown, overrides, arms, exp_problems = _experiment(ctx)
    if exp_problems:
        return _refuse_experiment(ctx, "flow gather", exp_shown, exp_problems)
    experiment = (
        (exp_shown, overrides, arms) if exp_shown is not None else None
    )
    run_arg = str(getattr(ctx.args, "run", "") or "")
    task, problem = _task(ctx, root, run_arg)
    if problem:
        ctx.out.line(f"flow gather refused — {problem}")
        return "FAIL", {"error": "no-task", "state": "unverified"}
    packet_arg = str(getattr(ctx.args, "packet", "") or "")
    agent_executor = _deposit_executor(packet_arg) if packet_arg else None
    status, lines, fields, _record = execute_gather(
        root,
        declaration,
        task=task,
        run_id=run_arg or None,
        experiment=experiment,
        registry=ctx.registry,
        agent_executor=agent_executor,
    )
    ctx.out.extend(lines)
    return status, fields
