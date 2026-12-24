"""watchcourse — the stale-PR merge-up and regeneration
course (issue #1929).

The course mechanizes the settling seat's fallback
form. A pull request can stand red for one reason
alone: the base moved under it, and its generated
surfaces and baselines lag the landing — the baselines
refusals and forked chains, stale generated surfaces,
the catalogs class, the moved ratchets, across however
many checks carry them. The standing generated-stale
form (issue #1846) covers only the PR failing solely
the ``generated`` check; the treadmill specimen
(issue #1811's settling record, PR #1863) stood red
across four checks at once — prove, generated, tests,
affected-tests — every one of them staleness in its
ground, and the course a seat ran by hand over it
raced a main that lands hourly until the desk settled
the PR by closing it unmerged with the build
preserved. This module is that course, unattended.

The course is a read door in the standing shape. It
reads the board itself — the PR, its head's check
runs, and every failing check's own lines (its
annotations and its job log) — and speciates the red
from those lines, never from a check's name alone,
through a closed set of tells drawn from the standing
tools' own vocabularies: the baselines derivation's
refusals and the banked-record states, the generated
surfaces' stale statements, the catalogs check's
derived-content payload. A check speciates as the
staleness class only when every failure block and
every failure-stating line in it carries a tell; a
check whose red carries no tell — a failed case, an
exception no tell names — stops the course before any
git act, and the stop, with the lines read, is stated
on the PR's face. Lines that state no ground (the
verdict lines, the suite headings, the runner's own
carriage) are never judged as grounds, mirroring the
prove triage's discipline: the heading is judged by
its body, the RESULT line is the verdict, not the
reason.

A speciation that stands whole completes the
stale-course condition in the verdict core — the read
is recorded for the head (``watchverdict.
note_stale_course``) and the transition fired from
this door alone, never from a settle path, because no
delivery carries the speciation — and the reconcile
act serves it in its course form: the merge-up, the
regeneration, the record-by-record re-bank in the
derivation's own form, the verify read, and the
course's re-proof of the failing checks' local forms
over the composed tree, all before the push. The
course never lands or merges the PR it serves, and
never cures a defect it meets: it stops, and the stop
stands on the PR's face.

The command form registers an unregistered PR under
the course's own destination in the act — the
registration is how the act's events carry a
destination, and ``watch unregister`` reverses it —
and says so on its output. The seams (the board read,
the act, the record, the re-proof) inject for the
suite's proof, as the reconcile act's do.
"""
from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

from . import suiterun, watch, watchact, watchverdict
from .found import github_stand_down, read_only_stand_down

# The staleness tells, drawn from the standing tools'
# own vocabularies, each paired with the species it
# names. A tell is a line-shape the staleness class
# states in its own words; a line carrying none is
# not the class, however the check is named.
STALE_TELLS: tuple[tuple[str, str], ...] = (
    ("baselines only ever move down", "baseline banking"),
    ("RESULT FAIL baselines=", "baseline banking"),
    ("baseline-beyond-growth", "baseline banking"),
    ("standing heads", "baseline banking"),
    ("would rise", "baseline banking"),
    ("STALE\t", "baseline banking"),
    ("DUPE-STALE\t", "baseline banking"),
    ("is stale against", "stale generated surface"),
    ("stale generated", "stale generated surface"),
    ("derived content: the landing regeneration",
     "stale generated surface"),
    ("carries no row for", "stale generated surface"),
    ("stale: the ", "stale generated surface"),
)

# Lines that state no ground and are never judged:
# the runner's carriage, the workflow commands, the
# suite headings (judged by their bodies), and the
# bare verdict lines (the verdict, not the reason —
# a verdict line carrying a tell is judged by it).
_CARRIAGE_PREFIXES = (
    "Process completed with exit code",
    "SUITE FAIL:",
    "SUITE PASS:",
    "Failing suites:",
    "Node.js 20 is deprecated",
    "::",
)
_ANSI_RE = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")
_TIMESTAMP_RE = re.compile(
    r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?Z\s+"
)
_CASE_FAIL_RE = re.compile(r"^case \S+: (FAIL|UNRUNNABLE)\b")
_CHECK_HEADING_RE = re.compile(r"^check \S+: (FAIL|PASS|SKIP)\b")
_FAILURE_LINE_RE = re.compile(
    r"^(FAIL\b|FAIL\t|ERROR\b|RESULT FAIL|problem:|stale:)"
)
_DOTTED_RE = re.compile(r"\(([\w.]+)\)")


def _clean_lines(raw: list[str]) -> list[str]:
    """One check's raw board lines in judged form:
    ANSI carriage stripped, the log's timestamp
    prefixes stripped, blank lines dropped."""
    out: list[str] = []
    for line in raw:
        line = _ANSI_RE.sub("", line)
        line = _TIMESTAMP_RE.sub("", line).rstrip()
        if line.strip():
            out.append(line)
    return out


def _is_carriage(line: str) -> bool:
    if line.startswith(_CARRIAGE_PREFIXES):
        return True
    if _CHECK_HEADING_RE.match(line):
        return True
    if line.startswith("RESULT ") and not _tells_in(line):
        return True
    return False


def _tells_in(line: str) -> list[str]:
    return [species for tell, species in STALE_TELLS if tell in line]


def speciate_check(name: str, raw_lines: list[str]) -> dict:
    """Speciate one failing check from its own lines.
    Returns ``{name, species, tests, stop, lines}``:
    on a staleness read, ``species`` names the class
    (the distinct tell species, in tell order) and
    ``tests`` carries the board-named failing tests
    the re-proof re-runs; on a stop, ``stop`` names
    the species the red speciated as — "real defect"
    when a failure block or line states a ground no
    tell names, "indeterminate" when the lines carry
    no failure ground to judge at all — and ``lines``
    carries the grounds read, for the stop's record.
    A failed case speciates as a real defect on the
    prove triage's own rule, before any tell is
    weighed."""
    lines = _clean_lines(raw_lines)
    judged = [line for line in lines if not _is_carriage(line)]
    for line in judged:
        if _CASE_FAIL_RE.match(line):
            return {
                "name": name, "species": None, "tests": [],
                "stop": "real defect", "lines": [line],
            }
    blocks = suiterun.parse_failure_blocks("\n".join(judged))
    tests: list[str] = []
    species: list[str] = []
    if blocks:
        for _kind, test, exc in blocks:
            match = _DOTTED_RE.search(test)
            if match:
                tests.append(match.group(1))
            found = _tells_in(exc)
            if not found:
                return {
                    "name": name, "species": None, "tests": tests,
                    "stop": "real defect", "lines": [exc],
                }
            for item in found:
                if item not in species:
                    species.append(item)
        return {
            "name": name, "species": ", ".join(species),
            "tests": tests, "stop": None, "lines": [],
        }
    failure_lines = [
        line for line in judged
        if _FAILURE_LINE_RE.match(line) or "refus" in line
    ]
    if not failure_lines:
        return {
            "name": name, "species": None, "tests": [],
            "stop": "indeterminate",
            "lines": judged[:5],
        }
    for line in failure_lines:
        found = _tells_in(line)
        if not found:
            return {
                "name": name, "species": None, "tests": [],
                "stop": "real defect", "lines": [line],
            }
        for item in found:
            if item not in species:
                species.append(item)
    return {
        "name": name, "species": ", ".join(species),
        "tests": tests, "stop": None, "lines": [],
    }


def speciate(failing: list[dict]) -> tuple[list[dict] | None, dict | None]:
    """Speciate a settled-red PR's failing set whole.
    Returns (speciated, None) when every failing check
    speciates as the staleness class — the speciated
    rows in the read's recorded form — or (None, stop)
    at the first check that does not, the stop naming
    the check, its species, and the lines read."""
    speciated: list[dict] = []
    for check in failing:
        read = speciate_check(check.get("name") or "", check.get("lines") or [])
        if read["stop"]:
            return None, {
                "check": read["name"],
                "species": read["stop"],
                "lines": read["lines"],
            }
        speciated.append({
            "name": read["name"],
            "species": read["species"],
            "tests": read["tests"],
        })
    return speciated, None


def _gh_json(path: str):
    proc = subprocess.run(
        ["gh", "api", path], capture_output=True, text=True,
    )
    if proc.returncode != 0:
        raise RuntimeError(
            f"gh api {path} refused: "
            + (proc.stderr.strip().splitlines() or [""])[-1]
        )
    return json.loads(proc.stdout)


def _gh_text(path: str) -> str:
    # --allow-escape-sequences: a job log carries the
    # runner's own escape sequences, and gh refuses to
    # emit such a response without the flag — without
    # it the log leg silently reads empty and a
    # staleness red speciates indeterminate on its
    # annotations alone (the PR #1863 rehearsal's
    # finding, issue #1929).
    proc = subprocess.run(
        ["gh", "api", "--allow-escape-sequences", path],
        capture_output=True, text=True,
    )
    if proc.returncode != 0:
        return ""
    return proc.stdout


def default_board(repo: str, pr: int) -> dict:
    """The production board read: the PR, its head's
    check runs (the canonical read), and every failing
    check's own lines — its failure annotations and
    its job log, the log bounded to its last 600
    lines, where a run's failure blocks stand repeated
    in its summary. Returns ``{pr, runs, failing}``:
    the PR object, the run facts in the verdict
    core's own shape, and the failing checks with
    their lines."""
    pr_obj = _gh_json(f"repos/{repo}/pulls/{int(pr)}")
    sha = (pr_obj.get("head") or {}).get("sha") or ""
    payload = _gh_json(
        f"repos/{repo}/commits/{sha}/check-runs?per_page=100"
    )
    runs: list[dict] = []
    failing: list[dict] = []
    for run in payload.get("check_runs") or []:
        fact = {
            "name": run.get("name") or "",
            "status": run.get("status") or "",
            "conclusion": run.get("conclusion"),
            "head_sha": run.get("head_sha") or sha,
        }
        runs.append(fact)
        if fact["status"] != "completed":
            continue
        if (fact["conclusion"] or "") in watchverdict.GREEN_CONCLUSIONS:
            continue
        lines: list[str] = []
        annotations = _gh_json(
            f"repos/{repo}/check-runs/{run['id']}/annotations"
        )
        for note in annotations or []:
            if (note.get("annotation_level") or "") != "failure":
                continue
            title = note.get("title") or ""
            message = note.get("message") or ""
            lines.append(f"{title}: {message}" if title else message)
        details = run.get("details_url") or ""
        match = re.search(r"/job/(\d+)", details)
        if match:
            log = _gh_text(
                f"repos/{repo}/actions/jobs/{match.group(1)}/logs"
            )
            if log:
                lines.extend(log.splitlines()[-600:])
        failing.append({"name": fact["name"], "lines": lines})
    return {"pr": pr_obj, "runs": runs, "failing": failing}


def _stop_record(stop: dict) -> str:
    lines = [
        "Reconciliation course — stopped before any act (issue #1929).",
        "",
        f"- the course speciated {stop['check']}'s red from its own "
        f"lines as {stop['species']}: no staleness tell names it, so "
        "the course does not serve this PR",
    ]
    for line in stop.get("lines") or []:
        lines.append(f"- the lines read: {line}")
    lines.append(
        "- the PR stands untouched past this stop: no merge was "
        "made, nothing was pushed"
    )
    return "\n".join(lines)


def _flag_record(flag: dict) -> str:
    return "\n".join([
        "Reconciliation course — stopped (issue #1929).",
        "",
        f"- the reconcile act flagged {flag.get('flag') or 'a defect'} "
        "over the composed tree, and the course pushed nothing",
        f"- the ground: {flag.get('issue') or ''}",
        "- the PR stands as it stood; the course's local work stands "
        "unpushed in its checkout",
    ])


def run_course(state, entry, *, board, checkout, record=None, reprove=None,
               act=None, now=None) -> tuple[list[dict], dict]:
    """Run the course for one registered PR. Returns
    (events, outcome) in the reconcile act's shape.
    The course reads the board, speciates the red, and
    — only on a whole staleness read — completes the
    stale-course condition for the head and hands the
    PR to the reconcile act in its course form. Every
    other standing is a stop or a stand-down, stated
    in the outcome and, where the card's acceptance
    names it, on the PR's face through the record
    seam."""
    if act is None:
        act = watchact.reconcile_act
    if record is None:
        record = watchact.default_record
    repo, pr = entry["repo"], int(entry["pr"])
    try:
        read = board(repo, pr)
    except Exception as exc:  # the board is the course's only eye
        return [], {"acted": False, "reason": "board-unreadable",
                    "error": str(exc)}
    pr_obj = read["pr"]
    sha = (pr_obj.get("head") or {}).get("sha") or ""
    verdict = watchverdict.verdict_for_runs(read["runs"])
    if not verdict["settled"]:
        return [], {"acted": False, "reason": "unsettled",
                    "head_sha": sha}
    mergeable = watchverdict.mergeable_from_pr(pr_obj)
    if verdict["verdict"] == "green":
        if mergeable == "conflicting":
            return [], {"acted": False, "reason": "green-conflicted",
                        "head_sha": sha}
        return [], {"acted": False, "reason": "green", "head_sha": sha}
    if not read["failing"]:
        return [], {"acted": False, "reason": "no-failing-lines",
                    "head_sha": sha}
    speciated, stop = speciate(read["failing"])
    if stop is not None:
        posted = bool(record(repo, pr, _stop_record(stop)))
        return [], {"acted": False, "reason": "speciation-stop",
                    "head_sha": sha, "recorded": posted, **stop}
    events: list[dict] = []
    events += watchverdict.apply_check_runs(
        state, repo, pr, {"check_runs": read["runs"]},
        pr_read={"pull_request": pr_obj}, now=now,
    )
    watchverdict.note_stale_course(state, repo, pr, sha, speciated)
    events += watchverdict._stale_course_transition(
        state, entry, sha, "reconcile-course", now,
    )
    act_events, outcome = act(
        state, entry, pr_read=pr_obj, checkout=checkout,
        record=record, reprove=reprove, now=now,
    )
    events += act_events
    outcome = {**outcome, "course": watchverdict.STALE_COURSE,
               "speciated": speciated, "head_sha": sha}
    if outcome.get("flag"):
        flag = next(
            (event for event in act_events
             if event.get("transition") == watchverdict.FLAG_TRANSITION),
            {},
        )
        posted = bool(record(repo, pr, _flag_record(flag)))
        outcome["recorded"] = posted
    return events, outcome


def reconcile_course_command(ctx):
    """``gameright watch reconcile-course`` — run the
    stale-PR merge-up and regeneration course for one
    PR: speciate its red from the failing checks' own
    lines, and on a whole staleness read carry it to a
    regenerated, re-banked head through the reconcile
    act, unattended. An unregistered PR is registered
    in the act under the course's own destination (the
    registration is how the act's events carry a
    destination; ``watch unregister`` reverses it).
    The course never lands the PR and never cures a
    defect: a defect red, an indeterminate red, or a
    true merge conflict stops it, with the stop and
    its ground stated on the PR's face."""
    repo, pr, problem = watch._repo_pr(ctx)
    if problem:
        return ctx.fail(f"watch reconcile-course: {problem}")
    checkout = ctx.args.checkout
    if not checkout:
        return ctx.fail(
            "watch reconcile-course takes --checkout <path>: the "
            "course works in a checkout of the PR's branch"
        )
    refusal = github_stand_down(ctx, repo, checkout) \
        or read_only_stand_down(ctx, checkout)
    if refusal is not None:
        return refusal
    path = watch.state_path(ctx)
    state, problem = watch.load_state(path)
    if problem:
        return ctx.fail(f"watch reconcile-course: {problem}")
    entry = watchverdict.find_registration(state, repo, pr)
    registered_here = False
    if entry is None:
        entry = watchverdict.register(
            state, repo, pr, "reconcile-course",
        )
        registered_here = True
    events, outcome = run_course(
        state, entry, board=default_board, checkout=checkout,
    )
    watch.save_state(path, state)
    sink = str(getattr(ctx.args, "sink", "") or "")
    if events and sink:
        watch.append_events(Path(sink).expanduser(), events)
    head = ["watch reconcile-course", f"repo={repo}", f"pr={pr}"]
    if registered_here:
        head.append("registered=reconcile-course")
    if outcome.get("acted"):
        return ctx.result(
            "PASS", *head,
            f"head={outcome['head_sha']}",
            f"new_head={outcome['head']}",
            "the course carried the PR to a regenerated, "
            "re-banked head; a fresh CI round settles on it",
            fields={
                "acted": True,
                "head_sha": outcome["head_sha"],
                "new_head": outcome["head"],
            },
        )
    reason = outcome.get("reason") or ""
    if outcome.get("flag"):
        return ctx.result(
            "PASS", *head,
            f"flag={outcome['flag']}",
            "the course stopped at the act's flag and pushed "
            "nothing; the stop stands on the PR's face",
            fields={"acted": False, "flag": outcome["flag"],
                    "recorded": bool(outcome.get("recorded"))},
        )
    if reason == "speciation-stop":
        return ctx.result(
            "PASS", *head,
            f"check={outcome['check']}",
            f"species={outcome['species']}",
            "the course stopped before any act; the stop and "
            "its ground stand on the PR's face",
            fields={"acted": False, "stop": outcome["species"],
                    "check": outcome["check"],
                    "recorded": bool(outcome.get("recorded"))},
        )
    if reason == "board-unreadable":
        return ctx.fail(
            "watch reconcile-course could not read the board: "
            + outcome.get("error", "")
        )
    if reason == "no-failing-lines":
        return ctx.fail(
            "watch reconcile-course: the board read carried no "
            "failing-check lines to speciate; the course does not "
            "act on a red it cannot read"
        )
    if reason == "unsettled":
        return ctx.result(
            "INFO", *head,
            "the PR's checks have not settled; the course "
            "does not act on an unsettled head",
            fields={"acted": False, "reason": reason},
        )
    if reason == "green-conflicted":
        return ctx.result(
            "INFO", *head,
            "the PR stands green and conflicting: the "
            "green-unmergeable transition's standing case, "
            "served by watch reconcile-act",
            fields={"acted": False, "reason": reason},
        )
    if reason == "green":
        return ctx.result(
            "INFO", *head,
            "the PR stands green; there is no red for the "
            "course to speciate",
            fields={"acted": False, "reason": reason},
        )
    if reason in ("not-triggered", "already-reconciled", "not-conflicting"):
        return ctx.result(
            "INFO", *head,
            f"the course stood down: {reason}",
            fields={"acted": False, "reason": reason},
        )
    return ctx.result(
        "INFO", *head,
        f"the course stood down: {reason or 'no act'}",
        fields={"acted": False, "reason": reason},
    )
