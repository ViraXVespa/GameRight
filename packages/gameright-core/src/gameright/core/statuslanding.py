"""The done-before-open gate (issue #538).

The landing-discipline checks a repo's CI runs —
changelog, prove, file-cap, roadmap derivation, demo
freshness — are deterministic and knowable before a
PR opens, yet the build loop kept running open → red
→ fix → green on exactly that family: 4 of the 8 PRs
DepthDriver's triage waves opened on 2026-12-13 were
red on it, and PR #1980's four reds before them were
the same. DepthDriver HQ's local fix is a pre-PR
landing gate; this command is the protocol generalized
into the base harness, in the status family: done-
before-open as a rendered verdict at the point of
action, not a paragraph a worker remembers.

``gameright status landing-check`` runs the checks
the *tree itself declares* and renders the verdict:
**PASS**, or **MISS with each miss's exact remediation
printed**. The boundaries the Author approved:

- **the preventable set is per-repo config.** The
  declaration is a file of the tree's own —
  ``design/landing.yaml`` by default, its path
  declarable in design/status.yaml under ``landing:``
  (layered top-level / profile like ``gates:``), or
  named directly with ``--config`` (and then the
  status config is not loaded at all — the gates-check
  ``--registry`` discipline). The harness carries the
  protocol, never a repo's list: no check name is
  baked into this module.
- **genuine test failures are signal, not
  discipline** — excluded by design, and the verdict
  says so on its face (the doctrine line below).
  Enforcement is declaration-shape only: nothing in a
  declaration says whether the command it names is a
  landing check or a test suite, and the gate does
  not pretend to detect intent — no name-matching, no
  command sniffing. What a repo declares is its own
  call; the doctrine line is printed on every run so
  the exclusion is never a silent one.
- **the consumer shape is a thin runner** over the
  repo's own declared entry points — the seam HQ's
  DD gate already has.

The declaration is written in the routes subset (no
YAML library enters core): one top-level key,
``checks:``, a mapping of entry name to entry, in
declaration order — that order is the run order:

    checks:
      changelog:
        run: gameright doc changelog check
        fix: Add the entry this change owes under changelog/unreleased/, in the pool's shape.
        timeout: 120

Each entry declares ``run:`` (the command) and
``fix:`` (the remediation its miss prints — required:
a check whose miss prints no remediation is the
paragraph this replaces, in data form), and may
declare ``timeout:`` in seconds. Values are
single-line: the subset has no wrapped form, so a
long ``fix:`` stands whole on its own line, as the
example shows. Unknown keys at
either level, a missing ``run:``/``fix:``, or a
``timeout:`` that is not a positive whole number are
config problems in plain words, and a malformed
declaration runs nothing: refusals come before any
run, as everywhere in this family.

A declaration may also carry a second top-level
section, ``direct:`` — the steps the repo runs
*outside* the gate, named in the declaration itself:

    direct:
      code-map: runs as its own CI job; the gate does not repeat it

Each entry is a step name with a single-line note
saying why it runs direct (or no note at all). The
section is optional: absent means empty, never an
error, so declarations written before it existed
keep working unchanged. A name may stand in only
one of the two sections — a step both declared and
named direct is a contradiction the parse refuses
in plain words.

The section exists because of the coverage read
(issue #659). The harness generates a tree's CI
workflows (``setup ci``), so it knows the check set
CI carries for the tree — yet a declaration could
name a partial preventable set and nothing, anywhere,
said what it did *not* cover: DepthDriver's CI ran
the code-map check as its own job while its landing
declaration named neither the check nor the direct
steps (those lived in a programme record elsewhere),
and the gap stayed silent until a PR passed the gate
and failed CI on an unmapped module. So every run
that renders a verdict over a declaration it read
also reads the tree's workflow files under
``.github/workflows/``, collects the harness check
jobs they carry (the ``setup ci`` surface names),
and prints the **uncovered set**: the CI checks
named neither under ``checks:`` nor under
``direct:``. The line is a warning class, not a
failure — a repo may run a check outside its gate
deliberately — but the check is named *somewhere*:
declared, listed direct, or printed uncovered.
Silence is the only state the machinery refuses.
A workflow file whose shape has drifted past the
read (no ``jobs:`` section, a line under it that is
not a job entry, bytes that are not UTF-8) is named
as unread with its problem, never guessed at; a
tree with no workflow files names that absence the
same way, and the verdict over the declared set is
unchanged either way — the coverage read examines
a universe the verdict does not stand on, and says
so when it could not examine it.

Execution follows the statusmechanism substrate
discipline: each ``run:`` is split with ``shlex`` and
run **without a shell**, in the tree root as the
working directory, the environment inherited, stdin
closed (a declared check that waits on input gets
EOF, not a hang). No shell means no pipes or
redirection in a declaration — a declaration is an
argv, which is a safety property, not a limitation.
**All entries run**, even past a miss: the verdict
names every miss in one pass, because stopping at
the first would rebuild the open → red → fix loop
inside the gate. Output is captured as bytes and
decoded UTF-8 with replacement — the gate reads other
tools' output, which is not guaranteed UTF-8, and a
decode crash must never be the gate's answer.

Exit/output mapping: exit 0 is a pass (one line per
entry: its name, exit and duration). A non-zero exit
is a **miss**: the verdict prints the entry's ``fix:``
text **verbatim** first, then the tail of its
captured output (the last 10 lines, labelled with the
full count) as the evidence. The remediation leads
because it is the payload the contract's stdout
budget must never truncate away; the tail is bounded
for the same reason. (The design comment on #538
ordered tail-then-fix at 20 lines; the budget is the
revision's reason, recorded on the PR.)

Timeout: per entry, from its ``timeout:`` or
``DEFAULT_TIMEOUT``. A timed-out entry is killed.
A timeout is not a miss — the check did not answer —
so it lands in the **unrunnable** class: a declared
entry that cannot be run (its command cannot be
started, does not split into an argv, or times out)
is a named defect of the run, never silently skipped
and never a pass.

The run's state is one of ``clear`` (every entry ran
and exited 0 → PASS), ``missed`` (a non-zero exit,
none unrunnable → MISS, exit FAIL), ``defective``
(an unrunnable entry, or a malformed declaration),
and ``unverified`` (the declaration could not be
read, or none is declared anywhere) — never a
vacuous PASS over a set the gate did not read.
Provenance rides on the verdict's face: the
declaration's path, the tree, the read instant, and
every entry's declared command beside its outcome.
The gate itself writes nothing; a declared check's
own writes are that check's business, as the
family's baseline savers already establish.

MCP classification (see ``gameright.core.mcp.ACCESS``):
``status landing-check`` is a **write**, and MCP
dispatch refuses it outright (the ``doc mcp`` shape):
the call executes the tree's declared commands, which
is a local CLI surface — a caller who could name a
tree and its config through the server would hold
arbitrary code execution by declaration.
"""
from __future__ import annotations

import os
import shlex
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path

from . import statuspacket
from .ciworkflow import NO_JOB_SURFACES, SURFACE_ORDER
from .found import (
    Found,
    _clip,
    _content_line,
    _root,
    _subset_scan_problem,
    _yaml_scalar,
    parse_routes,
)
from .statuspacket import _iso
from .statusreport import _resolve

LANDING_REL = "design/landing.yaml"
ENTRY_KEYS = ("run", "fix", "timeout")
DEFAULT_TIMEOUT = 600
TAIL_LINES = 10

WORKFLOWS_REL = ".github/workflows"
# The check surfaces that carry a CI job — the vocabulary
# the coverage read compares a declaration against. deps
# is detected by setup ci but deliberately given no job
# (ciworkflow.NO_JOB_SURFACES), so it can never stand in
# a workflow's jobs: and never in the uncovered set.
JOB_SURFACES = tuple(
    key for key in SURFACE_ORDER if key not in NO_JOB_SURFACES
)

DOCTRINE = (
    "This gate runs the preventable checks the "
    "declaration names. Test suites are not landing "
    "checks: a failing test is signal, not a "
    "discipline miss, and this verdict says nothing "
    "about tests."
)

PROVENANCE = (
    "the declaration read fresh from {path} at {at}; "
    "entries ran in declaration order in {root}; the "
    "gate wrote nothing"
)


# ---------------------------------------------------------------------------
# the parse — pure over the declaration's text.
# ---------------------------------------------------------------------------


def parse_declaration(
    text: str,
) -> tuple[list[dict], list[dict], list[str]]:
    """(entries, direct, problems) for one declaration's
    text: each check entry {name, run, fix, timeout} in
    declaration order, each direct step {name, note} in
    declaration order, and every shape problem in plain
    words. A declaration with problems runs nothing —
    the caller renders them as the refusal."""
    problems: list[str] = []
    scan = _subset_scan_problem(
        text, "landing", lambda line: _clip(line, 80),
        remedy="values are single-line: a wrapped value does not "
        "continue on the next line, so the whole value "
        "belongs on its key's line",
    )
    if scan:
        return [], [], [f"the declaration is not readable: {scan}"]
    data = parse_routes(text)
    for key in data:
        if key not in ("checks", "direct"):
            problems.append(
                f"the declaration names unknown key {key!r} — "
                "a landing declaration declares only checks "
                "and direct"
            )
    raw_checks = data.get("checks")
    if raw_checks is None:
        problems.append(
            "the declaration declares no checks — a landing "
            "declaration names at least one check under checks:"
        )
        return [], [], problems
    if not isinstance(raw_checks, dict):
        problems.append(
            f"checks must be a mapping of check name to its "
            f"entry (run:, fix:, an optional timeout:), "
            f"not {raw_checks!r}"
        )
        return [], [], problems
    if not raw_checks:
        problems.append(
            "the declaration declares no checks — a landing "
            "declaration names at least one check under checks:"
        )
        return [], [], problems
    entries: list[dict] = []
    for name, raw in raw_checks.items():
        where = f"check {name!r}"
        if not isinstance(raw, dict):
            problems.append(
                f"{where} must be a mapping of run:, fix: and "
                f"an optional timeout:, not {raw!r}"
            )
            continue
        for key in raw:
            if key not in ENTRY_KEYS:
                problems.append(
                    f"{where} names unknown key {key!r} — an "
                    "entry declares only run, fix, timeout"
                )
        run = raw.get("run")
        if not isinstance(run, str) or not run.strip():
            problems.append(
                f"{where} declares no run: — an entry names "
                "the command that runs the check"
            )
            run = ""
        fix = raw.get("fix")
        if not isinstance(fix, str) or not fix.strip():
            problems.append(
                f"{where} declares no fix: — an entry names "
                "the remediation its miss prints; a check "
                "whose miss prints no fix is a paragraph in "
                "data form"
            )
            fix = ""
        timeout = DEFAULT_TIMEOUT
        raw_timeout = raw.get("timeout")
        if raw_timeout is not None:
            try:
                timeout = int(str(raw_timeout).strip())
            except ValueError:
                timeout = 0
            if timeout <= 0:
                problems.append(
                    f"{where} timeout is {raw_timeout!r}; a "
                    "timeout is a positive whole number of "
                    "seconds"
                )
                timeout = DEFAULT_TIMEOUT
        entries.append(
            {
                "name": str(name),
                "run": run.strip(),
                "fix": fix.strip(),
                "timeout": timeout,
            }
        )
    direct = _parse_direct(data.get("direct"), problems)
    declared = {entry["name"] for entry in entries}
    for step in direct:
        if step["name"] in declared:
            problems.append(
                f"step {step['name']!r} is named both as a "
                "declared check and as a direct step — it is "
                "one or the other: a declared check runs in "
                "the gate, a direct step is named as running "
                "outside it"
            )
    if problems:
        return [], [], problems
    return entries, direct, []


def _parse_direct(raw_direct, problems: list[str]) -> list[dict]:
    """The declaration's direct steps: [{name, note}] in
    declaration order. An absent section is an empty
    list, never a problem — declarations written before
    the section existed keep working. A present section
    is a mapping of step name to a single-line note (or
    to nothing, for a name that needs no note); any
    other shape is a problem in plain words, appended
    to ``problems``."""
    if raw_direct is None:
        return []
    if not isinstance(raw_direct, dict):
        problems.append(
            f"direct must be a mapping of step name to the "
            f"note saying why it runs outside the gate, "
            f"not {raw_direct!r}"
        )
        return []
    direct: list[dict] = []
    for name, raw in raw_direct.items():
        if isinstance(raw, str):
            note = raw.strip()
        elif isinstance(raw, dict) and not raw:
            note = ""
        else:
            problems.append(
                f"direct step {name!r} must name a "
                f"single-line note or nothing, not {raw!r}"
            )
            note = ""
        direct.append({"name": str(name), "note": note})
    return direct


# ---------------------------------------------------------------------------
# the coverage read — the checks the tree's CI runs, read
# from its workflow files, against the declaration.
# ---------------------------------------------------------------------------


def _workflow_jobs(text: str) -> tuple[list[str], str]:
    """(job names, problem) for one workflow file's text:
    the keys under the top-level ``jobs:`` section, in
    file order. The read is a line scan in the subset
    spirit — a workflow is the repo's own file, in its
    own idiom, and the scan takes only what the shape
    plainly gives: the first indent level under ``jobs:``
    is the job level, deeper lines are job bodies, and
    the section ends at the next top-level key. A line
    at the job level that is not a job entry, or a file
    with no ``jobs:`` section at all, is a problem in
    plain words and no job names are taken from the
    file — a drifted shape is named, never guessed at."""
    jobs: list[str] = []
    in_jobs = False
    job_indent: int | None = None
    for raw in text.splitlines():
        content = _content_line(raw)
        if content is None:
            continue
        stripped, indent = content
        if not in_jobs:
            if indent != 0:
                continue
            key, sep, value = stripped.partition(":")
            if not sep or _yaml_scalar(key) != "jobs":
                continue
            if value.strip() == "{}":
                return [], ""
            if value.strip():
                return [], (
                    "its jobs: section does not stand as a "
                    "mapping of job name to job"
                )
            in_jobs = True
            continue
        if indent == 0:
            break
        if job_indent is None:
            job_indent = indent
        if indent < job_indent:
            break
        if indent > job_indent:
            continue
        key, sep, _value = stripped.partition(":")
        if not sep or stripped.startswith("- "):
            return [], (
                f"the line {stripped!r} stands under jobs: "
                "but is not a job entry"
            )
        jobs.append(str(_yaml_scalar(key)))
    if not in_jobs:
        return [], "the file declares no jobs: section"
    return jobs, ""


def read_ci_checks(root: Path) -> dict:
    """The coverage read's CI half for one tree:
    {state, checks, unread, files}. ``checks`` is the
    harness check jobs the tree's workflow files carry
    — job names among JOB_SURFACES, in surface order,
    however the repo wired them (the generated checks
    workflow or its own). ``unread`` names each workflow
    file the read could not take, with its problem;
    state is ``read`` (every workflow file read),
    ``partial`` (some read, some named unread — the
    checks are a floor, not the whole set), ``unread``
    (workflow files stand but none could be read) or
    ``absent`` (no workflow files stand). The read
    never guesses: a file it cannot take contributes
    its name and problem, not an invented job set."""
    folder = root / WORKFLOWS_REL
    files: list[Path] = []
    if folder.is_dir():
        files = sorted(
            path
            for path in folder.iterdir()
            if path.is_file() and path.suffix in (".yml", ".yaml")
        )
    if not files:
        return {"state": "absent", "checks": [], "unread": [], "files": 0}
    found: set[str] = set()
    unread: list[dict] = []
    for path in files:
        rel = f"{WORKFLOWS_REL}/{path.name}"
        try:
            text = path.read_bytes().decode("utf-8")
        except (OSError, UnicodeDecodeError):
            unread.append(
                {"file": rel, "problem": "the file cannot be read as UTF-8 text"}
            )
            continue
        jobs, problem = _workflow_jobs(text)
        if problem:
            unread.append({"file": rel, "problem": problem})
            continue
        found.update(job for job in jobs if job in JOB_SURFACES)
    checks = [key for key in JOB_SURFACES if key in found]
    if not unread:
        state = "read"
    elif len(unread) < len(files):
        state = "partial"
    else:
        state = "unread"
    return {
        "state": state,
        "checks": checks,
        "unread": unread,
        "files": len(files),
    }


def _coverage_lines(coverage: dict, uncovered: list[str]) -> list[str]:
    """The verdict's coverage lines: the uncovered set
    by name, or the empty set said so, or the read's
    own failure named — never silence over a universe
    the read did not examine."""
    state = coverage["state"]
    if state == "absent":
        return [
            f"coverage: no CI workflow stands under "
            f"{WORKFLOWS_REL}/, so the checks CI runs could "
            "not be read — the declaration's coverage of "
            "CI is unexamined on this run, and the verdict "
            "above covers the declared set alone"
        ]
    lines: list[str] = []
    for item in coverage["unread"]:
        lines.append(
            f"coverage: {item['file']} could not be read "
            f"({item['problem']}), so the checks it carries "
            "are unknown — nothing is guessed from it"
        )
    if state == "unread":
        lines.append(
            "coverage: no workflow file could be read, so "
            "the set of checks CI runs is unknown and the "
            "declaration's coverage of CI is unexamined on "
            "this run"
        )
        return lines
    read_word = (
        f"read from {coverage['files']} workflow file(s) "
        f"under {WORKFLOWS_REL}/"
    )
    if state == "partial":
        read_word += (
            f" ({len(coverage['unread'])} named unread above, "
            "so the set read is a floor, not the whole)"
        )
    if uncovered:
        names = ", ".join(uncovered)
        pronoun = "it" if len(uncovered) == 1 else "them"
        lines.append(
            f"coverage: uncovered — CI runs {names}, and "
            f"the declaration neither declares {pronoun} "
            f"nor names {pronoun} direct. A check may run "
            "outside the gate deliberately, but it is named "
            "somewhere: declared under checks:, listed "
            "under direct:, or printed here"
        )
    else:
        lines.append(
            f"coverage: every check CI runs is declared "
            f"or named direct — {len(coverage['checks'])} "
            f"CI check(s) {read_word}, and the uncovered "
            "set is empty"
        )
    return lines


# ---------------------------------------------------------------------------
# the run — every declared entry, in declaration order.
# ---------------------------------------------------------------------------


def _run_entry(entry: dict, root: Path) -> dict:
    """One entry's outcome: {name, run, fix, outcome,
    detail, seconds, tail, output_lines} — outcome one
    of passed / missed / unrunnable. The command runs
    without a shell in the tree root, stdin closed;
    any failure to run is the unrunnable class with
    the problem named, never an exception past here."""
    outcome = {
        "name": entry["name"],
        "run": entry["run"],
        "fix": entry["fix"],
        "outcome": "unrunnable",
        "detail": "",
        "seconds": 0.0,
        "tail": [],
        "output_lines": 0,
    }
    try:
        tokens = [
            os.path.expanduser(token)
            for token in shlex.split(entry["run"])
        ]
    except ValueError as exc:
        outcome["detail"] = (
            f"the declared command does not split into an "
            f"argv ({exc})"
        )
        return outcome
    if not tokens:
        outcome["detail"] = "the declared command is empty"
        return outcome
    started = time.monotonic()
    try:
        result = subprocess.run(
            tokens,
            capture_output=True,
            stdin=subprocess.DEVNULL,
            timeout=entry["timeout"],
            cwd=str(root),
        )
    except subprocess.TimeoutExpired:
        outcome["seconds"] = time.monotonic() - started
        outcome["detail"] = (
            f"it timed out after {entry['timeout']}s and "
            "was killed — the check did not answer"
        )
        return outcome
    except OSError as exc:
        outcome["seconds"] = time.monotonic() - started
        outcome["detail"] = f"the command could not be run ({exc})"
        return outcome
    outcome["seconds"] = time.monotonic() - started
    text = result.stdout.decode("utf-8", "replace") if result.stdout else ""
    lines = text.splitlines()
    outcome["output_lines"] = len(lines)
    outcome["tail"] = lines[-TAIL_LINES:]
    outcome["outcome"] = "passed" if result.returncode == 0 else "missed"
    outcome["detail"] = f"exit {result.returncode}"
    return outcome


def _entry_lines(outcome: dict) -> list[str]:
    """One entry's lines on the verdict: the outcome,
    its declared command, and — for a miss — the fix
    verbatim, then the bounded output tail."""
    name = outcome["name"]
    seconds = f"{outcome['seconds']:.1f}s"
    if outcome["outcome"] == "passed":
        return [
            f"ok {name} — {outcome['detail']} in {seconds} "
            f"({outcome['run']})"
        ]
    if outcome["outcome"] == "unrunnable":
        return [
            f"UNRUNNABLE {name} — {outcome['detail']} "
            f"({outcome['run']}); this entry did not run, "
            "and nothing was skipped silently"
        ]
    lines = [
        f"MISS {name} — {outcome['detail']} in {seconds} "
        f"({outcome['run']})",
        f"Fix: {outcome['fix']}",
    ]
    if outcome["output_lines"]:
        lines.append(
            f"output (last {len(outcome['tail'])} of "
            f"{outcome['output_lines']} line(s)):"
        )
        lines.extend(f"  {line}" for line in outcome["tail"])
    else:
        lines.append("output: the check printed nothing")
    return lines


def run_landing_check(
    config_path: Path,
    root: Path,
    *,
    now: datetime | None = None,
) -> tuple[Found, dict]:
    """(Found, detail) for one gate run over one
    declaration file. A declaration that is not a file,
    or cannot be read as UTF-8 text, is ``unverified``
    with the problem named; a malformed declaration is
    ``defective`` and runs nothing. Nothing is written
    by the gate in any state."""
    moment = now if now is not None else datetime.now(timezone.utc)
    config = str(config_path)
    if not config_path.is_file():
        return _unverified(
            config, "the path is not a file", moment
        )
    try:
        text = config_path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError):
        return _unverified(
            config, "the file cannot be read as UTF-8 text", moment
        )
    entries, direct, problems = parse_declaration(text)
    if problems:
        lines = [
            "landing check refused — the declaration at "
            f"{config} is malformed, and a malformed "
            "declaration runs nothing:"
        ]
        lines.extend(f"- {problem}" for problem in problems)
        fields = {
            "state": "defective",
            "checks": 0,
            "passed": 0,
            "missed": 0,
            "unrunnable": 0,
            "config": config,
            "error": "malformed-declaration",
        }
        return Found(lines=lines, status="FAIL", fields=fields), {
            "entries": [],
            "direct": [],
            "outcomes": [],
            "problems": problems,
            "coverage": None,
        }
    outcomes = [_run_entry(entry, root) for entry in entries]
    passed = sum(1 for o in outcomes if o["outcome"] == "passed")
    missed = sum(1 for o in outcomes if o["outcome"] == "missed")
    unrunnable = sum(1 for o in outcomes if o["outcome"] == "unrunnable")
    if unrunnable:
        state = "defective"
    elif missed:
        state = "missed"
    else:
        state = "clear"
    word = {
        "clear": "PASS",
        "missed": "MISS",
        "defective": "DEFECTIVE",
    }[state]
    lines = [
        f"landing check: {word} — {passed} of "
        f"{len(outcomes)} declared check(s) passed, "
        f"{missed} missed, {unrunnable} unrunnable "
        f"(declaration {config}, tree {root})",
        DOCTRINE,
    ]
    for outcome in outcomes:
        lines.extend(_entry_lines(outcome))
    coverage = read_ci_checks(root)
    named = {entry["name"] for entry in entries} | {
        step["name"] for step in direct
    }
    uncovered = [
        name for name in coverage["checks"] if name not in named
    ]
    lines.extend(_coverage_lines(coverage, uncovered))
    lines.append(
        "provenance: "
        + PROVENANCE.format(path=config, at=_iso(moment), root=root)
        + "."
    )
    fields = {
        "state": state,
        "checks": len(outcomes),
        "passed": passed,
        "missed": missed,
        "unrunnable": unrunnable,
        "config": config,
        "ci_checks": len(coverage["checks"]),
        "uncovered": len(uncovered),
        "coverage": coverage["state"],
    }
    status = "PASS" if state == "clear" else "FAIL"
    return Found(lines=lines, status=status, fields=fields), {
        "entries": entries,
        "direct": direct,
        "outcomes": outcomes,
        "problems": [],
        "coverage": {**coverage, "uncovered": uncovered},
    }


def _unverified(
    config: str, problem: str, moment: datetime
) -> tuple[Found, dict]:
    lines = [
        f"landing check refused — the declaration at "
        f"{config} could not be read ({problem}), so no "
        "check ran and no verdict stands on this run."
    ]
    fields = {
        "state": "unverified",
        "checks": 0,
        "passed": 0,
        "missed": 0,
        "unrunnable": 0,
        "config": config,
        "error": "declaration-unreadable",
    }
    return Found(lines=lines, status="FAIL", fields=fields), {
        "entries": [],
        "direct": [],
        "outcomes": [],
        "problems": [problem],
        "coverage": None,
    }


# ---------------------------------------------------------------------------
# the handler.
# ---------------------------------------------------------------------------


def _refusal(ctx, lines: list[str], error: str) -> tuple[str, dict]:
    ctx.out.extend(lines)
    return "FAIL", {"error": error}


def landing_check(ctx) -> tuple[str, dict]:
    """Handler for ``gameright status landing-check``."""
    args = ctx.args
    config_arg = str(getattr(args, "config", "") or "")
    root = _root(ctx)
    if config_arg:
        # The declaration is the run's only config input
        # (the gates-check --registry discipline): the
        # status config is not loaded at all.
        found, _detail = run_landing_check(
            Path(config_arg).expanduser(), root
        )
        ctx.out.extend(found.lines)
        return found.status, dict(found.fields)
    config, problems = statuspacket.load_config(root)
    if problems:
        return _refusal(
            ctx, problems + ["The gate did not run."], "bad-config"
        )
    requester = str(
        getattr(args, "requester", "")
        or statuspacket.DEFAULT_REQUESTER
    )
    watch = statuspacket.resolve_watch(config, requester, None, "", "")
    if watch.landing:
        declared = _resolve(root, watch.landing)
    elif (root / LANDING_REL).is_file():
        declared = root / LANDING_REL
    else:
        return _refusal(
            ctx,
            [
                "landing check: no landing checks are "
                "declared for this tree — no --config named "
                "a declaration, design/status.yaml declares "
                f"no landing: path, and {LANDING_REL} does "
                f"not stand in {root}. The gate renders no "
                "verdict over a set it did not read. Declare "
                f"the tree's preventable checks in "
                f"{LANDING_REL}: one checks: entry per "
                "check, each with its run: command and the "
                "fix: its miss prints."
            ],
            "no-declaration",
        )
    found, _detail = run_landing_check(declared, root)
    ctx.out.extend(found.lines)
    return found.status, dict(found.fields)
