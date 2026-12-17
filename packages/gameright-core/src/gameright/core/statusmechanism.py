"""The checkpoint mechanism gate: R6, mechanized
(incorporation step 2, issue #505).

The driver checkpoint names each program's next step, and
the house rule (HEARTBEAT.md's R6) is that every next step
names a **live mechanism** — a running worker, a cron, a
queue job, another named, checkable live thing — and that a
mechanism-less next step is a defect to report, not a state
to note. Until this check, the rule was enforced by the
heartbeat's eyeball over the checkpoint's prose. The gate
reads the checkpoint's next-step lines and resolves every
mechanism they name against the substrate that can stand
behind it:

- a **board reference** (``#NNN``, or ``owner/repo#NNN``)
  resolves against the watched boards through ``gh``: open
  is **live**; closed or merged is **spent** — the named
  thing finished, so the step as written stands on nothing
  live; on no watched board is **unresolved**; and a board
  that could not be read makes the reference **unverified**,
  never absent — absence of evidence is not read as
  evidence of absence.
- a **queue**, **cron** or **worker** reference resolves
  against the substrate command the watch config declares
  for that kind under ``mechanisms:`` — the queue's status
  command (read for its pending/running counts), a cron or
  worker listing whose non-blank lines are the live set. A
  kind with no declared substrate, or whose substrate read
  fails, is **unverified**: named, but not verifiably live.
  That is the phantom-wave failure in a new coat — a
  mechanism merely named, reported as standing — so the
  check names it as its own verdict class and never counts
  it as live.
- a desk's claim→fix→verify→merge **loop** resolves
  against the boards themselves: the loop is live while any
  watched board carries live work in step 1's sense (an
  open PR, or an open issue carrying a live §3 claim).
- the **owner herself** (Vira) named as a step's mechanism
  — a release, a review pass — is a real named mechanism
  the check cannot mechanically verify: its own class,
  standing as recorded, never counted as verified.

The grammar is the checkpoint's own. A next step is a line
opening ``Next step ... :`` — the file writes ``Next step
(live mechanism): <text>``, one per program under its
``## `` heading, and the heading is the step's recorded
context. The checkpoint's prose stays hand-kept: the check
judges only the step lines' references, never the
narrative around them. A checkpoint carrying no step lines
at all yields the named **no-steps** state — either the
steps stand in another shape or none stand, and the check
says which it cannot do rather than passing over the
silence.

Per step the verdict is ``ok`` (a reference verified live),
``unverified`` (no live reference, and at least one the
check could not stand behind), ``human-gated`` (the
standing mechanism is the owner's), ``dead`` (references
named, and every one spent, unresolved or not-live), or
``bare`` (no reference at all — R6's defect, verbatim). The
section's state is ``sound`` when every step is ``ok`` or
``human-gated``, ``defective`` when any step is ``dead`` or
``bare``, ``partial`` when nothing is defective but some
step is ``unverified``, and ``no-steps`` as above.

The named simplifications, in step 1's discipline: a bare
``#NNN`` resolves against the watched boards in config
order — the first board carrying the number decides its
state — while an explicit ``owner/repo#NNN`` is judged
against its own repo, watched or not. Queue verification
reads standing work (pending/running counts), not wedge
detection: a queue job repeating in a restart loop is the
heartbeat's eyeball watch, not this read's. Cron and
worker references judge at kind level — the kind stands or
does not — not by matching a named job inside the step's
prose.

The check runs inside ``status report``'s code path — the
report passes the checkpoint's parsed steps to the packet
build, which computes this section from its own repo read,
after the report's input validation — and standalone as
``gameright status mechanism-check``, which reads the same
inputs and substrates, writes nothing, moves no watermark,
and exits non-zero on any state but ``sound``. The packet
section is the structured record (per-step verdicts, the
verdict behind every reference, the substrates' state, the
read's provenance); the rendered report prints the
section's plain-words lines in its Active Work area.

MCP classification (see ``gameright.core.mcp.ACCESS``):
``status mechanism-check`` is a **read** — it writes
nothing and moves no watermark.
"""
from __future__ import annotations

import os
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path

from . import platformfact

from . import statusactive, statuspacket
from .found import Found, _root
from .statuspacket import _entries, _gh_json, _gh_on_path, _iso

_STEP_RE = re.compile(r"^Next step\b[^:\n]*:\s*(.+)$")
_BOARD_RE = re.compile(r"(?:([A-Za-z0-9_.\-]+/[A-Za-z0-9_.\-]+))?#(\d+)")
_QUEUE_RE = re.compile(r"laptop[- ]queue|queue jobs?\b", re.IGNORECASE)
_WORKER_RE = re.compile(r"\bworkers?\b|\bsubagents?\b", re.IGNORECASE)
_CRON_RE = re.compile(r"\bcrons?\b", re.IGNORECASE)
_LOOP_RE = re.compile(r"\bloop\b", re.IGNORECASE)
_HUMAN_RE = re.compile(r"\bVira\b")
_QUEUE_PENDING_RE = re.compile(r"(?m)^pending:\s*(\d+)")
_QUEUE_RUNNING_RE = re.compile(r"(?m)^running:\s*(\d+)")
_KIND_RES = (
    ("queue", _QUEUE_RE),
    ("worker", _WORKER_RE),
    ("cron", _CRON_RE),
    ("loop", _LOOP_RE),
    ("human", _HUMAN_RE),
)
_SUBSTRATE_TIMEOUT = 30

PROVENANCE_PACKET = (
    "boards from the packet's own repo read at {at}: open "
    "PR and issue numbers per watched repo, a number open on "
    "no watched board probed with `gh pr view` / `gh issue "
    "view` in config order (the first board carrying the "
    "number decides); live claims from the Active Work "
    "cross-check's read; substrates read by running the "
    "commands design/status.yaml declares under "
    "mechanisms:, each named beside its verdict"
)
PROVENANCE_STANDALONE = (
    "boards read through `gh` at {at}: open PR and issue "
    "numbers from `gh pr list` / `gh issue list` per "
    "watched repo, a number open on no watched board probed "
    "with `gh pr view` / `gh issue view` in config order "
    "(the first board carrying the number decides); live "
    "claims from one `gh issue list --json number,comments` "
    "read per repo, in the contributor protocol §3 grammar; "
    "substrates read by running the commands "
    "design/status.yaml declares under mechanisms:, each "
    "named beside its verdict"
)


# ---------------------------------------------------------------------------
# the grammar — the checkpoint's step lines and the references
# inside them. Pure over the text it is handed.
# ---------------------------------------------------------------------------


def extract_references(text: str) -> list[dict]:
    """One step text's mechanism references, in text order:
    board references by (repo, number) and one reference per
    named kind. A reference is ``{"kind", "name"}``, a board
    reference carrying ``number`` and its ``repo`` hint (""
    when the step names none). The kind patterns are the
    checkpoint's own vocabulary, read off the real file: the
    laptop queue is named as ``laptop-queue`` or a ``queue
    job`` — a bare phase name like "Queue E" is not a queue
    reference, and does not match."""
    found: list[tuple[int, dict]] = []
    seen_boards: set[tuple[str, int]] = set()
    for match in _BOARD_RE.finditer(text):
        repo = match.group(1) or ""
        number = int(match.group(2))
        if (repo, number) in seen_boards:
            continue
        seen_boards.add((repo, number))
        name = f"{repo}#{number}" if repo else f"#{number}"
        found.append(
            (
                match.start(),
                {
                    "kind": "board",
                    "name": name,
                    "number": number,
                    "repo": repo,
                },
            )
        )
    for kind, pattern in _KIND_RES:
        match = pattern.search(text)
        if match is not None:
            found.append(
                (match.start(), {"kind": kind, "name": kind})
            )
    found.sort(key=lambda pair: pair[0])
    return [ref for _pos, ref in found]


def parse_next_steps(text: str) -> list[dict]:
    """The checkpoint's next steps, in file order: each a
    ``{"context", "text", "references"}`` — the context the
    nearest preceding ``## `` heading, the text what follows
    the step line's colon. Only step lines are read; the
    checkpoint's prose is the driver's, and the gate never
    scrapes narrative for steps that were not written as
    steps."""
    steps: list[dict] = []
    context = ""
    for raw in text.splitlines():
        stripped = raw.strip()
        if stripped.startswith("## "):
            context = stripped[3:].strip()
            continue
        match = _STEP_RE.match(stripped)
        if match is not None:
            step_text = match.group(1).strip()
            steps.append(
                {
                    "context": context,
                    "text": step_text,
                    "references": extract_references(step_text),
                }
            )
    return steps


# ---------------------------------------------------------------------------
# the substrates — one read per declared kind, per run.
# ---------------------------------------------------------------------------


def _substrate_output(
    command: str, root: Path
) -> tuple[str | None, str]:
    """(stdout, problem) for one declared substrate command:
    the command the watch config names, run without a shell
    in the watching tree, on a 30-second fuse. Any failure —
    the command cannot be run, it exits non-zero, it overruns
    the fuse — is a problem in plain words, and no output:
    the gate names an unread substrate, it never guesses
    past one."""
    tokens = [
        os.path.expanduser(token) for token in platformfact.split_command(command)
    ]
    if not tokens:
        return None, "the declared command is empty"
    try:
        result = subprocess.run(
            tokens,
            capture_output=True,
            text=True,
            timeout=_SUBSTRATE_TIMEOUT,
            cwd=str(root),
        )
    except (OSError, subprocess.SubprocessError) as exc:
        return None, f"the command could not be run ({exc})"
    if result.returncode != 0:
        return None, f"the command exited {result.returncode}"
    return result.stdout, ""


def read_substrates(
    commands: dict[str, str], root: Path
) -> dict[str, dict]:
    """Every mechanism kind's substrate state for one run:
    ``{kind: {"command", "output", "problem"}}`` — the
    command the config declared ("" when it declared none),
    its output when it ran, and the problem when it could
    not be read. Undeclared kinds are recorded as such, so
    the section names what it stood on and what it lacked."""
    substrates: dict[str, dict] = {}
    for kind in statuspacket.MECHANISM_KINDS:
        command = commands.get(kind, "")
        if not command:
            substrates[kind] = {
                "command": "",
                "output": None,
                "problem": "",
            }
            continue
        output, problem = _substrate_output(command, root)
        substrates[kind] = {
            "command": command,
            "output": output,
            "problem": problem,
        }
    return substrates


def _queue_counts(output: str) -> tuple[int, int] | None:
    """(pending, running) from a queue status read, or None
    when the output names neither count — the laptop queue's
    status prints ``pending: N`` / ``running: N`` headers,
    and a substrate answering in another shape is a read the
    gate cannot stand on, named as such by the caller."""
    pending = _QUEUE_PENDING_RE.search(output)
    running = _QUEUE_RUNNING_RE.search(output)
    if pending is None and running is None:
        return None
    return (
        int(pending.group(1)) if pending else 0,
        int(running.group(1)) if running else 0,
    )


# ---------------------------------------------------------------------------
# the boards — open sets per watched repo, and the probe that
# tells a spent number from an absent one.
# ---------------------------------------------------------------------------


def _probe(number: int, hint: str, order: list[str]) -> dict:
    """One board number's state beyond the open sets: the
    first repo in ``order`` carrying it as a PR or an issue
    decides — open there is live, closed or merged is spent.
    A number no repo in the order carries is absent. Probes
    run only when every watched board's open sets were read,
    so a failed `gh` cannot masquerade as absence."""
    for repo in order:
        record = _gh_json(
            "pr", "view", str(number), "--repo", repo,
            "--json", "state,mergedAt",
        )
        if isinstance(record, dict) and record.get("state"):
            state = str(record["state"])
            return {
                "state": "open" if state == "OPEN" else "spent",
                "repo": repo,
                "via": "pr",
                "merged": bool(record.get("mergedAt"))
                or state == "MERGED",
            }
        record = _gh_json(
            "issue", "view", str(number), "--repo", repo,
            "--json", "state",
        )
        if isinstance(record, dict) and record.get("state"):
            state = str(record["state"])
            return {
                "state": "open" if state == "OPEN" else "spent",
                "repo": repo,
                "via": "issue",
                "merged": False,
            }
    return {"state": "absent", "repo": "", "via": "", "merged": False}


def _resolve_one(
    ref: dict, boards: list[dict], by_repo: dict[str, dict]
) -> dict:
    """One board reference's resolution: open on a watched
    board (the hint's repo first when it names one, then the
    watched boards in config order), else — when every open
    set was read — the probe's spent/absent answer, else
    unknown: a board that could not be read leaves the
    reference unverified, never absent."""
    number = ref["number"]
    hint = ref["repo"]
    watched = [board["repo"] for board in boards]
    order = ([hint] if hint else []) + [
        repo for repo in watched if repo != hint
    ]
    for repo in order:
        board = by_repo.get(repo)
        if board is None:
            continue
        if board["open_prs"] and number in board["open_prs"]:
            return {
                "state": "open", "repo": repo, "via": "pr",
                "merged": False,
            }
        if board["open_issues"] and number in board["open_issues"]:
            return {
                "state": "open", "repo": repo, "via": "issue",
                "merged": False,
            }
    if any(
        board["open_prs"] is None or board["open_issues"] is None
        for board in boards
    ):
        return {"state": "unknown", "repo": "", "via": "", "merged": False}
    return _probe(number, hint, order)


def resolve_references(
    steps: list[dict], boards: list[dict]
) -> dict[tuple[str, int], dict]:
    """Every board reference's resolution, keyed by
    (repo hint, number): the reads the compute stands on,
    gathered once, so the compute itself is pure."""
    by_repo = {board["repo"]: board for board in boards}
    resolutions: dict[tuple[str, int], dict] = {}
    for step in steps:
        for ref in step["references"]:
            if ref["kind"] != "board":
                continue
            key = (ref["repo"], ref["number"])
            if key not in resolutions:
                resolutions[key] = _resolve_one(ref, boards, by_repo)
    return resolutions


def _read_boards(
    repos: list[str], moment: datetime
) -> list[dict]:
    """The standalone run's boards: per watched repo, the
    open PR and issue number sets and the live-claim count
    (step 1's read, reused), a None set/count marking the
    half that could not be read and the problem naming why —
    an unread board is an unknown, never a zero."""
    boards: list[dict] = []
    gh_problem = ""
    if not _gh_on_path():
        gh_problem = (
            "the GitHub CLI (`gh`) is not on PATH; the check "
            "reads the boards through it. Install gh from "
            "https://cli.github.com and run `gh auth login` once"
        )
    for repo in repos:
        if gh_problem:
            boards.append(
                {
                    "repo": repo,
                    "open_prs": None,
                    "open_issues": None,
                    "live_claims": None,
                    "problem": gh_problem,
                }
            )
            continue
        pr_records = _gh_json(
            "pr", "list", "--repo", repo, "--state", "open",
            "--limit", "1000", "--json", "number",
        )
        issue_records = _gh_json(
            "issue", "list", "--repo", repo, "--state", "open",
            "--limit", "1000", "--json", "number",
        )
        problem = ""
        open_prs: set[int] | None = None
        open_issues: set[int] | None = None
        if isinstance(pr_records, list) and isinstance(
            issue_records, list
        ):
            open_prs = {
                int(rec["number"]) for rec in _entries(pr_records)
            }
            open_issues = {
                int(rec["number"])
                for rec in _entries(issue_records)
            }
        else:
            problem = (
                f"could not read the open PRs and issues of "
                f"{repo} through `gh` (no network, or `gh` is "
                "not signed in)"
            )
        claims, claims_problem = statusactive._read_claims(
            repo, moment
        )
        boards.append(
            {
                "repo": repo,
                "open_prs": open_prs,
                "open_issues": open_issues,
                "live_claims": (
                    len(claims) if claims is not None else None
                ),
                "problem": problem or claims_problem,
            }
        )
    return boards


# ---------------------------------------------------------------------------
# the check itself — pure over the reads it is handed.
# ---------------------------------------------------------------------------


def _judge_board(
    ref: dict, resolution: dict, boards: list[dict]
) -> dict:
    name = ref["name"]
    state = resolution["state"]
    if state == "open":
        return {
            **ref,
            "verdict": "live",
            "note": f"{name} stands open on {resolution['repo']}",
        }
    if state == "spent":
        shape = (
            "merged"
            if resolution["via"] == "pr" and resolution["merged"]
            else "closed"
        )
        return {
            **ref,
            "verdict": "spent",
            "note": (
                f"{name} stands {shape} on {resolution['repo']} "
                "— the named thing finished"
            ),
        }
    if state == "absent":
        return {
            **ref,
            "verdict": "unresolved",
            "note": f"{name} stands on no watched board",
        }
    problem = next(
        (board["problem"] for board in boards if board["problem"]),
        "a board read failed",
    )
    return {
        **ref,
        "verdict": "unverified",
        "note": (
            f"{name} could not be resolved: {problem} — an "
            "unread board leaves the reference unverified, "
            "never absent"
        ),
    }


def _judge_substrate(kind: str, substrate: dict) -> dict:
    """A queue/cron/worker reference's verdict from its
    substrate's read: live when the substrate shows the kind
    standing, not-live when it shows none, unverified when
    there is no substrate to stand on — undeclared, failed,
    or answering in a shape the gate cannot read."""
    base = {"kind": kind, "name": kind}
    command = substrate["command"]
    if not command:
        return {
            **base,
            "verdict": "unverified",
            "note": (
                f"no {kind} substrate is declared in "
                "design/status.yaml (mechanisms:), so the "
                "check cannot stand behind the name"
            ),
        }
    if substrate["output"] is None:
        return {
            **base,
            "verdict": "unverified",
            "note": (
                f"the {kind} substrate ({command}) could not "
                f"be read: {substrate['problem']}"
            ),
        }
    if kind == "queue":
        counts = _queue_counts(substrate["output"])
        if counts is None:
            return {
                **base,
                "verdict": "unverified",
                "note": (
                    f"the queue substrate ({command}) "
                    "answered, but its output names no "
                    "pending/running counts the check can read"
                ),
            }
        pending, running = counts
        if pending + running > 0:
            return {
                **base,
                "verdict": "live",
                "note": (
                    f"the queue substrate ({command}) reports "
                    f"{pending} pending and {running} running"
                ),
            }
        return {
            **base,
            "verdict": "not-live",
            "note": (
                f"the queue substrate ({command}) reports "
                "nothing pending or running"
            ),
        }
    standing = [
        line
        for line in substrate["output"].splitlines()
        if line.strip()
    ]
    if standing:
        return {
            **base,
            "verdict": "live",
            "note": (
                f"the {kind} substrate ({command}) lists "
                f"{len(standing)} standing"
            ),
        }
    return {
        **base,
        "verdict": "not-live",
        "note": (
            f"the {kind} substrate ({command}) lists none "
            "standing"
        ),
    }


def _judge_loop(boards: list[dict]) -> dict:
    """The desk loop's verdict, from the boards themselves:
    live while any watched board carries live work (step 1's
    definition), not-live when every board was read and none
    carries any, unverified when a board's read leaves the
    question open."""
    base = {"kind": "loop", "name": "loop"}
    for board in boards:
        if len(board["open_prs"] or ()) > 0 or (
            board["live_claims"] or 0
        ) > 0:
            return {
                **base,
                "verdict": "live",
                "note": (
                    "live work stands on the watched boards "
                    "(the loop's substrate)"
                ),
            }
    if any(
        board["open_prs"] is None or board["live_claims"] is None
        for board in boards
    ) or not boards:
        return {
            **base,
            "verdict": "unverified",
            "note": (
                "the boards could not all be read, so the "
                "loop's substrate cannot be judged"
            ),
        }
    return {
        **base,
        "verdict": "not-live",
        "note": "no live work stands on any watched board",
    }


def _judge(
    ref: dict,
    boards: list[dict],
    resolutions: dict[tuple[str, int], dict],
    substrates: dict[str, dict],
) -> dict:
    kind = ref["kind"]
    if kind == "board":
        resolution = resolutions[(ref["repo"], ref["number"])]
        return _judge_board(ref, resolution, boards)
    if kind in statuspacket.MECHANISM_KINDS:
        return _judge_substrate(kind, substrates[kind])
    if kind == "loop":
        return _judge_loop(boards)
    return {
        **ref,
        "verdict": "human",
        "note": (
            "the owner is the named mechanism — a person, "
            "not a substrate the check can read"
        ),
    }


def _step_verdict(judged: list[dict]) -> str:
    verdicts = [ref["verdict"] for ref in judged]
    if not verdicts:
        return "bare"
    if "live" in verdicts:
        return "ok"
    if "unverified" in verdicts:
        return "unverified"
    if "human" in verdicts:
        return "human-gated"
    return "dead"


def compute_section(
    steps: list[dict],
    boards: list[dict],
    resolutions: dict[tuple[str, int], dict],
    substrates: dict[str, dict],
    provenance: str,
) -> dict:
    """The packet's ``mechanisms`` section, from the
    checkpoint's parsed steps and the reads gathered for
    them: per step, its context, its text, every reference
    with its verdict and the note behind it, and the step's
    own verdict; per substrate kind, what was declared and
    whether it was read. The section's state is ``sound``
    when every step is ``ok`` or ``human-gated``,
    ``defective`` when any step is ``dead`` or ``bare``,
    ``partial`` when nothing is defective but some step is
    ``unverified``, and ``no-steps`` when the checkpoint
    named no step lines at all."""
    judged_steps: list[dict] = []
    for step in steps:
        judged = [
            _judge(ref, boards, resolutions, substrates)
            for ref in step["references"]
        ]
        judged_steps.append(
            {
                "context": step["context"],
                "text": step["text"],
                "verdict": _step_verdict(judged),
                "references": judged,
            }
        )
    verdicts = [step["verdict"] for step in judged_steps]
    if not judged_steps:
        state = "no-steps"
    elif any(v in ("dead", "bare") for v in verdicts):
        state = "defective"
    elif "unverified" in verdicts:
        state = "partial"
    else:
        state = "sound"
    substrate_states = {}
    for kind, substrate in substrates.items():
        if not substrate["command"]:
            kind_state = "undeclared"
        elif substrate["output"] is None:
            kind_state = "failed"
        else:
            kind_state = "read"
        entry = {"command": substrate["command"], "state": kind_state}
        if substrate["problem"]:
            entry["problem"] = substrate["problem"]
        substrate_states[kind] = entry
    return {
        "state": state,
        "steps": judged_steps,
        "substrates": substrate_states,
        "provenance": provenance,
    }


def section_for_packet(
    steps: list[dict],
    sections: list[dict],
    states_by_repo: dict[str, dict],
    active_section: dict | None,
    commands: dict[str, str],
    root: Path,
    moment: datetime,
) -> dict:
    """The mechanism gate's section for one packet build:
    the boards come from the packet's own per-repo sections
    (the open PR numbers it read, and the issue states read
    beside them) and the cross-check's live-claim counts
    when that section stands in the same packet; the
    substrates are read here, by the commands the watch
    declares. A repo whose packet read failed carries its
    problem into the gate — the gate judges it unknown,
    never zero."""
    claims_by_repo: dict[str, int | None] = {}
    if active_section:
        for stream in active_section["streams"]:
            claims_by_repo[stream["repo"]] = stream["live_claims"]
    boards: list[dict] = []
    for section in sections:
        repo = section["repo"]
        if section.get("read") != "ok":
            boards.append(
                {
                    "repo": repo,
                    "open_prs": None,
                    "open_issues": None,
                    "live_claims": None,
                    "problem": section.get("problem", ""),
                }
            )
            continue
        states = states_by_repo.get(repo, {})
        boards.append(
            {
                "repo": repo,
                "open_prs": {
                    int(rec["number"])
                    for rec in section["prs"]["open"]
                },
                "open_issues": {
                    int(number)
                    for number, state in states.items()
                    if str(state) == "OPEN"
                },
                "live_claims": claims_by_repo.get(repo),
                "problem": "",
            }
        )
    substrates = read_substrates(commands, root)
    resolutions = resolve_references(steps, boards)
    return compute_section(
        steps,
        boards,
        resolutions,
        substrates,
        PROVENANCE_PACKET.format(at=_iso(moment)),
    )


# ---------------------------------------------------------------------------
# the section's plain-words lines, for the report's Active Work
# area and the standalone run alike.
# ---------------------------------------------------------------------------


def _context_words(step: dict) -> str:
    return step["context"] or "the checkpoint"


def _excerpt(text: str, limit: int = 140) -> str:
    if len(text) <= limit:
        return text
    return text[: limit - 1].rstrip() + "…"


def section_lines(section: dict) -> list[str]:
    """The gate's plain-words lines: the agreement stated
    when every step stands, the human-gated steps named as
    standing on the owner's word (never as verified), one
    line per unverified reference and per defect, and the
    no-steps state stated as itself. A named mechanism the
    check could not verify is printed, never carried
    silently — that silence is the failure the gate exists
    against."""
    state = section["state"]
    if state == "no-steps":
        return [
            "Next-step check: the checkpoint names no next "
            "steps in the shape the check reads (a line "
            "opening 'Next step ... :'), so there is nothing "
            "for the check to stand behind — either the steps "
            "stand in another shape, or none stand."
        ]
    lines: list[str] = []
    for step in section["steps"]:
        context = _context_words(step)
        if step["verdict"] == "bare":
            lines.append(
                f"Next-step check: {context} names a next "
                f"step with no mechanism in it — '"
                f"{_excerpt(step['text'])}' — and a "
                "mechanism-less next step is a defect (R6), "
                "not a state to note."
            )
        elif step["verdict"] == "dead":
            notes = "; ".join(
                ref["note"] for ref in step["references"]
            )
            lines.append(
                f"Next-step check: {context}'s next step "
                f"names no standing mechanism — {notes} — so "
                "the step stands on nothing live."
            )
        for ref in step["references"]:
            if ref["verdict"] == "unverified":
                lines.append(
                    f"Next-step check: {context} names "
                    f"{ref['name']}, but {ref['note']} — "
                    "named, not verified."
                )
        if step["verdict"] == "human-gated":
            lines.append(
                f"Next-step check: {context}'s next step "
                "stands on the owner as its named mechanism "
                "— the check records it; it cannot verify a "
                "person."
            )
    if state == "sound":
        lines.append(
            "Next-step check: every next step in the "
            "checkpoint names a mechanism, and every "
            "mechanism the check can reach stands live."
        )
    elif state == "defective":
        lines.append(
            "Next-step check: the checkpoint carries a next "
            "step that does not stand on a live mechanism — "
            "the lines above name where."
        )
    else:
        lines.append(
            "Next-step check: no next step is "
            "mechanism-less, but the lines above name "
            "mechanisms the check could not verify — a named "
            "mechanism it cannot stand behind is not a "
            "verified one."
        )
    return lines


# ---------------------------------------------------------------------------
# the standalone run — the same inputs and substrates, no packet,
# no watermark. The driver and the heartbeat gate on its exit.
# ---------------------------------------------------------------------------


def run_mechanism_check(
    root: Path,
    *,
    requester: str = statuspacket.DEFAULT_REQUESTER,
    repos_override: list[str] | None = None,
    now: datetime | None = None,
) -> tuple[Found, dict | None]:
    """(Found, section) for one standalone check. The inputs
    are validated exactly as the report validates them — a
    config problem, no checkpoint configured, a checkpoint
    that is not a file or cannot be read — and each refuses
    in plain words before any board or substrate is read.
    Nothing is written and no watermark moves: the watermark
    file is not even opened."""
    from .statusreport import _resolve

    moment = now if now is not None else datetime.now(timezone.utc)
    config, problems = statuspacket.load_config(root)
    if problems:
        return Found(
            lines=problems + ["The check did not run."],
            status="FAIL",
            fields={"requester": requester, "error": "bad-config"},
        ), None
    watch = statuspacket.resolve_watch(
        config, requester, repos_override, "", ""
    )
    if not watch.repos:
        return Found(
            lines=[
                f"no repos are configured for requester "
                f"{watch.requester!r}: pass --repo owner/name, "
                f"or name a pool in {statuspacket.CONFIG_REL}. "
                "A check over an empty pool would say nothing, "
                "so the check did not run."
            ],
            status="FAIL",
            fields={"requester": watch.requester, "error": "no-repos"},
        ), None
    if not watch.checkpoint:
        return Found(
            lines=[
                "no checkpoint is configured for this watch: "
                "the check reads next steps from the driver "
                "checkpoint, and no path is named. Declare "
                "checkpoint: in design/status.yaml (the "
                "requester's profile, or the top level). The "
                "check did not run."
            ],
            status="FAIL",
            fields={"requester": watch.requester, "error": "no-checkpoint"},
        ), None
    checkpoint_path = _resolve(root, watch.checkpoint)
    if not checkpoint_path.is_file():
        return Found(
            lines=[
                f"the configured checkpoint {checkpoint_path} "
                "is not a file. The check did not run."
            ],
            status="FAIL",
            fields={"requester": watch.requester, "error": "checkpoint-missing"},
        ), None
    try:
        checkpoint_text = checkpoint_path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError):
        return Found(
            lines=[
                f"the configured checkpoint {checkpoint_path} "
                "cannot be read as UTF-8 text. The check did "
                "not run."
            ],
            status="FAIL",
            fields={"requester": watch.requester, "error": "checkpoint-missing"},
        ), None
    steps = parse_next_steps(checkpoint_text)
    boards = _read_boards(watch.repos, moment)
    substrates = read_substrates(watch.mechanisms, root)
    resolutions = resolve_references(steps, boards)
    section = compute_section(
        steps,
        boards,
        resolutions,
        substrates,
        PROVENANCE_STANDALONE.format(at=_iso(moment)),
    )
    lines = [
        f"mechanism check for requester {watch.requester!r} "
        f"({len(watch.repos)} repo(s), {len(steps)} next "
        "step(s))",
    ]
    for step in section["steps"]:
        if step["verdict"] in ("ok", "human-gated"):
            live = sum(
                1
                for ref in step["references"]
                if ref["verdict"] == "live"
            )
            lines.append(
                f"{_context_words(step)}: {step['verdict']} — "
                f"{len(step['references'])} mechanism "
                f"reference(s), {live} verified live."
            )
    lines.extend(section_lines(section))
    lines.append(f"provenance: {section['provenance']}.")
    status = "PASS" if section["state"] == "sound" else "FAIL"
    fields = {
        "requester": watch.requester,
        "repos": len(watch.repos),
        "steps": len(section["steps"]),
        "state": section["state"],
        "problems": sum(
            1
            for s in section["steps"]
            if s["verdict"] in ("dead", "bare")
        ),
        "unverified": sum(
            1 for s in section["steps"] if s["verdict"] == "unverified"
        ),
    }
    return Found(lines=lines, status=status, fields=fields), section


def mechanism_check(ctx) -> tuple[str, dict]:
    """Handler for ``gameright status mechanism-check``."""
    found, _section = run_mechanism_check(
        _root(ctx),
        requester=str(
            getattr(ctx.args, "requester", "")
            or statuspacket.DEFAULT_REQUESTER
        ),
        repos_override=getattr(ctx.args, "repo", None) or None,
    )
    ctx.out.extend(found.lines)
    return found.status, dict(found.fields)
