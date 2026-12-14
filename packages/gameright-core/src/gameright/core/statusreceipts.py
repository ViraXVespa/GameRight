"""Receipts completeness: the batch window's merges,
derived from the board, against the batch that claims
them (incorporation step 6, issue #513).

The house's desks report their merges to main in hourly
batched receipts — hand prose on a channel that runs on
trust alone. The gloss stays hand-written by design; what
was never checked is the coverage: whether every merge
that landed on a desk's board in the batch's window
actually appears in the batch, and whether every merge
the batch claims actually happened. A missing receipt is
a merge main never hears about; a claimed merge that did
not happen is worse, and until this check both were
indistinguishable from a complete batch until a human
re-read the board.

The gate (joint incorporation proposal, adoption item
10): **the merges on a desk's board in the batch window,
derived from the board, must each appear in the batch;
the gloss stays hand-written.** This check judges
coverage only, never wording. The board side is derived,
not remembered: the merged PRs on the named repo in the
window, read through the same `gh` seam the status family
uses, with their merge instants. The batch side is parsed
for the merges it names, and a merge **appears** only in
the channel's checkable form — its PR number named as a
PR (``PR #512``, or a list under one ``PRs`` heading:
``PRs #499/#507/#509``). That form is the contract the
gate holds the channel to: it is the form the house's
receipts already use, and it is the only form a reader —
human or mechanical — can tie to a board record without
guessing.

The window is explicit and named on the verdict:
``--since`` (inclusive) to ``--until`` (inclusive; the
run's instant by default). A completeness claim without
its window is the hand-wave this gate replaces. The
composition the check is built for: a desk's hourly
receipts cron runs it immediately before sending, with
``--since`` set to its last successful send, and holds
the send on a non-zero exit.

Per repo the verdict classes are ``complete``,
``incomplete`` and ``unverified``, from these findings:

- **missing** — a merge in the window the batch never
  names at all: a completeness defect.
- **ambiguous** — a merge in the window the batch
  gestures at without the checkable form: its number
  appears only bare, or only as its issue's number, so
  the naming cannot be checked as a merge naming. Named,
  and counted neither as covered nor as missing. A line
  that claims a merge in merge vocabulary and names no
  PR at all is the same class at batch level: an
  uncheckable claim, named with its line.
- **unconfirmed** — a merge the batch names in PR form
  that the board does not confirm as merged: no such
  number on the board, an issue wearing a PR's clothes,
  or a PR standing open or closed-unmerged. Named with
  its reason, distinctly from missing — a receipt
  claiming a merge that did not happen is the worse
  defect.
- **unverified** — the board could not be read: the
  check names the problem and never reports complete
  over a board it did not read.

A merge the batch names in PR form that the board
confirms merged **outside** the window is counted as
confirmed-outside and stated on the verdict: a late
receipt is a true statement, not a defect, and the gate
does not hide it either.

This check is standalone by design, where steps 1–5
wired their sections into the status packet: receipts
are per-desk channels — each desk's cron holds its own
batch file and its own last-send instant — and the hub
packet has neither a receipts input nor a window source.
Wiring this gate into the packet would invent both, so
the registration is the command and its documented
invocation (docs/status.md carries it).

MCP classification (see ``gameright.core.mcp.ACCESS``):
``status receipts-check`` is a **read** — it writes
nothing and moves no watermark.
"""
from __future__ import annotations

import re
import sys
from datetime import datetime, timezone
from pathlib import Path

from .found import Found
from .statuspacket import _entries, _gh_json, _gh_on_path, _iso, _parse_ts

# A merge named in the checkable form: PR #512, or a list
# under one heading — PRs #499/#507/#509. The list runs on
# slashes only: a comma after a PR number opens prose
# again (``PR #512, merge `…`; #511 closed``), and a
# number in that prose is not a PR naming.
_PR_FORM_RE = re.compile(
    r"\bPRs?\s+#(\d+)((?:\s*/\s*#?\d+)*)", re.IGNORECASE
)
_NUM_RE = re.compile(r"#(\d+)")
# A line claims a merge in these words; with no PR named
# anywhere on it, the claim is uncheckable.
_CLAIM_RE = re.compile(r"\b(merged|merges|merging|landed)\b", re.IGNORECASE)

PROVENANCE = (
    "merges derived from the board through `gh` (the "
    "repo's merged PRs with their merge instants) at "
    "{at}; the batch read from {source}; the window "
    "{since} .. {until} as given, both ends inclusive"
)

_UNCONFIRMED_REASONS = {
    "open-pr": (
        "the board shows it still open — a merge that "
        "has not happened"
    ),
    "unmerged-pr": (
        "the board shows it closed without merging — a "
        "merge that did not happen"
    ),
    "issue": (
        "the board shows that number is an issue, not a "
        "pull request — no merge stands under it"
    ),
    "absent": (
        "the board carries no pull request and no issue "
        "under that number"
    ),
}


# ---------------------------------------------------------------------------
# the batch — what it names, parsed strictly. Pure over the
# batch's text.
# ---------------------------------------------------------------------------


def parse_batch(text: str) -> dict:
    """One batch's namings: ``named`` — the PR numbers it
    names in the checkable form (PR #N, or a slash list
    under one PRs heading), each with its naming count;
    ``bare`` — the numbers it names only as bare #N,
    never inside a PR form; ``unnamed_claims`` — the
    lines that claim a merge in merge vocabulary and name
    no number at all, so the claim cannot be checked.
    The gloss is never judged: this reads coverage, not
    wording."""
    named: dict[int, int] = {}
    spans: list[tuple[int, int]] = []
    for match in _PR_FORM_RE.finditer(text):
        numbers = [int(match.group(1))]
        numbers.extend(
            int(digits) for digits in re.findall(r"\d+", match.group(2))
        )
        for number in numbers:
            named[number] = named.get(number, 0) + 1
        spans.append(match.span())
    bare: set[int] = set()
    for match in _NUM_RE.finditer(text):
        if any(start <= match.start() < end for start, end in spans):
            continue
        bare.add(int(match.group(1)))
    unnamed_claims: list[str] = []
    for line in text.splitlines():
        stripped = line.strip()
        if stripped and _CLAIM_RE.search(stripped) and not _NUM_RE.search(
            stripped
        ):
            unnamed_claims.append(stripped)
    return {"named": named, "bare": bare, "unnamed_claims": unnamed_claims}


# ---------------------------------------------------------------------------
# the board read — the family's gh seam, no new surface.
# ---------------------------------------------------------------------------


def _read_board(repo: str) -> tuple[dict | None, str]:
    """(board, problem) for one repo: ``merges`` — every
    merged PR by number, with its title and merge instant
    (None when gh's record carries none, an unplaced
    merge: it confirms a naming but cannot be owed to a
    window). A failed read is a problem and no board —
    the check names the unknown rather than reading
    silence as no merges."""
    if not _gh_on_path():
        return None, (
            "the GitHub CLI (`gh`) is not on PATH; the check "
            "reads merged PRs through it. Install gh from "
            "https://cli.github.com and run `gh auth login` once"
        )
    records = _gh_json(
        "pr", "list", "--repo", repo, "--state", "merged",
        "--limit", "1000", "--json", "number,title,mergedAt",
    )
    if not isinstance(records, list):
        return None, (
            f"could not read merged PRs from {repo} through "
            "`gh` (no network, or `gh` is not signed in)"
        )
    merges: dict[int, dict] = {}
    for rec in _entries(records):
        merges[rec["number"]] = {
            "number": rec["number"],
            "title": str(rec.get("title") or ""),
            "merged_at": _parse_ts(rec.get("mergedAt")),
        }
    return {"merges": merges}, ""


def _probe(repo: str, number: int) -> tuple[str, dict | None]:
    """What the board says about a number its merged list
    does not carry: (kind, entry) — ``merged`` with the
    PR's record (a merged PR past the list's limit still
    confirms), ``open-pr``, ``unmerged-pr``, ``issue`` or
    ``absent``. The board read already answered, so `gh`
    is live; a number neither probe finds is absent, not
    unknown."""
    pull = _gh_json("api", f"repos/{repo}/pulls/{number}")
    if isinstance(pull, dict):
        merged_at = _parse_ts(pull.get("merged_at"))
        if merged_at is not None:
            return "merged", {
                "number": number,
                "title": str(pull.get("title") or ""),
                "merged_at": merged_at,
            }
        if pull.get("state") == "open":
            return "open-pr", None
        return "unmerged-pr", None
    issue = _gh_json("api", f"repos/{repo}/issues/{number}")
    if isinstance(issue, dict):
        return "issue", None
    return "absent", None


# ---------------------------------------------------------------------------
# one repo's verdict — pure over the board and batch it is
# handed, with the probe injected.
# ---------------------------------------------------------------------------


def _in_window(entry: dict, since: datetime, until: datetime) -> bool:
    merged_at = entry["merged_at"]
    return merged_at is not None and since <= merged_at <= until


def repo_verdict(
    repo: str,
    board: dict | None,
    problem: str,
    batch: dict,
    since: datetime,
    until: datetime,
    probe,
) -> dict:
    """One repo's receipts verdict: the window's merges
    against the batch's namings, and the batch's namings
    against the board. An unread board is ``unverified``
    — never a silent complete."""
    if board is None:
        return {"repo": repo, "verdict": "unverified", "problem": problem}
    merges = board["merges"]
    covered: list[dict] = []
    missing: list[dict] = []
    ambiguous: list[dict] = []
    unconfirmed: list[dict] = []
    outside: list[dict] = []
    for entry in sorted(
        merges.values(), key=lambda item: item["number"]
    ):
        if not _in_window(entry, since, until):
            continue
        number = entry["number"]
        if number in batch["named"]:
            covered.append(entry)
        elif number in batch["bare"]:
            ambiguous.append(entry)
        else:
            missing.append(entry)
    for number in sorted(batch["named"]):
        if number in merges:
            entry = merges[number]
            if entry["merged_at"] is not None and not _in_window(
                entry, since, until
            ):
                outside.append(entry)
            continue
        kind, found = probe(repo, number)
        if kind == "merged" and found is not None:
            if _in_window(found, since, until):
                covered.append(found)
            else:
                outside.append(found)
            continue
        unconfirmed.append(
            {"number": number, "reason": _UNCONFIRMED_REASONS[kind]}
        )
    verdict = (
        "incomplete"
        if (missing or ambiguous or unconfirmed)
        else "complete"
    )
    return {
        "repo": repo,
        "verdict": verdict,
        "covered": covered,
        "missing": missing,
        "ambiguous": ambiguous,
        "unconfirmed": unconfirmed,
        "outside": outside,
        "unplaced": sum(
            1 for entry in merges.values() if entry["merged_at"] is None
        ),
    }


# ---------------------------------------------------------------------------
# the section — pure over the repo verdicts it is handed.
# ---------------------------------------------------------------------------


def _public(entry: dict) -> dict:
    """One merge record as the section carries it: the
    number, the title, and the merge instant as ISO text
    (or None for an unplaced merge)."""
    merged_at = entry["merged_at"]
    return {
        "number": entry["number"],
        "title": entry["title"],
        "merged_at": _iso(merged_at) if merged_at is not None else None,
    }


def _public_claim(claim: dict) -> dict:
    """One unconfirmed claim as the section carries it:
    the number named and the board's reason no merge
    stands under it — no title, no merge instant, so it
    never goes through ``_public`` (issue #594)."""
    return {"number": claim["number"], "reason": claim["reason"]}


def compute_section(
    verdicts: list[dict],
    batch: dict,
    batch_source: str,
    since: datetime,
    until: datetime,
    moment: datetime,
) -> dict:
    """The check's section. Its state is ``unverified``
    when any board went unread, ``incomplete`` when any
    defect stands — a missing, ambiguous or unconfirmed
    naming, or a merge claimed in a line that names no
    PR — and ``complete`` otherwise."""
    counts = {
        "covered": 0, "missing": 0, "ambiguous": 0,
        "unconfirmed": 0, "outside": 0,
        "unnamed_claims": len(batch["unnamed_claims"]),
    }
    repos: list[dict] = []
    for verdict in verdicts:
        carried = {"repo": verdict["repo"], "verdict": verdict["verdict"]}
        if verdict["verdict"] == "unverified":
            carried["problem"] = verdict["problem"]
        else:
            for key in ("covered", "missing", "ambiguous", "outside"):
                carried[key] = [_public(entry) for entry in verdict[key]]
                counts[key] += len(verdict[key])
            carried["unconfirmed"] = [
                _public_claim(claim) for claim in verdict["unconfirmed"]
            ]
            counts["unconfirmed"] += len(verdict["unconfirmed"])
            carried["unplaced"] = verdict["unplaced"]
        repos.append(carried)
    if any(verdict["verdict"] == "unverified" for verdict in verdicts):
        state = "unverified"
    elif (
        counts["missing"]
        or counts["ambiguous"]
        or counts["unconfirmed"]
        or counts["unnamed_claims"]
    ):
        state = "incomplete"
    else:
        state = "complete"
    return {
        "state": state,
        "repos": repos,
        "counts": counts,
        "unnamed_claims": batch["unnamed_claims"],
        "window": {"since": _iso(since), "until": _iso(until)},
        "provenance": PROVENANCE.format(
            at=_iso(moment), source=batch_source,
            since=_iso(since), until=_iso(until),
        ),
    }


# ---------------------------------------------------------------------------
# the section's plain-words lines.
# ---------------------------------------------------------------------------


def _display(repo: str) -> str:
    return repo.rsplit("/", 1)[-1]


def _merge_words(entry: dict) -> str:
    title = entry["title"]
    words = f"PR #{entry['number']}"
    if title:
        words += f" ({title})"
    if entry["merged_at"]:
        words += f", merged at {entry['merged_at']}"
    return words


def section_lines(section: dict) -> list[str]:
    """The verdict in plain words: every defect named
    with its PR number and its reason, every confirmed
    outside-window naming stated, and the state itself
    stated — agreement needs no line per merge, the
    closing line carries it."""
    lines: list[str] = []
    for entry in section["repos"]:
        name = _display(entry["repo"])
        if entry["verdict"] == "unverified":
            lines.append(
                f"Receipts check: {name}'s board could not "
                f"be read ({entry['problem']}), so its "
                "merges are unverified — the check cannot "
                "call a batch complete over a board it did "
                "not read."
            )
            continue
        for merge in entry["missing"]:
            lines.append(
                f"Receipts check: {_merge_words(merge)} on "
                f"{name} stands in the window, but the "
                "batch never names it — the batch is "
                "incomplete."
            )
        for merge in entry["ambiguous"]:
            lines.append(
                f"Receipts check: {_merge_words(merge)} on "
                f"{name} — the batch names "
                f"#{merge['number']} only bare, never in "
                "the checkable form (PR #N), so the naming "
                "is ambiguous: counted neither as covered "
                "nor as missing, and the batch does not "
                "pass until the merge is named as a PR."
            )
        for claim in entry["unconfirmed"]:
            lines.append(
                f"Receipts check: the batch names PR "
                f"#{claim['number']} on {name} as merged, "
                f"but {claim['reason']} — a receipt "
                "claiming a merge that did not happen."
            )
        if entry["outside"]:
            named = ", ".join(
                f"PR #{merge['number']}" for merge in entry["outside"]
            )
            lines.append(
                f"Receipts check: the batch also names "
                f"{named} on {name}, confirmed merged "
                "outside the window — a late receipt is a "
                "true statement, stated here, not a defect."
            )
    for claim in section["unnamed_claims"]:
        lines.append(
            "Receipts check: the batch claims a merge in "
            "a line that names no PR at all — "
            f"\"{claim if len(claim) <= 120 else claim[:117] + '...'}\" "
            "— so the claim cannot be checked; name the "
            "PR (PR #N) or the claim stands ambiguous."
        )
    counts = section["counts"]
    state = section["state"]
    window = section["window"]
    if state == "complete":
        lines.append(
            f"Receipts check: every merge on the named "
            f"board(s) in the window {window['since']} .. "
            f"{window['until']} is named in the batch in "
            "the checkable form, and every merge the "
            "batch names is confirmed by its board "
            f"({counts['covered']} covered, "
            f"{counts['outside']} confirmed outside the "
            "window) — the batch is complete for the "
            "window. The gloss stays hand-written; this "
            "gate judges coverage only."
        )
    elif state == "incomplete":
        lines.append(
            "Receipts check: the batch does not cover "
            f"the window {window['since']} .. "
            f"{window['until']} — the defects above stand "
            "between the batch and a send a reader can "
            "trust mechanically."
        )
    else:
        lines.append(
            "Receipts check: a board above could not be "
            "read, so the batch's coverage of the window "
            f"{window['since']} .. {window['until']} is "
            "unverified — never reported complete over an "
            "unread board."
        )
    return lines


# ---------------------------------------------------------------------------
# the standalone run — no config, no packet, no watermark:
# the desk's cron names its board, its batch and its
# window, and gates the send on the exit.
# ---------------------------------------------------------------------------


def run_receipts_check(
    repos: list[str],
    batch_text: str,
    batch_source: str,
    since: datetime,
    until: datetime,
    *,
    now: datetime | None = None,
) -> tuple[Found, dict | None]:
    """(Found, section) for one standalone check. An
    empty repo pool refuses in plain words before any
    board is read — a check over no board would say
    nothing. Nothing is written; the run fails on any
    state but complete, so a receipts cron can hold its
    send on the exit."""
    moment = now if now is not None else datetime.now(timezone.utc)
    if not repos:
        return Found(
            lines=[
                "no board is named: pass --repo owner/name "
                "for the board whose merges the batch must "
                "cover (repeatable). A check over no board "
                "would say nothing, so the check did not run."
            ],
            status="FAIL",
            fields={"error": "no-repos"},
        ), None
    batch = parse_batch(batch_text)
    verdicts: list[dict] = []
    for repo in repos:
        board, problem = _read_board(repo)
        verdicts.append(
            repo_verdict(repo, board, problem, batch, since, until, _probe)
        )
    section = compute_section(
        verdicts, batch, batch_source, since, until, moment
    )
    counts = section["counts"]
    lines = [
        f"receipts check over {len(repos)} board(s), "
        f"window {section['window']['since']} .. "
        f"{section['window']['until']} "
        f"({counts['covered']} merge(s) covered, "
        f"{counts['missing']} missing, "
        f"{counts['ambiguous']} ambiguous, "
        f"{counts['unconfirmed']} unconfirmed)",
    ]
    lines.extend(section_lines(section))
    lines.append(f"provenance: {section['provenance']}.")
    status = "PASS" if section["state"] == "complete" else "FAIL"
    fields = {
        "repos": len(repos),
        "state": section["state"],
        "covered": counts["covered"],
        "missing": counts["missing"],
        "ambiguous": counts["ambiguous"],
        "unconfirmed": counts["unconfirmed"],
        "outside": counts["outside"],
    }
    return Found(lines=lines, status=status, fields=fields), section


def _refusal(ctx, lines: list[str], error: str) -> tuple[str, dict]:
    ctx.out.extend(lines)
    return "FAIL", {"error": error}


def receipts_check(ctx) -> tuple[str, dict]:
    """Handler for ``gameright status receipts-check``."""
    args = ctx.args
    repos = [str(repo) for repo in (getattr(args, "repo", None) or [])]
    batch_arg = str(getattr(args, "batch", "") or "")
    since_raw = str(getattr(args, "since", "") or "")
    until_raw = str(getattr(args, "until", "") or "")
    if not repos:
        return _refusal(
            ctx,
            [
                "name the board: --repo owner/name, the "
                "repo whose merges the batch must cover "
                "(repeatable). The check derives the "
                "window's merges from the board itself; "
                "with no board named there is nothing to "
                "derive from, so the check did not run."
            ],
            "no-repos",
        )
    if not batch_arg:
        return _refusal(
            ctx,
            [
                "name the batch: --batch PATH, the "
                "receipts batch file to check, or --batch "
                "- to read it from stdin. The check did "
                "not run."
            ],
            "no-batch",
        )
    since = _parse_ts(since_raw) if since_raw else None
    if since is None:
        return _refusal(
            ctx,
            [
                "name the window's opening instant: "
                "--since 2026-12-13T15:00:42-06:00 (an ISO "
                "instant; a desk's receipts cron passes "
                "its last successful send). A completeness "
                "claim without its window is the hand-wave "
                "this gate replaces, so the check did not "
                "run."
            ],
            "no-window",
        )
    moment = datetime.now(timezone.utc)
    until = _parse_ts(until_raw) if until_raw else moment
    if until is None:
        return _refusal(
            ctx,
            [
                f"--until ({until_raw!r}) is not an ISO "
                "instant the check can read; name the "
                "window's closing instant or omit it for "
                "the run's instant. The check did not run."
            ],
            "bad-window",
        )
    if until < since:
        return _refusal(
            ctx,
            [
                f"the window closes ({_iso(until)}) before "
                f"it opens ({_iso(since)}): name a window "
                "that runs forward. The check did not run."
            ],
            "bad-window",
        )
    if batch_arg == "-":
        batch_text = sys.stdin.read()
        batch_source = "stdin"
    else:
        batch_path = Path(batch_arg).expanduser()
        try:
            batch_text = batch_path.read_text(encoding="utf-8-sig")
        except (OSError, UnicodeDecodeError):
            return _refusal(
                ctx,
                [
                    f"the batch at {batch_arg} cannot be "
                    "read as UTF-8 text, so there is no "
                    "batch to check; the check did not run."
                ],
                "batch-unreadable",
            )
        batch_source = str(batch_path)
    found, _section = run_receipts_check(
        repos, batch_text, batch_source, since, until, now=moment
    )
    ctx.out.extend(found.lines)
    return found.status, dict(found.fields)
